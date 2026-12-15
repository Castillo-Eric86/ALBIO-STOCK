# Ventana principal: menú, barra lateral y navegación entre vistas.
#
# La arranca `main.py` con `runApp`. Desde acá se crean `InventoryView` y
# `SettingsView`, se aplica el tema con `applyTtkTheme` y se manejan los
# archivos y respaldos.

from __future__ import annotations

import os
import sqlite3
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from . import __app_name__, __version__
from .config import SettingsManager
from .database import Database, defaultDatabasePath
from .i18n import Translator
from .models import InventoryState
from .themes import applyTtkTheme, getTheme
from .transfer import readProductsFile, writeProductsFile
from .views.inventory_view import InventoryView
from .views.settings_view import SettingsView
from .widgets import pickFontFamily


class Sidebar(ttk.Frame):
    # Muestra el nombre de la aplicación, los botones de navegación y la versión
    # instalada.

    def __init__(self, parent: tk.Misc, app: "InventoryApp") -> None:
        # Arma la barra lateral y agrega un aviso si la aplicación está en modo de
        # prueba.
        super().__init__(parent, style="Sidebar.TFrame", width=200)
        self.pack_propagate(False)
        self.app = app
        translator = app.translator

        brand = ttk.Frame(self, style="Sidebar.TFrame", padding=(18, 22, 18, 8))
        brand.pack(fill="x")
        ttk.Label(
            brand,
            text="▦  " + __app_name__,
            style="SidebarTitle.TLabel",
        ).pack(anchor="w")
        ttk.Label(brand, text=translator.translate("app.subtitle"), style="SidebarSubtitle.TLabel").pack(
            anchor="w", pady=(2, 0)
        )

        nav = ttk.Frame(self, style="Sidebar.TFrame", padding=(10, 16))
        nav.pack(fill="x")
        self.buttons: dict[str, ttk.Button] = {}
        self.buttons["inventory"] = ttk.Button(
            nav,
            text="▦   " + translator.translate("nav.inventory"),
            style="Nav.TButton",
            command=lambda: app.showView("inventory"),
        )
        self.buttons["inventory"].pack(fill="x", pady=(0, 4))
        self.buttons["settings"] = ttk.Button(
            nav,
            text="⚙   " + translator.translate("nav.settings"),
            style="Nav.TButton",
            command=lambda: app.showView("settings"),
        )
        self.buttons["settings"].pack(fill="x")

        if app.demo:
            ttk.Label(
                self, text=translator.translate("app.demo"),
                style="SidebarSubtitle.TLabel", foreground=app.theme.warning,
            ).pack(anchor="w", padx=18)
            ttk.Label(
                self, text=translator.translate("app.demo_hint"),
                style="SidebarSubtitle.TLabel", wraplength=155,
            ).pack(anchor="w", padx=18, pady=(4, 0))

        bottom = ttk.Frame(self, style="Sidebar.TFrame", padding=(18, 12))
        bottom.pack(side="bottom", fill="x")
        ttk.Label(
            bottom,
            text=translator.translate("nav.version", version=__version__),
            style="SidebarVersion.TLabel",
        ).pack(anchor="w")
        ttk.Label(bottom, text="© Castillo-Eric86", style="SidebarVersion.TLabel").pack(anchor="w")
        ttk.Label(bottom, text="SQLite · Tkinter", style="SidebarVersion.TLabel").pack(anchor="w")

    def updateActive(self, key: str) -> None:
        # Resalta el botón de la sección visible.
        #
        # Cambia el estilo entre `Nav.TButton` y `NavActive.TButton`.
        # Lo llama `InventoryApp.showView`.
        for name, button in self.buttons.items():
            button.configure(style="NavActive.TButton" if name == key else "Nav.TButton")


