# Vista de ajustes: temas, idioma, preferencias y salida.
#
# La abre `InventoryApp.showView` desde la barra lateral. Cambia el tema y
# el idioma en vivo llamando a `InventoryApp.applyTheme` y `setLanguage`,
# guarda cada preferencia con `SettingsManager.saveSettings` y crea
# respaldos con `InventoryApp.createBackup`.

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from .. import __version__
from ..config import getLicensePath
from ..themes import availableThemes
from ..widgets import ScrollableFrame, ThemePreview, openPath


class SettingsView(ttk.Frame):
    # Organiza los ajustes en dos columnas con desplazamiento vertical para que se pueda
    # acceder a todas las opciones en pantallas chicas.

    def __init__(self, parent: tk.Misc, app) -> None:
        # Toma el tema y el idioma activos y prepara los controles de la pantalla de
        # ajustes.
        super().__init__(parent, style="Content.TFrame", padding=(24, 20))
        self.app = app
        self.translator = app.translator
        self.theme = app.theme
        self._buildInterface()

    # ------------------------------------------------------------------
    # Construcción
    # ------------------------------------------------------------------
    def _buildInterface(self) -> None:
        # Arma el encabezado, las tarjetas y el pie con los botones.
        #
        # Llama a `_buildAppearanceSection`, `_buildLanguageSection`,
        # `_buildInventorySection`, `_buildBehaviorSection` y
        # `_buildDatabaseSection` dentro del `ScrollableFrame`.
        translator = self.translator
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self, style="Content.TFrame")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ttk.Label(header, text=translator.translate("settings.title"), style="Title.TLabel").pack(anchor="w")
        ttk.Label(header, text=translator.translate("settings.subtitle"), style="Subtitle.TLabel").pack(anchor="w")

        scroll = ScrollableFrame(self, background=self.theme.background)
        scroll.grid(row=1, column=0, sticky="nsew")
        content = scroll.inner
        content.columnconfigure(0, weight=1)
        content.columnconfigure(1, weight=1)

        left = ttk.Frame(content, style="Content.TFrame")
        left.grid(row=0, column=0, sticky="new", padx=(0, 10))
        left.columnconfigure(0, weight=1)
        right = ttk.Frame(content, style="Content.TFrame")
        right.grid(row=0, column=1, sticky="new", padx=(10, 0))
        right.columnconfigure(0, weight=1)

        self._buildAppearanceSection(left)
        self._buildLanguageSection(left)
        self._buildAboutSection(left)
        self._buildInventorySection(right)
        self._buildBehaviorSection(right)
        self._buildDatabaseSection(right)

        footer = ttk.Frame(self, style="Content.TFrame")
        footer.grid(row=2, column=0, sticky="ew", pady=(14, 0))
        ttk.Button(
            footer,
            text=translator.translate("settings.restoreDefaults"),
            command=self._restoreDefaults,
        ).pack(side="left")
        ttk.Button(
            footer,
            text=translator.translate("settings.exit_app"),
            style="Danger.TButton",
            command=lambda: self.app.onClose(force=False),
        ).pack(side="right")

    def _createCard(self, parent: ttk.Frame, title: str) -> ttk.Frame:
        # Crea una sección con título y devuelve el contenedor donde se agregan los
        # controles.
        card = ttk.Frame(parent, style="Card.TFrame", padding=(16, 12))
        card.pack(fill="x", pady=(0, 12))
        ttk.Label(card, text=title, style="CardTitle.TLabel").pack(anchor="w", pady=(0, 10))
        return card

    def _buildAppearanceSection(self, parent: ttk.Frame) -> None:
        # Arma la lista de temas y muestra una vista previa de los colores del tema
        # elegido.
        translator = self.translator
        card = self._createCard(parent, translator.translate("settings.appearance"))

        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(fill="x")
        ttk.Label(row, text=translator.translate("settings.theme"), style="CardLabel.TLabel").pack(side="left")
        themes = availableThemes()
        self.theme_combo = ttk.Combobox(
            row,
            state="readonly",
            values=[translator.translate(theme.name_key) for theme in themes],
        )
        current_index = next(
            (index for index, theme in enumerate(themes) if theme.key == self.app.settings.theme),
            0,
        )
        self.theme_combo.current(current_index)
        self.theme_combo.pack(side="right", fill="x", expand=True, padx=(12, 0))
        self.theme_combo.bind("<<ComboboxSelected>>", self._onThemeSelected)

        ttk.Label(
            card, text=translator.translate("settings.theme_hint"), style="CardMuted.TLabel"
        ).pack(anchor="w", pady=(6, 10))
        ThemePreview(card, self.theme, translator, self.app.font_family).pack(fill="x")

    def _buildLanguageSection(self, parent: ttk.Frame) -> None:
        # Permite elegir español o inglés y aplicar el cambio en el momento.
        translator = self.translator
        card = self._createCard(parent, translator.translate("settings.language"))
        row = ttk.Frame(card, style="Card.TFrame")
        row.pack(fill="x")
        ttk.Label(row, text=translator.translate("settings.language"), style="CardLabel.TLabel").pack(side="left")
        self.language_combo = ttk.Combobox(
            row,
            state="readonly",
            values=[translator.translate("language.es"), translator.translate("language.en")],
        )
        self.language_combo.current(0 if self.app.settings.language == "es" else 1)
        self.language_combo.pack(side="right", fill="x", expand=True, padx=(12, 0))
        self.language_combo.bind("<<ComboboxSelected>>", self._onLanguageSelected)
        ttk.Label(
            card, text=translator.translate("settings.language_hint"), style="CardMuted.TLabel"
        ).pack(anchor="w", pady=(6, 0))

    def _buildAboutSection(self, parent: ttk.Frame) -> None:
        # Muestra autor, versión y licencia, con un botón para abrirla.
        #
        # El botón llama a `_openLicense`, que usa `getLicensePath` y
        # `openPath`.
        translator = self.translator
        card = self._createCard(parent, translator.translate("settings.about"))
        ttk.Label(
            card,
            text=f"{translator.translate('settings.author')}: Castillo-Eric86",
            style="CardLabel.TLabel",
        ).pack(anchor="w")
        ttk.Label(
            card,
            text=f"{translator.translate('settings.version')}: {__version__}",
            style="CardLabel.TLabel",
        ).pack(anchor="w", pady=(2, 0))
        ttk.Label(
            card,
            text=(
                f"{translator.translate('settings.license')}: "
                f"{translator.translate('settings.license_name')}"
            ),
            style="CardLabel.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(2, 0))
        ttk.Label(
            card,
            text=translator.translate("settings.license_hint"),
            style="CardMuted.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(6, 8))
        ttk.Button(
            card,
            text=translator.translate("settings.view_license"),
            command=self._openLicense,
        ).pack(anchor="w")

    def _buildInventorySection(self, parent: ttk.Frame) -> None:
        # Agrega los controles para elegir cuántas filas mostrar por página y a partir
        # de qué cantidad se considera bajo el stock.
        translator = self.translator
        card = self._createCard(parent, translator.translate("settings.inventory"))

        rows = ttk.Frame(card, style="Card.TFrame")
        rows.pack(fill="x")
        ttk.Label(rows, text=translator.translate("settings.rows_per_page"), style="CardLabel.TLabel").pack(side="left")
        self.rows_var = tk.StringVar(value=str(self.app.settings.rows_per_page))
        rows_spin = ttk.Spinbox(
            rows, from_=10, to=200, increment=5, width=8,
            textvariable=self.rows_var, command=self._saveRowsPerPage,
        )
        rows_spin.pack(side="right")
        rows_spin.bind("<FocusOut>", lambda _event: self._saveRowsPerPage())
        rows_spin.bind("<Return>", lambda _event: self._saveRowsPerPage())

        threshold = ttk.Frame(card, style="Card.TFrame")
        threshold.pack(fill="x", pady=(10, 0))
        ttk.Label(
            threshold, text=translator.translate("settings.low_stock_threshold"), style="CardLabel.TLabel"
        ).pack(side="left")
        self.threshold_var = tk.StringVar(value=str(self.app.settings.low_stock_threshold))
        threshold_spin = ttk.Spinbox(
            threshold, from_=0, to=999, increment=1, width=8,
            textvariable=self.threshold_var, command=self._saveLowStockThreshold,
        )
        threshold_spin.pack(side="right")
        threshold_spin.bind("<FocusOut>", lambda _event: self._saveLowStockThreshold())
        threshold_spin.bind("<Return>", lambda _event: self._saveLowStockThreshold())

        ttk.Label(
            card, text=translator.translate("settings.low_stock_hint"), style="CardMuted.TLabel",
            wraplength=340, justify="left",
        ).pack(anchor="w", pady=(10, 0))

    def _buildBehaviorSection(self, parent: ttk.Frame) -> None:
        # Agrega las casillas para confirmar la salida y crear un respaldo al cerrar la
        # aplicación.
        translator = self.translator
        card = self._createCard(parent, translator.translate("settings.behavior"))
        self.confirm_exit_var = tk.BooleanVar(value=self.app.settings.confirm_exit)
        ttk.Checkbutton(
            card,
            text=translator.translate("settings.confirm_exit"),
            variable=self.confirm_exit_var,
            style="Card.TCheckbutton",
            command=self._saveBehavior,
        ).pack(anchor="w")
        self.backup_exit_var = tk.BooleanVar(value=self.app.settings.backup_on_exit)
        ttk.Checkbutton(
            card,
            text=translator.translate("settings.backup_on_exit"),
            variable=self.backup_exit_var,
            style="Card.TCheckbutton",
            command=self._saveBehavior,
        ).pack(anchor="w", pady=(8, 0))

    def _buildDatabaseSection(self, parent: ttk.Frame) -> None:
        # Muestra la ruta de la base y agrega botones para abrir su carpeta o crear un
        # respaldo.
        translator = self.translator
        card = self._createCard(parent, translator.translate("settings.database"))
        ttk.Label(
            card, text=translator.translate("settings.database_path"), style="CardMuted.TLabel"
        ).pack(anchor="w")
        ttk.Label(
            card,
            text=str(self.app.database.path),
            style="CardLabel.TLabel",
            wraplength=340,
            justify="left",
        ).pack(anchor="w", pady=(2, 10))
        buttons = ttk.Frame(card, style="Card.TFrame")
        buttons.pack(fill="x")
        ttk.Button(
            buttons,
            text=translator.translate("settings.open_folder"),
            command=lambda: openPath(self.app.database.path.parent),
        ).pack(side="left")
        ttk.Button(
            buttons,
            text=translator.translate("settings.backup_now"),
            command=self.app.createBackup,
        ).pack(side="left", padx=(8, 0))

    # ------------------------------------------------------------------
    # Acciones
    # ------------------------------------------------------------------
    def _onThemeSelected(self, _event: tk.Event) -> None:
        # Busca la clave del tema seleccionado en la lista y le pide a la aplicación que
        # lo guarde y lo aplique.
        index = self.theme_combo.current()
        themes = availableThemes()
        if 0 <= index < len(themes):
            self.app.applyTheme(themes[index].key)

    def _onLanguageSelected(self, _event: tk.Event) -> None:
        # Cambia el idioma de la interfaz según la opción elegida.
        self.app.setLanguage("es" if self.language_combo.current() == 0 else "en")

    def _saveRowsPerPage(self) -> None:
        # Valida y guarda la cantidad de filas por página. El cambio se aplica al volver
        # a cargar la tabla.
        value = _clampText(self.rows_var.get(), 10, 200, self.app.settings.rows_per_page)
        self.rows_var.set(str(value))
        if value != self.app.settings.rows_per_page:
            self.app.settings.rows_per_page = value
            self.app.settings_manager.saveSettings()

    def _saveLowStockThreshold(self) -> None:
        # Guarda el límite que determina qué productos se resaltan y se cuentan como
        # stock bajo.
        value = _clampText(self.threshold_var.get(), 0, 999, self.app.settings.low_stock_threshold)
        self.threshold_var.set(str(value))
        if value != self.app.settings.low_stock_threshold:
            self.app.settings.low_stock_threshold = value
            self.app.settings_manager.saveSettings()

    def _saveBehavior(self) -> None:
        # Guarda las dos opciones de comportamiento con `saveSettings`.
        self.app.settings.confirm_exit = self.confirm_exit_var.get()
        self.app.settings.backup_on_exit = self.backup_exit_var.get()
        self.app.settings_manager.saveSettings()

    def _openLicense(self) -> None:
        # Abre el archivo de licencia con el programa predeterminado del sistema. Si
        # falta el archivo, muestra un resumen.
        path = getLicensePath()
        if path is None:
            messagebox.showinfo(
                self.translator.translate("settings.license"),
                self.translator.translate("settings.license_hint"),
                parent=self,
            )
            return
        openPath(path)

    def _restoreDefaults(self) -> None:
        # Pide confirmación y llama a `InventoryApp.restoreDefaults`.
        confirmed = messagebox.askyesno(
            self.translator.translate("settings.restore_confirm_title"),
            self.translator.translate("settings.restore_confirm"),
            parent=self,
        )
        if confirmed:
            self.app.restoreDefaults()


def _clampText(text: str, minimum: int, maximum: int, default: int) -> int:
    # Convierte el texto del campo numérico a un entero dentro del rango permitido. Si
    # la conversión falla, usa el valor predeterminado.
    try:
        value = int(str(text).strip())
    except ValueError:
        return default
    return max(minimum, min(maximum, value))
