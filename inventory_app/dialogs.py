# Diálogos modales de la aplicación.
#
# Hoy sólo vive `ProductDialog`, el formulario que abre
# `InventoryView.openProductDialog` para crear o editar un producto.

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Optional

from .models import Product
from .widgets import centerWindow


class ProductDialog(tk.Toplevel):
    # Formulario modal para crear o editar un producto.
    # Formulario para crear o editar un producto.
    #
    # Al cerrarse deja el resultado en `self.result` (None si se canceló).
    # Lo abre `InventoryView.openProductDialog`; el bloqueo con
    # `wait_window` hace que la vista espere a que el usuario termine.

    def __init__(self, parent: tk.Misc, app, product: Optional[Product] = None) -> None:
        # Constructor: deja la instancia lista para usarse.
        super().__init__(parent)
        self.app = app
        self.translator = app.translator
        self.theme = app.theme
        self.database = app.database
        self.product = product
        self.result: Optional[Product] = None

        title = (
            self.translator.translate("product.edit_title")
            if product is not None
            else self.translator.translate("product.new_title")
        )
        self.title(title)
        self.configure(bg=self.theme.background)
        self.resizable(False, False)
        self.transient(parent.winfo_toplevel())

        self._buildInterface()
        # Escape cancela y Enter guarda, como en cualquier formulario.
        self.protocol("WM_DELETE_WINDOW", self._cancelDialog)
        self.bind("<Escape>", lambda _event: self._cancelDialog())
        self.bind("<Return>", lambda _event: self._saveProduct())
        centerWindow(self, parent.winfo_toplevel())
        try:
            self.grab_set()
        except tk.TclError:
            pass
        self.name_entry.focus_set()
        self.wait_window(self)

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _buildInterface(self) -> None:
        # Arma las etiquetas, los campos y los botones.
        #
        # Pide los textos a `Translator.translate` y el próximo ID a
        # `Database.nextAvailableId` cuando es un producto nuevo.
        translator = self.translator
        container = ttk.Frame(self, padding=(22, 18), style="Content.TFrame")
        container.pack(fill="both", expand=True)

        title_key = "product.edit_title" if self.product else "product.new_title"
        ttk.Label(container, text=translator.translate(title_key), style="Title.TLabel").pack(anchor="w")
        ttk.Label(container, text=translator.translate("product.hint"), style="Subtitle.TLabel").pack(
            anchor="w", pady=(0, 14)
        )

        # Grilla de dos columnas: ID/Nombre arriba, Precio/Cantidad abajo.
        form = ttk.Frame(container, style="Content.TFrame")
        form.pack(fill="x")
        form.columnconfigure(0, weight=1)
        form.columnconfigure(1, weight=1)

        ttk.Label(form, text=translator.translate("product.id")).grid(row=0, column=0, sticky="w")
        ttk.Label(form, text=translator.translate("product.name")).grid(
            row=0, column=1, sticky="w", padx=(12, 0)
        )

        default_id = (
            str(self.product.product_id)
            if self.product is not None
            else str(self.database.nextAvailableId())
        )
        self.id_var = tk.StringVar(value=default_id)
        self.name_var = tk.StringVar(value=self.product.name if self.product else "")
        self.price_var = tk.StringVar(
            value=_plainNumber(self.product.price) if self.product else ""
        )
        self.quantity_var = tk.StringVar(
            value=str(self.product.quantity) if self.product else ""
        )

        self.id_entry = ttk.Entry(form, textvariable=self.id_var)
        self.id_entry.grid(row=1, column=0, sticky="ew", pady=(4, 12))
        self.name_entry = ttk.Entry(form, textvariable=self.name_var)
        self.name_entry.grid(row=1, column=1, sticky="ew", pady=(4, 12), padx=(12, 0))

        ttk.Label(form, text=translator.translate("product.price")).grid(row=2, column=0, sticky="w")
        ttk.Label(form, text=translator.translate("product.quantity")).grid(
            row=2, column=1, sticky="w", padx=(12, 0)
        )
        self.price_entry = ttk.Entry(form, textvariable=self.price_var)
        self.price_entry.grid(row=3, column=0, sticky="ew", pady=(4, 4))
        self.quantity_entry = ttk.Entry(form, textvariable=self.quantity_var)
        self.quantity_entry.grid(row=3, column=1, sticky="ew", pady=(4, 4), padx=(12, 0))

        ttk.Label(form, text=translator.translate("product.id_hint"), style="Muted.TLabel").grid(
            row=4, column=0, columnspan=2, sticky="w", pady=(0, 10)
        )

        # Línea de error: se llena desde `_showError`.
        self.error_var = tk.StringVar()
        ttk.Label(
            container,
            textvariable=self.error_var,
            style="Error.TLabel",
            wraplength=380,
        ).pack(anchor="w", pady=(0, 8))

        buttons = ttk.Frame(container, style="Content.TFrame")
        buttons.pack(fill="x", pady=(4, 0))
        ttk.Button(
            buttons,
            text=translator.translate("common.save"),
            style="Accent.TButton",
            command=self._saveProduct,
        ).pack(side="right")
        ttk.Button(
            buttons,
            text=translator.translate("common.cancel"),
            command=self._cancelDialog,
        ).pack(side="right", padx=(0, 8))

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def _showError(self, message: str) -> None:
        # Muestra un error debajo del formulario.
        self.error_var.set(message)

    def _saveProduct(self) -> None:
        # Valida los campos y deja el `Product` listo en `self.result`.
        #
        # Llama a `_showError` si algo no cierra, a
        # `Database.productExists` para no repetir IDs y a
        # `_closeDialog` cuando todo está bien. La vista se encarga de
        # guardarlo en la base.
        translator = self.translator
        self.error_var.set("")

        raw_id = self.id_var.get().strip()
        if not raw_id.isdigit():
            self._showError(translator.translate("product.error_id"))
            return
        product_id = int(raw_id)
        exclude_id = self.product.product_id if self.product else None
        if self.database.productExists(product_id, exclude_id=exclude_id):
            self._showError(translator.translate("product.error_id_taken"))
            return

        name = self.name_var.get().strip()
        if not name:
            self._showError(translator.translate("product.error_name"))
            return

        # Se acepta coma o punto como separador decimal.
        try:
            price = float(self.price_var.get().strip().replace(",", "."))
        except ValueError:
            self._showError(translator.translate("product.error_price"))
            return
        if price < 0:
            self._showError(translator.translate("product.error_price"))
            return

        quantity_text = self.quantity_var.get().strip()
        if not quantity_text.isdigit():
            self._showError(translator.translate("product.error_quantity"))
            return
        quantity = int(quantity_text)

        self.result = Product(
            product_id=product_id,
            name=name,
            price=price,
            quantity=quantity,
        )
        self._closeDialog()

    def _cancelDialog(self) -> None:
        # Cierra sin guardar; el resultado queda en None.
        self.result = None
        self._closeDialog()

    def _closeDialog(self) -> None:
        # Suelta el grab y destruye la ventana.
        #
        # Al destruirla, `wait_window` vuelve y la vista sigue con el flujo.
        try:
            self.grab_release()
        except tk.TclError:
            pass
        self.destroy()


def _plainNumber(value: float) -> str:
    # Muestra 12.5 en vez de 12.50 al editar.
    #
    # La usa el constructor del diálogo para precargar el precio.
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return text or "0"
