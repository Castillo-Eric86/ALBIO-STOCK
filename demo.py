"""Abrí ALBIOSTOCK con los productos de las capturas en una carpeta temporal."""

from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterator

from inventory_app.app import InventoryApp
from inventory_app.transfer import readProductsFile


@contextmanager
def demoApp() -> Iterator[InventoryApp]:
    # Carga los productos de ejemplo en una carpeta temporal. Al salir, cierra la base y
    # elimina los datos y los ajustes de la demo.
    sample = Path(__file__).resolve().parent / "docs" / "inventario-ejemplo.csv"
    products, errors = readProductsFile(sample)
    if errors:
        raise ValueError("\n".join(errors))
    with TemporaryDirectory(prefix="albiostock-demo-") as folder:
        app = InventoryApp(demo_dir=Path(folder))
        try:
            app.database.importProducts(products)
            app.inventory_view.reloadInventory()
            yield app
        finally:
            app.database.closeConnection()


if __name__ == "__main__":
    with demoApp() as demo:
        demo.root.mainloop()
