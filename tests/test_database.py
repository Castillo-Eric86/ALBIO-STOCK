# Pruebas de la capa de datos.

from __future__ import annotations

import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from inventory_app.database import Database, ProductChangedError
from inventory_app.models import SQLITE_MAX_INT, InventoryFilters, Product


class DatabaseTests(unittest.TestCase):
    # Pruebas de la base de datos.
    def setUp(self) -> None:
        # Crea una base temporal vacía para que cada prueba empiece con los mismos
        # datos.
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "data.db"
        self.db = Database(self.db_path)
        self.db.initializeDatabase()

    def tearDown(self) -> None:
        # Cierra la conexión antes de borrar los archivos temporales.
        self.db.closeConnection()
        self.tmp.cleanup()

    def _seed(self) -> None:
        # Carga productos de ejemplo para las pruebas.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        self.db.addProduct(Product(2, "Fideos", 1.0, 2))
        self.db.addProduct(Product(3, "Sal", 0.5, 0))

    def testAddAndGet(self) -> None:
        # Comprueba que se pueda recuperar un producto por ID y que la búsqueda devuelva
        # None si el ID no existe.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        product = self.db.getProduct(1)
        self.assertIsNotNone(product)
        assert product is not None
        self.assertEqual(product.name, "Arroz")
        self.assertEqual(product.price, 2.5)
        self.assertEqual(product.quantity, 10)
        self.assertIsNone(self.db.getProduct(99))

    def testUpdateAllowsIdChange(self) -> None:
        # Verifica que al cambiar el ID se conserven los datos actualizados y quede
        # libre el ID anterior.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        self.db.updateProduct(1, Product(7, "Arroz largo", 3.0, 4))
        self.assertIsNone(self.db.getProduct(1))
        updated = self.db.getProduct(7)
        assert updated is not None
        self.assertEqual(updated.name, "Arroz largo")
        self.assertEqual(updated.quantity, 4)

    def testDelete(self) -> None:
        # Comprueba que el producto eliminado deje de aparecer al buscarlo por ID.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        self.db.deleteProduct(1)
        self.assertIsNone(self.db.getProduct(1))

    def testExistsAndNextId(self) -> None:
        # Verifica la detección de ID repetidos y la sugerencia del próximo ID
        # disponible.
        self.db.addProduct(Product(5, "Arroz", 2.5, 10))
        self.assertTrue(self.db.productExists(5))
        self.assertFalse(self.db.productExists(5, exclude_id=5))
        self.assertEqual(self.db.nextAvailableId(), 6)

    def testFiltersAndSorting(self) -> None:
        # Prueba la búsqueda por nombre, los filtros de stock y precio y el orden
        # alfabético descendente.
        self._seed()
        filters = InventoryFilters(search="fi")
        products, total = self.db.listProducts(filters, low_stock_threshold=5)
        self.assertEqual(total, 1)
        self.assertEqual(products[0].name, "Fideos")

        filters = InventoryFilters(stock_status="low")
        _, total = self.db.listProducts(filters, low_stock_threshold=5)
        self.assertEqual(total, 1)

        filters = InventoryFilters(stock_status="out")
        _, total = self.db.listProducts(filters, low_stock_threshold=5)
        self.assertEqual(total, 1)

        filters = InventoryFilters(stock_status="ok")
        _, total = self.db.listProducts(filters, low_stock_threshold=5)
        self.assertEqual(total, 1)

        filters = InventoryFilters(price_min=1.0, price_max=2.6)
        _, total = self.db.listProducts(filters, low_stock_threshold=5)
        self.assertEqual(total, 2)

        filters = InventoryFilters(sort_key="name", sort_reverse=True)
        products, _ = self.db.listProducts(filters, low_stock_threshold=5)
        self.assertEqual([p.name for p in products], ["Sal", "Fideos", "Arroz"])

    def testPagination(self) -> None:
        # Comprueba que cada página devuelva las filas que le corresponden y mantenga el
        # total de resultados.
        for index in range(1, 8):
            self.db.addProduct(Product(index, f"Producto {index}", 1.0, 1))
        filters = InventoryFilters()
        page, total = self.db.listProducts(filters, limit=3, offset=0)
        self.assertEqual(total, 7)
        self.assertEqual(len(page), 3)
        page, _ = self.db.listProducts(filters, limit=3, offset=6)
        self.assertEqual(len(page), 1)

    def testStats(self) -> None:
        # Verifica los totales de productos, unidades, valor del inventario y niveles de
        # stock.
        self._seed()
        stats = self.db.getStats(low_stock_threshold=5)
        self.assertEqual(stats.product_count, 3)
        self.assertEqual(stats.unit_count, 12)
        self.assertAlmostEqual(stats.total_value, 27.0)
        self.assertEqual(stats.low_stock_count, 1)
        self.assertEqual(stats.out_of_stock_count, 1)

    def testImportUpserts(self) -> None:
        # Comprueba que una misma importación pueda actualizar un producto existente y
        # agregar otro.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        result = self.db.importProducts(
            [Product(1, "Arroz premium", 3.5, 8), Product(2, "Fideos", 1.0, 2)]
        )
        self.assertEqual(result.updated, 1)
        self.assertEqual(result.inserted, 1)
        updated = self.db.getProduct(1)
        assert updated is not None
        self.assertEqual(updated.name, "Arroz premium")

    def testBackup(self) -> None:
        # Abre el respaldo y verifica que contenga todos los productos de prueba.
        self._seed()
        backup_path = self.db.createBackup()
        self.assertTrue(backup_path.exists())
        # `with sqlite3.connect` no cierra la conexión en Windows: se usa closing.
        with closing(sqlite3.connect(backup_path)) as connection:
            count = connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        self.assertEqual(count, 3)

    def testFailedImportDoesNotLeakIntoNextCommit(self) -> None:
        # Comprueba que los cambios de una importación fallida no se guarden en la
        # operación siguiente.
        self._seed()
        with self.assertRaises(OverflowError):
            self.db.importProducts([
                Product(1, "Cambio", 10, 3),
                Product(4, "Nuevo", 2, 8),
                Product(5, "Fuera de rango", 3, SQLITE_MAX_INT + 1),
            ])
        self.assertFalse(self.db.openConnection().in_transaction)
        self.db.addProduct(Product(6, "Otro producto", 1, 8))
        self.db.closeConnection()
        self.assertEqual(self.db.getProduct(1), Product(1, "Arroz", 2.5, 10))
        self.assertIsNone(self.db.getProduct(4))

    def testDuplicateIdReleasesWriteLock(self) -> None:
        # Verifica que un ID repetido no deje una transacción abierta que impida crear
        # respaldos.
        self._seed()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.addProduct(Product(1, "Repetido", 10, 1))
        self.assertFalse(self.db.openConnection().in_transaction)
        self.assertTrue(self.db.createBackup().is_file())

    def testConcurrentChangeIsNotOverwrittenOrDeleted(self) -> None:
        # Simula dos ventanas y comprueba que una edición pendiente no sobrescriba ni
        # borre los cambios de la otra.
        self._seed()
        original = self.db.getProduct(1)
        other = Database(self.db_path)
        changed = Product(1, "Arroz", 2.5, 300)
        try:
            other.updateProduct(1, changed)
            with self.assertRaises(ProductChangedError):
                self.db.updateProduct(1, Product(2, "Arroz", 4, 7), expected=original)
            with self.assertRaises(ProductChangedError):
                self.db.deleteProduct(1, expected=original)
            self.assertEqual(other.getProduct(1), changed)
            other.deleteProduct(1)
            with self.assertRaises(ProductChangedError):
                self.db.updateProduct(1, changed, expected=changed)
        finally:
            other.closeConnection()

    def testLiteralSearch(self) -> None:
        # Comprueba que la búsqueda tome los signos del nombre como texto literal.
        self._seed()
        self.db.addProduct(Product(4, "Leche_3%!", 1, 1))
        for text in ("_", "%", "!", "_3%!"):
            rows, total = self.db.listProducts(InventoryFilters(search=text))
            self.assertEqual(total, 1)
            self.assertEqual(rows[0].product_id, 4)

    def testLargeIdAndTotal(self) -> None:
        # Prueba la sugerencia de un ID libre y la suma de unidades al alcanzar el
        # límite de enteros de SQLite.
        self.db.addProduct(Product(SQLITE_MAX_INT, "Sal", 1, SQLITE_MAX_INT))
        self.assertEqual(self.db.nextAvailableId(), 1)
        self.db.addProduct(Product(1, "Agua", 0, 2))
        self.assertEqual(self.db.nextAvailableId(), 2)
        self.assertEqual(self.db.getStats(5).unit_count, SQLITE_MAX_INT + 2)

    def testBackupRotationPreservesUnrelatedFiles(self) -> None:
        # Verifica que se conserven diez respaldos automáticos y que las copias manuales
        # queden intactas.
        self.db.backup_dir.mkdir()
        manual = self.db.backup_dir / "data-0000-manual.db"
        manual.write_bytes(b"manual")
        backups = [self.db.createBackup() for _ in range(12)]
        self.assertEqual(len(set(backups)), 12)
        self.assertEqual(sum(path.exists() for path in backups), 10)
        self.assertEqual(manual.read_bytes(), b"manual")

    @unittest.skipUnless(os.name == "posix", "Permisos POSIX")
    def testPrivateDatabaseAndBackup(self) -> None:
        # Comprueba que otros usuarios del sistema no reciban permisos sobre la base
        # nueva y su respaldo.
        for path in (self.db_path, self.db.createBackup()):
            self.assertEqual(path.stat().st_mode & 0o077, 0)

    def testFailedMigrationLeavesOriginalTable(self) -> None:
        # Provoca un error de migración y comprueba que la tabla original siga
        # disponible.
        connection = self.db.openConnection()
        connection.execute("CREATE TABLE inventory(itemId INTEGER)")
        with self.assertRaises(sqlite3.OperationalError):
            self.db.initializeDatabase()
        self.assertFalse(connection.in_transaction)
        self.assertEqual(connection.execute("SELECT COUNT(*) FROM inventory").fetchone()[0], 0)

    def testInventoryTableMigration(self) -> None:
        # Verifica que se copien los productos válidos de la edición simple, se omitan
        # los ID repetidos y se conserve la tabla original.
        simple_path = Path(self.tmp.name) / "simple.db"
        connection = sqlite3.connect(simple_path)
        connection.execute(
            "CREATE TABLE inventory(itemId INTEGER, itemName TEXT, itemPrice REAL, itemQuantity INTEGER)"
        )
        connection.executemany(
            "INSERT INTO inventory VALUES (?, ?, ?, ?)",
            [
                (1, "Manzana", 1.5, 3),
                (1, "Manzana duplicada", 1.5, 2),
                (2, "Pera", 2.0, 4),
                (None, "Sin id", 0.0, 0),
                ("abc", "ID inválido", 0, 1),
                (3, "Cantidad inválida", 3, "texto"),
            ],
        )
        connection.commit()
        connection.close()

        database = Database(simple_path)
        try:
            database.initializeDatabase()
            products = database.allProducts()
            # Otra conexión de lectura: también se cierra con closing.
            with closing(sqlite3.connect(simple_path)) as check:
                tables = {
                    row[0]
                    for row in check.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table'"
                    )
                }
        finally:
            # Sin esto, Windows no deja borrar la carpeta temporal.
            database.closeConnection()
        self.assertEqual([p.product_id for p in products], [1, 2])
        self.assertIn("inventory_source_backup", tables)
        self.assertIn("products", tables)


if __name__ == "__main__":
    unittest.main()
