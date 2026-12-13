# Pruebas de la capa de datos.

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from inventory_app.database import Database
from inventory_app.models import InventoryFilters, Product


class DatabaseTests(unittest.TestCase):
    # Pruebas de la base de datos.
    def setUp(self) -> None:
        # Prepara el entorno de cada prueba.
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "data.db"
        self.db = Database(self.db_path)
        self.db.initializeDatabase()

    def tearDown(self) -> None:
        # Limpia el entorno después de cada prueba.
        self.db.closeConnection()
        self.tmp.cleanup()

    def _seed(self) -> None:
        # Carga productos de ejemplo para las pruebas.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        self.db.addProduct(Product(2, "Fideos", 1.0, 2))
        self.db.addProduct(Product(3, "Sal", 0.5, 0))

    def testAddAndGet(self) -> None:
        # Verifica: add and get.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        product = self.db.getProduct(1)
        self.assertIsNotNone(product)
        assert product is not None
        self.assertEqual(product.name, "Arroz")
        self.assertEqual(product.price, 2.5)
        self.assertEqual(product.quantity, 10)
        self.assertIsNone(self.db.getProduct(99))

    def testUpdateAllowsIdChange(self) -> None:
        # Verifica: update allows id change.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        self.db.updateProduct(1, Product(7, "Arroz largo", 3.0, 4))
        self.assertIsNone(self.db.getProduct(1))
        updated = self.db.getProduct(7)
        assert updated is not None
        self.assertEqual(updated.name, "Arroz largo")
        self.assertEqual(updated.quantity, 4)

    def testDelete(self) -> None:
        # Verifica: delete.
        self.db.addProduct(Product(1, "Arroz", 2.5, 10))
        self.db.deleteProduct(1)
        self.assertIsNone(self.db.getProduct(1))

    def testExistsAndNextId(self) -> None:
        # Verifica: exists and next id.
        self.db.addProduct(Product(5, "Arroz", 2.5, 10))
        self.assertTrue(self.db.productExists(5))
        self.assertFalse(self.db.productExists(5, exclude_id=5))
        self.assertEqual(self.db.nextAvailableId(), 6)

    def testFiltersAndSorting(self) -> None:
        # Verifica: filters and sorting.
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
        # Verifica: pagination.
        for index in range(1, 8):
            self.db.addProduct(Product(index, f"Producto {index}", 1.0, 1))
        filters = InventoryFilters()
        page, total = self.db.listProducts(filters, limit=3, offset=0)
        self.assertEqual(total, 7)
        self.assertEqual(len(page), 3)
        page, _ = self.db.listProducts(filters, limit=3, offset=6)
        self.assertEqual(len(page), 1)

    def testStats(self) -> None:
        # Verifica: stats.
        self._seed()
        stats = self.db.getStats(low_stock_threshold=5)
        self.assertEqual(stats.product_count, 3)
        self.assertEqual(stats.unit_count, 12)
        self.assertAlmostEqual(stats.total_value, 27.0)
        self.assertEqual(stats.low_stock_count, 1)
        self.assertEqual(stats.out_of_stock_count, 1)

    def testImportUpserts(self) -> None:
        # Verifica: import upserts.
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
        # Verifica: backup.
        self._seed()
        backup_path = self.db.createBackup()
        self.assertTrue(backup_path.exists())
        # `with sqlite3.connect` no cierra la conexión en Windows: se usa closing.
        with closing(sqlite3.connect(backup_path)) as connection:
            count = connection.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        self.assertEqual(count, 3)

    def testLegacyMigration(self) -> None:
        # Verifica: legacy migration.
        legacy_path = Path(self.tmp.name) / "legacy.db"
        connection = sqlite3.connect(legacy_path)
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
            ],
        )
        connection.commit()
        connection.close()

        database = Database(legacy_path)
        try:
            database.initializeDatabase()
            products = database.allProducts()
            # Otra conexión de lectura: también se cierra con closing.
            with closing(sqlite3.connect(legacy_path)) as check:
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
        self.assertIn("inventory_legacy_backup", tables)
        self.assertIn("products", tables)


if __name__ == "__main__":
    unittest.main()
