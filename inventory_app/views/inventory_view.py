# Vista principal de inventario: tabla, filtros y acciones.
#
# Es la pantalla que arma `InventoryApp.showView` al iniciar. Usa
# `Database` para leer y escribir productos, `Translator` para los textos,
# `blendColors` para los colores de las filas y `ProductDialog` para el
# formulario de alta/edición.

from __future__ import annotations

import math
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

from ..dialogs import ProductDialog
from ..models import InventoryFilters, Product, STOCK_LOW, STOCK_OUT
from ..themes import blendColors
from ..widgets import StatChip

# Orden fijo de los filtros de stock: coincide con las opciones del combo.
STOCK_KEYS = ("all", "low", "out", "ok")


class InventoryView(ttk.Frame):
    # Vista principal: tabla, filtros y acciones.
    # Tabla de productos con búsqueda, filtros, paginación y totales.
    #
    # Guarda el estado compartido en `app.inventory_state`, así al cambiar
    # de tema o idioma (la app se redibuja) no se pierde la búsqueda ni la
    # página en la que estaba el usuario.

    COLUMNS = ("id", "name", "price", "quantity", "value", "status")

    def __init__(self, parent: tk.Misc, app) -> None:
        # Constructor: deja la instancia lista para usarse.
        super().__init__(parent, style="Content.TFrame", padding=(24, 20))
        self.app = app
        self.translator = app.translator
        self.theme = app.theme
        self.database = app.database
        self.state = app.inventory_state
        # Trabajos pendientes de los debounces (búsqueda y precio).
        self._search_job: str | None = None
        self._price_job: str | None = None
        # Página actual en memoria: evita consultar la base para editar.
        self._page_products: dict[int, Product] = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        self._buildInterface()
        self.reloadInventory()

    def destroy(self) -> None:
        # Cancela los trabajos pendientes antes de destruir la vista.
        #
        # Lo llama Tk cuando la app cambia de tema o idioma y redibuja.
        # Sin esto, un debounce podría dispararse sobre widgets que ya no
        # existen y tirar un error de Tcl.
        for job in (self._search_job, self._price_job):
            if job is not None:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
        super().destroy()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _buildInterface(self) -> None:
        # Arma encabezado, totales, filtros, tabla y paginación.
        #
        # Es la parte más pesada de la vista pero se ejecuta una sola vez
        # por render. Usa `Translator.translate` para todos los textos y
        # `StatChip` para los totales. Al final llama a `_onSelectionChanged`.
        translator = self.translator

        # Encabezado con título y acciones principales.
        header = ttk.Frame(self, style="Content.TFrame")
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)
        title_box = ttk.Frame(header, style="Content.TFrame")
        title_box.grid(row=0, column=0, sticky="w")
        ttk.Label(title_box, text=translator.translate("inventory.title"), style="Title.TLabel").pack(anchor="w")
        ttk.Label(title_box, text=translator.translate("inventory.subtitle"), style="Subtitle.TLabel").pack(anchor="w")

        actions = ttk.Frame(header, style="Content.TFrame")
        actions.grid(row=0, column=1, sticky="e")
        ttk.Button(
            actions,
            text="+ " + translator.translate("inventory.new_product"),
            style="Accent.TButton",
            command=self.openProductDialog,
        ).pack(side="left", padx=(0, 8))
        self.edit_button = ttk.Button(
            actions, text=translator.translate("common.edit"), command=self.editSelected
        )
        self.edit_button.pack(side="left", padx=(0, 8))
        self.delete_button = ttk.Button(
            actions,
            text=translator.translate("common.delete"),
            style="DangerGhost.TButton",
            command=self.deleteSelected,
        )
        self.delete_button.pack(side="left", padx=(0, 8))
        ttk.Button(
            actions,
            text="↻",
            style="Ghost.TButton",
            command=self.reloadInventory,
        ).pack(side="left")

        # Totales rápidos.
        stats_row = ttk.Frame(self, style="Content.TFrame")
        stats_row.grid(row=1, column=0, sticky="ew", pady=(16, 12))
        self.stat_products = StatChip(stats_row, translator.translate("inventory.stat_products"))
        self.stat_products.pack(side="left", padx=(0, 8))
        self.stat_units = StatChip(stats_row, translator.translate("inventory.stat_units"))
        self.stat_units.pack(side="left", padx=(0, 8))
        self.stat_value = StatChip(stats_row, translator.translate("inventory.stat_value"))
        self.stat_value.pack(side="left", padx=(0, 8))
        self.stat_low = StatChip(stats_row, translator.translate("inventory.stat_low"))
        self.stat_low.pack(side="left", padx=(0, 8))
        self.stat_out = StatChip(stats_row, translator.translate("inventory.stat_out"))
        self.stat_out.pack(side="left")

        # Filtros: búsqueda angosta, estado, rango de precio y limpiar.
        filters = ttk.Frame(self, style="Content.TFrame")
        filters.grid(row=2, column=0, sticky="ew", pady=(0, 12))

        search_box = ttk.Frame(filters, style="Content.TFrame")
        search_box.pack(side="left")
        ttk.Label(search_box, text="⌕", style="Muted.TLabel").pack(side="left", padx=(0, 4))
        self.search_var = tk.StringVar(value=self.state.search)
        self.search_entry = ttk.Entry(search_box, textvariable=self.search_var, width=26)
        self.search_entry.pack(side="left")
        self.search_var.trace_add("write", self._onSearchChanged)

        ttk.Label(filters, text=translator.translate("inventory.stock_filter")).pack(
            side="left", padx=(16, 4)
        )
        self.stock_combo = ttk.Combobox(
            filters,
            state="readonly",
            width=12,
            values=[
                translator.translate("inventory.stock_all"),
                translator.translate("inventory.stock_low"),
                translator.translate("inventory.stock_out"),
                translator.translate("inventory.stock_ok"),
            ],
        )
        self.stock_combo.current(STOCK_KEYS.index(self.state.stock_status))
        self.stock_combo.pack(side="left")
        self.stock_combo.bind("<<ComboboxSelected>>", self._onStockChanged)

        ttk.Label(filters, text=translator.translate("inventory.price_from")).pack(
            side="left", padx=(16, 4)
        )
        self.price_min_var = tk.StringVar(
            value=_plainOptional(self.state.price_min)
        )
        self.price_min_entry = ttk.Entry(filters, textvariable=self.price_min_var, width=8)
        self.price_min_entry.pack(side="left")
        ttk.Label(filters, text=translator.translate("inventory.price_to")).pack(
            side="left", padx=(8, 4)
        )
        self.price_max_var = tk.StringVar(
            value=_plainOptional(self.state.price_max)
        )
        self.price_max_entry = ttk.Entry(filters, textvariable=self.price_max_var, width=8)
        self.price_max_entry.pack(side="left")
        self.price_min_var.trace_add("write", self._onPriceChanged)
        self.price_max_var.trace_add("write", self._onPriceChanged)

        ttk.Button(
            filters,
            text=translator.translate("inventory.clear_filters"),
            style="Ghost.TButton",
            command=self.clearFilters,
        ).pack(side="left", padx=(10, 0))

        # Tabla con scrollbars.
        table_box = ttk.Frame(self, style="Card.TFrame")
        table_box.grid(row=3, column=0, sticky="nsew")
        table_box.rowconfigure(0, weight=1)
        table_box.columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(
            table_box,
            columns=self.COLUMNS,
            show="headings",
            selectmode="browse",
        )
        headings = {
            "id": translator.translate("inventory.column_id"),
            "name": translator.translate("inventory.column_name"),
            "price": translator.translate("inventory.column_price"),
            "quantity": translator.translate("inventory.column_quantity"),
            "value": translator.translate("inventory.column_value"),
            "status": translator.translate("inventory.column_status"),
        }
        widths = {"id": 70, "name": 280, "price": 120, "quantity": 100, "value": 130, "status": 110}
        for column in self.COLUMNS:
            self.tree.heading(
                column,
                text=headings[column],
                command=lambda col=column: self._sortBy(col),
            )
            anchor = "w" if column == "name" else ("center" if column in ("id", "status") else "e")
            self.tree.column(
                column,
                width=widths[column],
                anchor=anchor,
                stretch=column == "name",
            )

        self.tree.tag_configure("even", background=self.theme.surface, foreground=self.theme.text)
        self.tree.tag_configure("odd", background=self.theme.surface_alt, foreground=self.theme.text)
        self.tree.tag_configure(
            "low",
            background=blendColors(self.theme.surface, self.theme.warning, 0.20),
            foreground=self.theme.text,
        )
        self.tree.tag_configure(
            "out",
            background=blendColors(self.theme.surface, self.theme.danger, 0.20),
            foreground=self.theme.text,
        )

        vertical = ttk.Scrollbar(table_box, orient="vertical", command=self.tree.yview)
        horizontal = ttk.Scrollbar(table_box, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(1, 0), pady=(1, 0))
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")

        self.empty_label = ttk.Label(table_box, text="", style="Empty.TLabel", justify="center")
        self.empty_hint = ttk.Label(table_box, text="", style="EmptyHint.TLabel", justify="center")

        self.tree.bind("<Double-1>", self._onRowDoubleClick)
        self.tree.bind("<Return>", lambda _event: self.editSelected())
        self.tree.bind("<Delete>", lambda _event: self.deleteSelected())
        self.tree.bind("<<TreeviewSelect>>", self._onSelectionChanged)
        self.tree.bind("<Button-3>", self._showContextMenu)

        self.context_menu = tk.Menu(
            self,
            tearoff=0,
            bg=self.theme.surface,
            fg=self.theme.text,
            activebackground=self.theme.accent,
            activeforeground=self.theme.accent_text,
            bd=0,
            relief="flat",
        )
        self.context_menu.add_command(
            label=translator.translate("common.edit"), command=self.editSelected
        )
        self.context_menu.add_command(
            label=translator.translate("common.delete"), command=self.deleteSelected
        )

        # Paginación.
        pager = ttk.Frame(self, style="Content.TFrame")
        pager.grid(row=4, column=0, sticky="ew", pady=(12, 0))
        self.showing_label = ttk.Label(pager, text="", style="Muted.TLabel")
        self.showing_label.pack(side="left")
        self.next_button = ttk.Button(
            pager, text=translator.translate("common.next") + " ›", command=self.nextPage
        )
        self.next_button.pack(side="right")
        self.page_label = ttk.Label(pager, text="", style="Muted.TLabel")
        self.page_label.pack(side="right", padx=10)
        self.prev_button = ttk.Button(
            pager, text="‹ " + translator.translate("common.previous"), command=self.previousPage
        )
        self.prev_button.pack(side="right")

        self._onSelectionChanged()

    # ------------------------------------------------------------------
    # Carga de datos
    # ------------------------------------------------------------------
    def reloadInventory(self) -> None:
        # Vuelve a consultar la base y redibuja la página actual.
        #
        # Llama a `Database.listProducts` (una sola vez, y otra sólo si la
        # página quedó fuera de rango), `_fillTable`, `_updateStats`,
        # `_updatePagination`, `_updateHeadings` y `_onSelectionChanged`.
        # Si la vista ya fue destruida (cambio de tema/idioma) no hace nada.
        if not self.winfo_exists():
            return
        page_size = max(1, int(self.app.settings.rows_per_page))
        filters = InventoryFilters(
            search=self.state.search.strip(),
            stock_status=self.state.stock_status,
            price_min=self.state.price_min,
            price_max=self.state.price_max,
            sort_key=self.state.sort_key,
            sort_reverse=self.state.sort_reverse,
        )
        products, total = self.database.listProducts(
            filters,
            limit=page_size,
            offset=(self.state.page - 1) * page_size,
            low_stock_threshold=self.app.settings.low_stock_threshold,
        )
        total_pages = max(1, math.ceil(total / page_size))
        if self.state.page > total_pages:
            self.state.page = total_pages
            products, total = self.database.listProducts(
                filters,
                limit=page_size,
                offset=(self.state.page - 1) * page_size,
                low_stock_threshold=self.app.settings.low_stock_threshold,
            )

        self._page_products = {product.product_id: product for product in products}
        self._fillTable(products)
        self._updateStats()
        self._updatePagination(total, total_pages, len(products))
        self._updateHeadings()
        self._onSelectionChanged()

    def _fillTable(self, products: list[Product]) -> None:
        # Limpia y llena la tabla con la página recibida.
        #
        # Llama a `Product.stockStatus` para elegir el color de cada fila,
        # a `Translator.formatMoney`/`formatNumber` para los valores y a
        # `_statusText` para la columna Estado. Si no hay filas, muestra el
        # mensaje vacío encima de la tabla.
        self.tree.delete(*self.tree.get_children())
        threshold = self.app.settings.low_stock_threshold
        for index, product in enumerate(products):
            status = product.stockStatus(threshold)
            if status == STOCK_LOW:
                tag = "low"
            elif status == STOCK_OUT:
                tag = "out"
            else:
                tag = "even" if index % 2 == 0 else "odd"
            self.tree.insert(
                "",
                "end",
                iid=str(product.product_id),
                values=(
                    product.product_id,
                    product.name,
                    self.translator.formatMoney(product.price),
                    self.translator.formatNumber(product.quantity),
                    self.translator.formatMoney(product.totalValue),
                    self._statusText(status),
                ),
                tags=(tag,),
            )

        if products:
            self.empty_label.place_forget()
            self.empty_hint.place_forget()
        else:
            has_filters = bool(
                self.state.search
                or self.state.stock_status != "all"
                or self.state.price_min is not None
                or self.state.price_max is not None
            )
            self.empty_label.configure(text=self.translator.translate("inventory.empty_title"))
            self.empty_hint.configure(
                text=self.translator.translate(
                    "inventory.no_matches" if has_filters else "inventory.empty_hint"
                )
            )
            self.empty_label.place(relx=0.5, rely=0.45, anchor="center")
            self.empty_hint.place(relx=0.5, rely=0.55, anchor="center")

    def _updateStats(self) -> None:
        # Actualiza los chips de totales.
        #
        # Llama a `Database.getStats` y formatea cada número con
        # `Translator.formatNumber` o `formatMoney`.
        stats = self.database.getStats(self.app.settings.low_stock_threshold)
        self.stat_products.setValue(self.translator.formatNumber(stats.product_count))
        self.stat_units.setValue(self.translator.formatNumber(stats.unit_count))
        self.stat_value.setValue(self.translator.formatMoney(stats.total_value))
        self.stat_low.setValue(self.translator.formatNumber(stats.low_stock_count))
        self.stat_out.setValue(self.translator.formatNumber(stats.out_of_stock_count))

    def _updatePagination(self, total: int, total_pages: int, visible: int) -> None:
        # Redibuja el pie de la tabla y habilita o deshabilita las flechas.
        #
        # Usa `Translator.translate` para los textos y `ttk.Button.state`
        # para apagar "Anterior" en la primera página y "Siguiente" en la última.
        if total == 0:
            first = last = 0
        else:
            first = (self.state.page - 1) * int(self.app.settings.rows_per_page) + 1
            last = first + visible - 1
        self.showing_label.configure(
            text=self.translator.translate("common.showing", first=first, last=last, total=total)
        )
        self.page_label.configure(
            text=self.translator.translate("common.page", page=self.state.page, pages=total_pages)
        )
        self.prev_button.state(["disabled"] if self.state.page <= 1 else ["!disabled"])
        self.next_button.state(["disabled"] if self.state.page >= total_pages else ["!disabled"])

    def _updateHeadings(self) -> None:
        # Pone el triángulo ▲/▼ en la columna por la que se ordena.
        keys = {
            "id": "inventory.column_id",
            "name": "inventory.column_name",
            "price": "inventory.column_price",
            "quantity": "inventory.column_quantity",
            "value": "inventory.column_value",
            "status": "inventory.column_status",
        }
        for column, key in keys.items():
            label = self.translator.translate(key)
            if column == self.state.sort_key:
                label += " ▼" if self.state.sort_reverse else " ▲"
            self.tree.heading(column, text=label)

    def _statusText(self, status: str) -> str:
        # Traduce el estado interno (`low`, `out`, `ok`) a texto visible.
        if status == STOCK_LOW:
            return self.translator.translate("inventory.status_low")
        if status == STOCK_OUT:
            return self.translator.translate("inventory.status_out")
        return self.translator.translate("inventory.status_ok")

    # ------------------------------------------------------------------
    # Filtros y orden
    # ------------------------------------------------------------------
    def _onSearchChanged(self, *_args: object) -> None:
        # Reacciona a cada tecla del buscador con un debounce de 250 ms.
        #
        # Guarda el texto en el estado y programa `reloadInventory`; si el
        # usuario sigue escribiendo, cancela el trabajo anterior con
        # `after_cancel`. Así no se consulta la base en cada letra.
        self.state.search = self.search_var.get()
        self.state.page = 1
        if self._search_job is not None:
            self.after_cancel(self._search_job)
        self._search_job = self.after(250, self.reloadInventory)

    def _onStockChanged(self, _event: tk.Event) -> None:
        # Aplica el filtro de stock elegido y vuelve a la página 1.
        #
        # Traduce la posición del combo con `STOCK_KEYS` y llama a
        # `reloadInventory`.
        index = self.stock_combo.current()
        self.state.stock_status = STOCK_KEYS[index] if 0 <= index < len(STOCK_KEYS) else "all"
        self.state.page = 1
        self.reloadInventory()

    def _onPriceChanged(self, *_args: object) -> None:
        # Debounce de 400 ms para los campos de precio mínimo/máximo.
        #
        # Cancela el trabajo pendiente y programa `_applyPriceFilters`.
        if self._price_job is not None:
            self.after_cancel(self._price_job)
        self._price_job = self.after(400, self._applyPriceFilters)

    def _applyPriceFilters(self) -> None:
        # Lee los precios con `_parseOptionalFloat` y recarga la tabla.
        self.state.price_min = _parseOptionalFloat(self.price_min_var.get())
        self.state.price_max = _parseOptionalFloat(self.price_max_var.get())
        self.state.page = 1
        self.reloadInventory()

    def clearFilters(self) -> None:
        # Limpia búsqueda, stock y precios, y recarga la tabla.
        #
        # Los `.set` de los `StringVar` disparan los debounces, pero como
        # al final se llama a `reloadInventory` el resultado es el mismo.
        self.state.search = ""
        self.state.stock_status = "all"
        self.state.price_min = None
        self.state.price_max = None
        self.state.page = 1
        self.search_var.set("")
        self.stock_combo.current(0)
        self.price_min_var.set("")
        self.price_max_var.set("")
        self.reloadInventory()

    def _sortBy(self, column: str) -> None:
        # Ordena por la columna clickeada (y alterna ascendente/descendente).
        #
        # Guarda el criterio en el estado y llama a `reloadInventory`.
        if self.state.sort_key == column:
            self.state.sort_reverse = not self.state.sort_reverse
        else:
            self.state.sort_key = column
            self.state.sort_reverse = False
        self.state.page = 1
        self.reloadInventory()

    # ------------------------------------------------------------------
    # Acciones sobre productos
    # ------------------------------------------------------------------
    def openProductDialog(self, product: Product | None = None) -> None:
        # Abre el formulario y guarda el resultado.
        #
        # Llama a `ProductDialog` (que espera al usuario), y según sea alta o
        # edición llama a `Database.addProduct` o `Database.updateProduct`.
        # Si el ID se repite, muestra un error y no toca la base. Al final
        # llama a `reloadInventory`.
        dialog = ProductDialog(self, self.app, product)
        if dialog.result is None:
            return
        try:
            if product is None:
                self.database.addProduct(dialog.result)
            else:
                self.database.updateProduct(product.product_id, dialog.result)
        except sqlite3.IntegrityError:
            messagebox.showerror(
                self.translator.translate("common.error"),
                self.translator.translate("product.error_id_taken"),
                parent=self,
            )
            return
        self.reloadInventory()

    def editSelected(self) -> None:
        # Edita el producto seleccionado o avisa si no hay ninguno.
        #
        # Usa `_selectedProduct` y después `openProductDialog`.
        product = self._selectedProduct()
        if product is None:
            messagebox.showwarning(
                self.translator.translate("common.warning"),
                self.translator.translate("inventory.select_first"),
                parent=self,
            )
            return
        self.openProductDialog(product)

    def deleteSelected(self) -> None:
        # Borra el producto seleccionado después de confirmar.
        #
        # Usa `_selectedProduct`, `messagebox.askyesno` y
        # `Database.deleteProduct`. Si era la última fila de la página,
        # retrocede una página antes de recargar.
        product = self._selectedProduct()
        if product is None:
            messagebox.showwarning(
                self.translator.translate("common.warning"),
                self.translator.translate("inventory.select_first"),
                parent=self,
            )
            return
        confirmed = messagebox.askyesno(
            self.translator.translate("inventory.delete_confirm_title"),
            self.translator.translate("inventory.delete_confirm", name=product.name, id=product.product_id),
            parent=self,
        )
        if not confirmed:
            return
        self.database.deleteProduct(product.product_id)
        page_size = max(1, int(self.app.settings.rows_per_page))
        if self.state.page > 1 and len(self._page_products) <= 1:
            self.state.page -= 1
        self.reloadInventory()

    def _selectedProduct(self) -> Product | None:
        # Devuelve el producto de la fila seleccionada (o None).
        #
        # Usa `Treeview.selection` y `Database.getProduct`.
        selection = self.tree.selection()
        if not selection:
            return None
        try:
            product_id = int(selection[0])
        except ValueError:
            return None
        return self.database.getProduct(product_id)

    def _onSelectionChanged(self, _event: tk.Event | None = None) -> None:
        # Habilita Editar/Eliminar sólo si hay una fila seleccionada.
        has_selection = bool(self.tree.selection())
        for button in (self.edit_button, self.delete_button):
            button.state(["!disabled"] if has_selection else ["disabled"])

    def _onRowDoubleClick(self, event: tk.Event) -> None:
        # Abre la edición al hacer doble clic sobre una fila.
        row = self.tree.identify_row(event.y)
        if row:
            self.tree.selection_set(row)
            self.editSelected()

    def _showContextMenu(self, event: tk.Event) -> str:
        # Muestra el menú contextual (Editar/Eliminar) sobre la fila.
        #
        # Devuelve "break" para que Tk no siga procesando el clic derecho.
        row = self.tree.identify_row(event.y)
        if row:
            self.tree.selection_set(row)
            self.context_menu.tk_popup(event.x_root, event.y_root)
        return "break"

    # ------------------------------------------------------------------
    # Paginación
    # ------------------------------------------------------------------
    def nextPage(self) -> None:
        # Pasa a la página siguiente y recarga.
        self.state.page += 1
        self.reloadInventory()

    def previousPage(self) -> None:
        # Vuelve a la página anterior (si no es la primera) y recarga.
        if self.state.page > 1:
            self.state.page -= 1
        self.reloadInventory()


def _parseOptionalFloat(text: str) -> float | None:
    # Convierte '1234,5' o '1234.5' en float; vacío o inválido es None.
    #
    # Acepta coma o punto decimal y descarta negativos. La usa
    # `_applyPriceFilters`.
    cleaned = text.strip().replace(",", ".")
    if not cleaned:
        return None
    try:
        value = float(cleaned)
    except ValueError:
        return None
    return value if value >= 0 else None


def _plainOptional(value: float | None) -> str:
    # Muestra un precio opcional sin decimales de más ('12.5', no '12.50').
    #
    # La usa `_buildInterface` para precargar los campos de precio.
    if value is None:
        return ""
    return f"{value:g}"