class InventoryApp:
    # Administra la ventana principal, las vistas, los ajustes y la conexión con la base
    # de datos.

    def __init__(self, *, demo_dir: Path | None = None) -> None:
        # Carga los ajustes, abre la base y prepara la ventana antes de mostrarla. En la
        # demo usa una carpeta temporal para mantener separados los datos de prueba.
        self.root = tk.Tk()
        self.root.withdraw()
        self.demo = demo_dir is not None
        if demo_dir is None:
            self.settings_manager = SettingsManager()
            self.database = Database(defaultDatabasePath())
        else:
            self.settings_manager = SettingsManager(str(demo_dir / "settings.json"))
            self.database = Database(demo_dir / "demo.db")
        self.settings = self.settings_manager.settings
        self.translator = Translator(self.settings.language)
        self.theme = getTheme(self.settings.theme)
        self.font_family = pickFontFamily(self.root)
        try:
            self.database.initializeDatabase()
        except (OSError, sqlite3.Error):
            self.database.closeConnection()
            self.root.destroy()
            raise
        self.root.report_callback_exception = self._reportError
        self.inventory_state = InventoryState()
        self.current_view = "inventory"
        self.inventory_view: InventoryView | None = None
        self.settings_view: SettingsView | None = None
        self.container: ttk.Frame | None = None
        self.menu_bar: tk.Menu | None = None
        self._rebuild_job: str | None = None

        self.root.minsize(980, 620)
        self.root.title(f"{__app_name__} · {self.translator.translate('app.subtitle')}")
        self._centerWindow(1180, 720)
        applyTtkTheme(self.root, self.theme, self.font_family)
        self._buildMenu()
        self.container = ttk.Frame(self.root, style="Content.TFrame")
        self.container.pack(fill="both", expand=True)
        self._buildLayout()
        self.root.protocol("WM_DELETE_WINDOW", self.onClose)
        self._bindShortcuts()
        self.root.deiconify()

    # ------------------------------------------------------------------
    # Ventana y estructura
    # ------------------------------------------------------------------
    def _reportError(self, error_type, error, traceback) -> None:
        # Muestra los errores de archivos y de SQLite en una ventana. Deja que Tkinter
        # informe los demás errores de programación.
        if isinstance(error, (OSError, sqlite3.Error)):
            messagebox.showerror(
                self.translator.translate("common.error"),
                self.translator.translate("files.file_error", error=error),
                parent=self.root,
            )
        else:
            tk.Tk.report_callback_exception(self.root, error_type, error, traceback)

    def _centerWindow(self, width: int, height: int) -> None:
        # Centra la ventana principal en la pantalla.
        #
        # Usa `winfo_screenwidth`/`screenheight` y `geometry`. Se llama una
        # sola vez al iniciar.
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        width = min(width, max(980, screen_width - 24))
        height = min(height, max(620, screen_height - 100))
        x = max(0, (screen_width - width) // 2)
        y = max(0, (screen_height - height - 60) // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _buildLayout(self) -> None:
        # Crea la barra lateral y el área de contenido, y muestra la vista.
        #
        # Llama a `Sidebar`, empaqueta el `content` y termina en
        # `showView(self.current_view)`.
        self.sidebar = Sidebar(self.container, self)
        self.sidebar.pack(side="left", fill="y")
        self.content = ttk.Frame(self.container, style="Content.TFrame")
        self.content.pack(side="left", fill="both", expand=True)
        self.showView(self.current_view)

    def showView(self, key: str) -> None:
        # Reemplaza la vista actual por la de inventario o ajustes y resalta la sección
        # elegida en la barra lateral.
        self.current_view = key
        for child in self.content.winfo_children():
            child.destroy()
        if key == "settings":
            self.inventory_view = None
            self.settings_view = SettingsView(self.content, self)
            self.settings_view.pack(fill="both", expand=True)
        else:
            self.settings_view = None
            self.inventory_view = InventoryView(self.content, self)
            self.inventory_view.pack(fill="both", expand=True)
        self.sidebar.updateActive(key)

    def rebuildUi(self) -> None:
        # Rehace la interfaz conservando el estado (tema o idioma nuevo).
        #
        # Vuelve a crear el menú con `_buildMenu` y todo el contenido con
        # `_buildLayout`. El estado del inventario vive en
        # `self.inventory_state`, así no se pierde la búsqueda ni la página.
        self._rebuild_job = None
        self.root.title(f"{__app_name__} · {self.translator.translate('app.subtitle')}")
        self._buildMenu()
        if self.container is not None:
            self.container.destroy()
        self.container = ttk.Frame(self.root, style="Content.TFrame")
        self.container.pack(fill="both", expand=True)
        self._buildLayout()

    def _scheduleRebuild(self) -> None:
        # Agrupa varios cambios seguidos en un solo redibujado.
        #
        # Cancela el trabajo anterior con `after_cancel` y programa
        # `rebuildUi` 40 ms después. Así cambiar tema e idioma a la vez no
        # reconstruye la interfaz dos veces.
        if self._rebuild_job is not None:
            self.root.after_cancel(self._rebuild_job)
        self._rebuild_job = self.root.after(40, self.rebuildUi)

    def applyTheme(self, key: str) -> None:
        # Guarda el tema elegido, aplica sus colores y programa la actualización de la
        # interfaz.
        self.settings.theme = key
        self.settings_manager.saveSettings()
        self.theme = getTheme(key)
        applyTtkTheme(self.root, self.theme, self.font_family)
        self._scheduleRebuild()

    def setLanguage(self, code: str) -> None:
        # Aplica y guarda un idioma nuevo.
        #
        # Llama a `SettingsManager.saveSettings`, `Translator.setLanguage`
        # y `_scheduleRebuild`. Lo usa `SettingsView`.
        self.settings.language = code
        self.settings_manager.saveSettings()
        self.translator.setLanguage(code)
        self._scheduleRebuild()

    def restoreDefaults(self) -> None:
        # Vuelve a los ajustes de fábrica y redibuja.
        #
        # Llama a `SettingsManager.resetSettings`, actualiza el traductor y
        # el tema, repinta con `applyTtkTheme` y programa el redibujado.
        # Lo usa `SettingsView._restoreDefaults`.
        self.settings = self.settings_manager.resetSettings()
        self.translator.setLanguage(self.settings.language)
        self.theme = getTheme(self.settings.theme)
        applyTtkTheme(self.root, self.theme, self.font_family)
        self._scheduleRebuild()

    # ------------------------------------------------------------------
    # Menú
    # ------------------------------------------------------------------
    def _buildMenu(self) -> None:
        # Crea la barra de menú (Archivo y Ayuda) con los colores del tema.
        #
        # Si ya existe un menú, lo destruye primero. Cada opción llama a un
        # método de esta clase: `importCsv`, `importJson`, `exportCsv`,
        # `exportJson`, `createBackup`, `onClose` o `showAbout`.
        if self.menu_bar is not None:
            self.root.config(menu="")
            self.menu_bar.destroy()
        translator = self.translator
        colors = {
            "bg": self.theme.surface,
            "fg": self.theme.text,
            "activebackground": self.theme.accent,
            "activeforeground": self.theme.accent_text,
            "bd": 0,
            "relief": "flat",
        }
        self.menu_bar = tk.Menu(self.root, tearoff=0, **colors)

        file_menu = tk.Menu(self.menu_bar, tearoff=0, **colors)
        file_menu.add_command(
            label=translator.translate("files.importCsv"),
            accelerator="Ctrl+I",
            command=self.importCsv,
        )
        file_menu.add_command(label=translator.translate("files.importJson"), command=self.importJson)
        file_menu.add_separator()
        file_menu.add_command(
            label=translator.translate("files.exportCsv"),
            accelerator="Ctrl+Shift+E",
            command=self.exportCsv,
        )
        file_menu.add_command(label=translator.translate("files.exportJson"), command=self.exportJson)
        file_menu.add_separator()
        file_menu.add_command(label=translator.translate("files.backup"), command=self.createBackup)
        file_menu.add_separator()
        file_menu.add_command(
            label=translator.translate("files.exit"), accelerator="Ctrl+Q", command=self.onClose
        )
        self.menu_bar.add_cascade(label=translator.translate("files.menu"), menu=file_menu)

        help_menu = tk.Menu(self.menu_bar, tearoff=0, **colors)
        help_menu.add_command(label=translator.translate("help.about"), command=self.showAbout)
        self.menu_bar.add_cascade(label=translator.translate("help.menu"), menu=help_menu)
        self.root.config(menu=self.menu_bar)

    # ------------------------------------------------------------------
    # Importar / exportar / respaldo
    # ------------------------------------------------------------------
    def importCsv(self) -> None:
        # Importa productos desde un CSV (atajo Ctrl+I).
        self._importProducts("csv")

    def importJson(self) -> None:
        # Importa productos desde un JSON.
        self._importProducts("json")

    def exportCsv(self) -> None:
        # Exporta todo el inventario a CSV (atajo Ctrl+Shift+E).
        self._exportProducts("csv")

    def exportJson(self) -> None:
        # Exporta todo el inventario a JSON.
        self._exportProducts("json")

    def _importProducts(self, kind: str) -> None:
        # Lee el archivo y muestra cuántos productos se pueden importar. Tras la
        # confirmación, crea un respaldo antes de guardar los cambios y actualizar la
        # tabla.
        translator = self.translator
        pattern = "*.csv" if kind == "csv" else "*.json"
        path = filedialog.askopenfilename(
            parent=self.root,
            title=translator.translate("files.import_title"),
            filetypes=[(kind.upper(), pattern), (translator.translate("files.all"), "*.*")],
        )
        if not path:
            return
        try:
            products, errors = readProductsFile(path)
        except Exception as error:  # noqa: BLE001 - se muestra al usuario
            messagebox.showerror(
                translator.translate("files.import_title"),
                translator.translate("files.import_invalid", error=error),
                parent=self.root,
            )
            return
        title = translator.translate("files.import_title")
        details = ""
        if errors:
            details = translator.translate("files.import_errors", details="\n".join(errors[:5]))
        if not products:
            messagebox.showinfo(
                title, translator.translate("files.import_empty") + details, parent=self.root
            )
            return
        warning = translator.translate(
            "files.import_warning", file=os.path.basename(path), count=len(products), skipped=len(errors)
        )
        if not messagebox.askyesno(title, warning + details, parent=self.root, icon="warning"):
            return
        try:
            self.database.createBackup()
        except (OSError, sqlite3.Error) as error:
            messagebox.showerror(
                title, translator.translate("files.import_backup_failed", error=error), parent=self.root
            )
            return
        try:
            result = self.database.importProducts(products)
        except (sqlite3.Error, OverflowError, ValueError) as error:
            messagebox.showerror(
                title, translator.translate("files.import_failed", error=error), parent=self.root
            )
            return
        message = translator.translate(
            "files.import_done",
            inserted=result.inserted,
            updated=result.updated,
            skipped=len(errors),
        )
        messagebox.showinfo(title, message, parent=self.root)
        if self.inventory_view is not None:
            self.inventory_view.reloadInventory()

    def _exportProducts(self, kind: str) -> None:
        # Verifica el formato y el destino elegidos antes de exportar el inventario
        # completo. Evita reemplazar la base o el archivo de ajustes.
        translator = self.translator
        products = self.database.allProducts()
        if not products:
            messagebox.showinfo(
                translator.translate("files.export_title"),
                translator.translate("files.export_empty"),
                parent=self.root,
            )
            return
        default_name = f"inventario-{datetime.now():%Y%m%d}.{kind}"
        path = filedialog.asksaveasfilename(
            parent=self.root,
            title=translator.translate("files.export_title"),
            defaultextension=f".{kind}",
            initialfile=default_name,
            filetypes=[(kind.upper(), f"*.{kind}"), (translator.translate("files.all"), "*.*")],
        )
        if not path:
            return
        destination = Path(path)
        if (
            destination.suffix.lower() != f".{kind}"
            or destination.resolve() == self.database.path.resolve()
            or destination.resolve() == Path(self.settings_manager.path).resolve()
        ):
            messagebox.showerror(
                translator.translate("files.export_title"),
                translator.translate("files.export_invalid", kind=kind),
                parent=self.root,
            )
            return
        confirmed = messagebox.askyesno(
            translator.translate("files.export_title"),
            translator.translate("files.export_warning", count=len(products), file=os.path.basename(path)),
            parent=self.root,
            icon="warning",
        )
        if not confirmed:
            return
        try:
            writeProductsFile(path, products)
        except Exception as error:  # noqa: BLE001 - se muestra al usuario
            messagebox.showerror(
                translator.translate("files.export_title"),
                translator.translate("files.file_error", error=error),
                parent=self.root,
            )
            return
        messagebox.showinfo(
            translator.translate("files.export_title"),
            translator.translate("files.export_done", count=len(products), path=path),
            parent=self.root,
        )

    def createBackup(self, silent: bool = False) -> None:
        # Crea una copia de la base. Al salir, solo muestra un aviso si falla el
        # respaldo.
        translator = self.translator
        try:
            path = self.database.createBackup()
        except Exception as error:  # noqa: BLE001 - se muestra al usuario
            messagebox.showerror(
                translator.translate("files.backup_title"),
                translator.translate("files.file_error", error=error),
                parent=self.root,
            )
            return
        if not silent:
            messagebox.showinfo(
                translator.translate("files.backup_title"),
                translator.translate("files.backup_done", path=path),
                parent=self.root,
            )

    def showAbout(self) -> None:
        # Muestra la versión y los atajos en un mensaje.
        messagebox.showinfo(
            self.translator.translate("about.title"),
            self.translator.translate("about.text", version=__version__),
            parent=self.root,
        )

    # ------------------------------------------------------------------
    # Salida y atajos
    # ------------------------------------------------------------------
    def onClose(self, force: bool = False) -> None:
        # Pide confirmación si corresponde, crea el respaldo si está habilitado y cierra
        # la conexión antes de cerrar la ventana.
        if not force and self.settings.confirm_exit:
            if not messagebox.askyesno(
                self.translator.translate("exit.title"),
                self.translator.translate("exit.confirm"),
                parent=self.root,
            ):
                return
        if self.settings.backup_on_exit:
            self.createBackup(silent=True)
        self.database.closeConnection()
        self.root.destroy()

    def _bindShortcuts(self) -> None:
        # Asocia los atajos de teclado a la ventana principal para que no se activen
        # mientras se completa el formulario de un producto.
        self.root.bind("<Control-n>", lambda _event: self._shortcutNew())
        self.root.bind("<Control-f>", lambda _event: self._shortcutSearch())
        self.root.bind("<Control-i>", lambda _event: self.importCsv())
        self.root.bind("<Control-Shift-e>", lambda _event: self.exportCsv())
        self.root.bind("<Control-Shift-E>", lambda _event: self.exportCsv())
        self.root.bind("<Control-q>", lambda _event: self.onClose())

    def _shortcutNew(self) -> None:
        # Abre el formulario de producto desde cualquier vista.
        if self.current_view != "inventory":
            self.showView("inventory")
        if self.inventory_view is not None:
            self.inventory_view.openProductDialog()

    def _shortcutSearch(self) -> None:
        # Lleva el foco al buscador del inventario.
        if self.current_view != "inventory":
            self.showView("inventory")
        if self.inventory_view is not None:
            self.inventory_view.search_entry.focus_set()


def runApp() -> None:
    # Inicia la aplicación y espera las acciones del usuario. Si no se puede abrir la
    # base, muestra el motivo del error.
    try:
        app = InventoryApp()
    except (sqlite3.Error, OSError) as error:
        translator = Translator(SettingsManager().settings.language)
        messagebox.showerror(__app_name__, translator.translate("files.open_failed", error=error))
        return
    app.root.mainloop()
