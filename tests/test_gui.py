"""Pruebas de Tkinter con una base y ajustes temporales."""

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from inventory_app.app import InventoryApp
from inventory_app.dialogs import ProductDialog
from inventory_app.models import Product
from inventory_app.themes import THEMES
from inventory_app.transfer import readProductsFile


@unittest.skipUnless(os.getenv("ALBIOSTOCK_GUI_TESTS") == "1", "Requiere pantalla de pruebas")
class InterfaceTests(unittest.TestCase):
    # Prueba los formularios, los filtros y el manejo de archivos en la interfaz de
    # Tkinter.

    def setUp(self) -> None:
        # Abre la aplicación con una base y ajustes temporales y registra los errores de
        # la interfaz.
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        env = patch.dict(os.environ, INVENTORY_DB_PATH=str(self.folder / "demo.db"))
        env.start()
        self.addCleanup(env.stop)
        config = patch("inventory_app.config.getConfigDir", return_value=temporary.name)
        config.start()
        self.addCleanup(config.stop)
        self.app = InventoryApp()
        self.addCleanup(self.app.root.destroy)
        self.addCleanup(self.app.database.closeConnection)
        self.root = self.app.root
        self.errors = []
        self.root.report_callback_exception = lambda _, error, tb: self.errors.append(error)
        self.root.update()
        self.view = self.app.inventory_view

    def tearDown(self) -> None:
        # Confirma que Tkinter no haya informado errores durante la prueba.
        self.assertEqual(self.errors, [])

    def testProductFormAndDelete(self) -> None:
        # Prueba la validación del formulario, el alta, el cambio de cantidad y la
        # eliminación de un producto.
        def fill(dialog, window):
            # Simula el ingreso de un ID y un precio inválidos antes de guardar un
            # producto con datos correctos.
            dialog.id_var.set(str(2**63))
            dialog._saveProduct()
            self.assertTrue(dialog.error_var.get())
            dialog.id_var.set("1")
            dialog.name_var.set("Café")
            dialog.price_var.set("NaN")
            dialog.quantity_var.set("8")
            dialog._saveProduct()
            self.assertTrue(dialog.error_var.get())
            dialog.price_var.set("12,345")
            dialog._saveProduct()

        def edit(dialog, window):
            # Modifica solo la cantidad para comprobar que el precio conserve todos sus
            # decimales.
            dialog.quantity_var.set("3")
            dialog._saveProduct()

        with patch.object(ProductDialog, "wait_window", fill):
            self.view.openProductDialog()
        self.assertEqual(self.app.database.getProduct(1), Product(1, "Café", 12.345, 8))
        self.view.tree.selection_set("1")
        with patch.object(ProductDialog, "wait_window", edit):
            self.view.editSelected()
        self.assertEqual(self.app.database.getProduct(1), Product(1, "Café", 12.345, 3))
        self.view.tree.selection_set("1")
        with patch("tkinter.messagebox.askyesno", return_value=True):
            self.view.deleteSelected()
        self.assertEqual(self.app.database.allProducts(), [])

    def testImportBackupAndExport(self) -> None:
        # Verifica que la importación respalde los datos anteriores, omita filas
        # incompletas y permita exportar los cambios.
        self.app.database.addProduct(Product(1, "Anterior", 1, 7))
        source = self.folder / "demo.csv"
        source.write_text(
            "id,name,price,quantity\n1,Nuevo,2,4\n2,Incompleto,,2\n", encoding="utf-8"
        )
        target = self.folder / "export.json"
        with patch("tkinter.filedialog.askopenfilename", return_value=str(source)), \
                patch("tkinter.messagebox.askyesno", return_value=True), \
                patch("tkinter.messagebox.showinfo") as info:
            self.app.importCsv()
            self.assertIn("Omitidos: 1", info.call_args.args[1])
            with patch("tkinter.filedialog.asksaveasfilename", return_value=str(target)):
                self.app.exportJson()
        self.assertEqual(readProductsFile(target), ([Product(1, "Nuevo", 2, 4)], []))
        backup, = self.app.database.backup_dir.glob("*.db")
        with closing(sqlite3.connect(backup)) as connection:
            self.assertEqual(connection.execute("SELECT name FROM products").fetchone()[0], "Anterior")

    def testFailedBackupCancelsImport(self) -> None:
        # Simula un error de permisos y comprueba que la importación se cancele si falla
        # el respaldo.
        source = self.folder / "products.json"
        source.write_text('[{"id":1,"name":"Sal","price":1,"quantity":2}]', encoding="utf-8")
        with patch("tkinter.filedialog.askopenfilename", return_value=str(source)), \
                patch("tkinter.messagebox.askyesno", return_value=True), \
                patch("tkinter.messagebox.showerror") as error, \
                patch.object(self.app.database, "createBackup", side_effect=PermissionError):
            self.app.importJson()
            error.assert_called_once()
        self.assertEqual(self.app.database.allProducts(), [])

    def testFiltersSurviveThemeAndLanguageChanges(self) -> None:
        # Comprueba que se mantenga la búsqueda al cambiar de idioma y de tema y que los
        # filtros entren en la ventana mínima.
        self.app.database.addProduct(Product(1, "Sal", 1, 7))
        self.app.database.addProduct(Product(2, "Leche", 2, 0))
        self.root.geometry("980x620")
        self.view.search_var.set("Leche")
        self.app.showView("settings")
        self.app.setLanguage("en")
        for theme in THEMES:
            self.app.applyTheme(theme)
            self.root.after(70, self.root.quit)
            self.root.mainloop()
            self.root.update()
        self.app.showView("inventory")
        self.root.update()
        view = self.app.inventory_view
        self.assertEqual(view.tree.get_children(), ("2",))
        self.assertEqual(view.tree.heading("name")["text"], "Name")
        # La grilla reparte píxeles sobrantes. Deben entrar todos los controles
        # sin recortes, aunque los dos campos no midan exactamente lo mismo.
        for control in view.price_max_entry.master.winfo_children():
            self.assertTrue(control.winfo_ismapped())
            self.assertGreaterEqual(control.winfo_width(), control.winfo_reqwidth())
        view.clearFilters()
        self.assertEqual(view.tree.get_children(), ("1", "2"))


@unittest.skipUnless(os.getenv("ALBIOSTOCK_GUI_TESTS") == "1", "Requiere pantalla de pruebas")
class DemoTests(unittest.TestCase):
    # Revisa que el modo de prueba mantenga separados los datos de ejemplo y los del
    # usuario.

    def testDemoIsTemporaryAndIgnoresRealPaths(self) -> None:
        # Comprueba que la demo use rutas temporales, cargue los 30 productos y elimine
        # sus archivos al salir.
        from demo import demoApp

        with patch("inventory_app.app.defaultDatabasePath", side_effect=AssertionError), \
                patch("inventory_app.config.getConfigDir", side_effect=AssertionError), \
                demoApp() as app:
            try:
                paths = [app.database.path, Path(app.settings_manager.path)]
                self.assertTrue(app.demo)
                self.assertEqual(app.database.getStats(5).product_count, 30)
                app.settings_manager.saveSettings()
                self.assertTrue(all(path.is_file() for path in paths))
            finally:
                app.root.destroy()
        self.assertFalse(any(path.exists() for path in paths))
