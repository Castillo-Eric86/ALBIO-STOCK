# Pruebas de importación y exportación de archivos.

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from inventory_app.models import Product
from inventory_app.transfer import readProductsFile, writeProductsFile


class TransferTests(unittest.TestCase):
    # Pruebas de importación y exportación.
    def setUp(self) -> None:
        # Prepara el entorno de cada prueba.
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.products = [
            Product(1, "Arroz", 2.5, 10),
            Product(2, "Fideos", 1.0, 2),
        ]

    def tearDown(self) -> None:
        # Limpia el entorno después de cada prueba.
        self.tmp.cleanup()

    def testCsvRoundtrip(self) -> None:
        # Verifica: csv roundtrip.
        path = self.dir / "products.csv"
        writeProductsFile(path, self.products)
        loaded, errors = readProductsFile(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded, self.products)

    def testJsonRoundtrip(self) -> None:
        # Verifica: json roundtrip.
        path = self.dir / "products.json"
        writeProductsFile(path, self.products)
        loaded, errors = readProductsFile(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded, self.products)

    def testLegacyCsvHeaders(self) -> None:
        # Verifica: legacy csv headers.
        path = self.dir / "legacy.csv"
        path.write_text(
            "itemId,itemName,itemPrice,itemQuantity\n"
            "3,Sal,0.5,7\n"
            "4,Azúcar,1.25,2\n",
            encoding="utf-8",
        )
        loaded, errors = readProductsFile(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded[0], Product(3, "Sal", 0.5, 7))
        self.assertEqual(loaded[1], Product(4, "Azúcar", 1.25, 2))

    def testInvalidRowsAreReported(self) -> None:
        # Verifica: invalid rows are reported.
        path = self.dir / "broken.csv"
        path.write_text(
            "id,name,price,quantity\n"
            "1,Arroz,2.5,10\n"
            "x,Fideos,1.0,2\n"
            "2,,1.0,2\n"
            "3,Sal,-1,2\n"
            "1,Repetido,1.0,1\n",
            encoding="utf-8",
        )
        loaded, errors = readProductsFile(path)
        self.assertEqual(len(loaded), 1)
        self.assertEqual(len(errors), 4)

    def testJsonWrappedInObject(self) -> None:
        # Verifica: json wrapped in object.
        path = self.dir / "wrapped.json"
        path.write_text(
            json.dumps({"products": [{"id": 5, "name": "Yerba", "price": 3.0, "quantity": 1}]}),
            encoding="utf-8",
        )
        loaded, errors = readProductsFile(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded, [Product(5, "Yerba", 3.0, 1)])

    def testUnsupportedExtension(self) -> None:
        # Verifica: unsupported extension.
        path = self.dir / "data.xml"
        path.write_text("<data/>", encoding="utf-8")
        with self.assertRaises(ValueError):
            readProductsFile(path)


if __name__ == "__main__":
    unittest.main()
