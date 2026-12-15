# Pruebas de importación y exportación de archivos.

from __future__ import annotations

import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from inventory_app.models import Product
from inventory_app.transfer import readProductsFile, writeProductsFile


class TransferTests(unittest.TestCase):
    # Pruebas de importación y exportación.
    def setUp(self) -> None:
        # Prepara una carpeta temporal y dos productos de ejemplo para probar el
        # intercambio de archivos.
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.products = [
            Product(1, "Arroz", 2.5, 10),
            Product(2, "Fideos", 1.0, 2),
        ]

    def tearDown(self) -> None:
        # Elimina los archivos temporales creados durante la prueba.
        self.tmp.cleanup()

    def testCsvRoundtrip(self) -> None:
        # Comprueba que los datos se conserven al exportar a CSV y volver a importar el
        # archivo.
        path = self.dir / "products.csv"
        writeProductsFile(path, self.products)
        loaded, errors = readProductsFile(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded, self.products)

    def testJsonRoundtrip(self) -> None:
        # Comprueba que los datos se conserven al exportar a JSON y volver a importar el
        # archivo.
        path = self.dir / "products.json"
        writeProductsFile(path, self.products)
        loaded, errors = readProductsFile(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded, self.products)

    def testLegacyCsvHeaders(self) -> None:
        # Verifica que se reconozcan los nombres de columna de la edición clásica.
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
        # Comprueba que se informen los errores y los ID repetidos sin descartar las
        # filas válidas.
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
        # Verifica que se pueda leer una lista de productos dentro de un objeto JSON.
        path = self.dir / "wrapped.json"
        path.write_text(
            json.dumps({"products": [{"id": 5, "name": "Yerba", "price": 3.0, "quantity": 1}]}),
            encoding="utf-8",
        )
        loaded, errors = readProductsFile(path)
        self.assertEqual(errors, [])
        self.assertEqual(loaded, [Product(5, "Yerba", 3.0, 1)])

    def testInvalidNumbersAndIncompleteRowsAreSkipped(self) -> None:
        # Prueba el rechazo de filas incompletas o con números inválidos y la lectura
        # exacta de cantidades grandes.
        path = self.dir / "numeros.csv"
        path.write_text(
            "id,name,price,quantity\n"
            "1,Arroz,NaN,3\n"
            "2,Sal,Infinity,2\n"
            "3,Azúcar,1,1.5\n"
            "4,Sal,1,inf\n"
            "5,Leche,,1\n"
            "6,Café,2,\n"
            "9223372036854775808,Arroz,1,1\n"
            "7,Aceite,1,9223372036854775808\n"
            "8,Fideos,2,50,7\n"
            '9,Agua,"2,50",7.0\n'
            "10,Té,5,9007199254740993\n",
            encoding="utf-8",
        )
        loaded, errors = readProductsFile(path)
        self.assertEqual(len(errors), 9)
        self.assertEqual(loaded, [
            Product(9, "Agua", 2.5, 7),
            Product(10, "Té", 5, 9007199254740993),
        ])

    def testInvalidJsonNamesAndQuantities(self) -> None:
        # Comprueba que se omitan los nombres inválidos, las cantidades fraccionarias y
        # los productos sin precio.
        path = self.dir / "invalid.json"
        path.write_text(
            r'[{"id":1,"name":"\ud800","price":1,"quantity":2},'
            r'{"id":2,"name":"A\u0000B","price":1,"quantity":2},'
            r'{"id":3,"name":"Café","price":1,"quantity":1.000000000000000001},'
            r'{"id":4,"name":"Café","quantity":4}]',
            encoding="utf-8",
        )
        loaded, errors = readProductsFile(path)
        self.assertEqual(loaded, [])
        self.assertEqual(len(errors), 4)

    def testCsvFormulaPrefixesAreEscapedAndReversible(self) -> None:
        # Verifica la protección de nombres que parecen fórmulas en CSV y la
        # recuperación del texto original al importar.
        path = self.dir / "products.csv"
        products = [
            Product(index, prefix + 'Producto, "especial"', 2.5, 1)
            for index, prefix in enumerate("=+-@＝＋－＠")
        ]
        writeProductsFile(path, products)
        with path.open(encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))
        self.assertTrue(all(row["name"].startswith("\t") for row in rows))
        self.assertEqual(readProductsFile(path), (products, []))
        json_path = self.dir / "products.json"
        writeProductsFile(json_path, products)
        self.assertEqual(readProductsFile(json_path), (products, []))

    def testExportCannotTruncateDatabase(self) -> None:
        # Comprueba que una exportación a un archivo de base de datos se rechace sin
        # alterar su contenido.
        path = self.dir / "data.db"
        path.write_bytes(b"original")
        with self.assertRaises(ValueError):
            writeProductsFile(path, self.products)
        self.assertEqual(path.read_bytes(), b"original")

    def testFailedExportPreservesPreviousFile(self) -> None:
        # Simula un error de escritura y verifica que se conserve el archivo anterior y
        # se elimine el temporal.
        path = self.dir / "data.csv"
        path.write_bytes(b"original")
        with patch("inventory_app.files.os.replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                writeProductsFile(path, self.products)
        self.assertEqual(path.read_bytes(), b"original")
        self.assertEqual(list(self.dir.iterdir()), [path])

    def testUnsupportedExtension(self) -> None:
        # Comprueba que se rechacen los archivos con extensiones no admitidas.
        path = self.dir / "data.xml"
        path.write_text("<data/>", encoding="utf-8")
        with self.assertRaises(ValueError):
            readProductsFile(path)


if __name__ == "__main__":
    unittest.main()
