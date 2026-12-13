# Modelos de datos de la aplicación.
#
# Acá viven las estructuras simples que comparten la base de datos, las
# vistas y los diálogos. Nada de Tkinter en este módulo: son objetos puros,
# livianos para equipos viejos y fáciles de probar.
#
# Lo usan `database.py`, `inventory_view.py`, `dialogs.py` y `transfer.py`.

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

# Estados posibles de stock de un producto.
# Los usa `Product.stockStatus` y los traduce `InventoryView._statusText`.
STOCK_OK = "ok"
STOCK_LOW = "low"
STOCK_OUT = "out"


@dataclass
class Product:
    # Producto del inventario.
    # Un producto del inventario.
    #
    # Es la estructura que viaja entre la base, la tabla y el formulario.

    product_id: int
    name: str
    price: float
    quantity: int

    @property
    def totalValue(self) -> float:
        # Valor total en existencia (precio por cantidad).
        #
        # No llama a otras funciones. Lo usa `InventoryView._fillTable`
        # para mostrar la columna Valor.
        return self.price * self.quantity

    def stockStatus(self, lowStockThreshold: int) -> str:
        # Devuelve el estado de stock según el umbral configurado.
        #
        # Compara la cantidad con `lowStockThreshold` (que viene de los
        # ajustes) y devuelve `STOCK_OUT`, `STOCK_LOW` o `STOCK_OK`.
        # Lo llaman `InventoryView._fillTable` y las pruebas.
        if self.quantity <= 0:
            return STOCK_OUT
        if self.quantity <= lowStockThreshold:
            return STOCK_LOW
        return STOCK_OK


@dataclass
class InventoryFilters:
    # Filtros y orden para la consulta de la tabla.
    # Filtros y orden aplicados a la tabla de inventario.
    #
    # Lo arma `InventoryView.reloadInventory` y lo consume
    # `Database.listProducts` (que a su vez usa `_buildFilters`).

    search: str = ""
    stock_status: str = "all"  # all | low | out | ok
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    sort_key: str = "id"
    sort_reverse: bool = False


@dataclass
class InventoryState:
    # Estado que se conserva al cambiar de tema o idioma.
    # Estado que sobrevive a un cambio de tema o idioma.
    #
    # La vista de inventario se vuelve a crear cuando se cambia de tema o
    # de idioma; este objeto conserva la búsqueda, la página y el orden.
    # Lo guarda `InventoryApp` y lo usa `InventoryView`.

    search: str = ""
    stock_status: str = "all"
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    sort_key: str = "id"
    sort_reverse: bool = False
    page: int = 1


@dataclass
class InventoryStats:
    # Totales que se muestran arriba de la tabla.
    # Totales rápidos que se muestran arriba de la tabla.
    #
    # Los llena `Database.getStats` y los pinta `InventoryView._updateStats`.

    product_count: int = 0
    unit_count: int = 0
    total_value: float = 0.0
    low_stock_count: int = 0
    out_of_stock_count: int = 0


@dataclass
class ImportResult:
    # Resultado de una importación.
    # Resumen de una importación de productos.
    #
    # Lo devuelve `Database.importProducts` y lo muestra
    # `InventoryApp._importProducts` en el mensaje final.

    inserted: int = 0
    updated: int = 0
    skipped: int = 0
    errors: List[str] = field(default_factory=list)
