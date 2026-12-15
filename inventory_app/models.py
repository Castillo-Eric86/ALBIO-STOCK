# Modelos de datos de la aplicación.
#
# Acá viven las estructuras simples que comparten la base de datos, las
# vistas y los diálogos. Nada de Tkinter en este módulo: son objetos puros,
# livianos para equipos viejos y fáciles de probar.
#
# Lo usan `database.py`, `inventory_view.py`, `dialogs.py` y `transfer.py`.

from __future__ import annotations

import math
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import List, Optional

# Estados posibles de stock de un producto.
# Los usa `Product.stockStatus` y los traduce `InventoryView._statusText`.
STOCK_OK = "ok"
STOCK_LOW = "low"
STOCK_OUT = "out"
SQLITE_MAX_INT = 2**63 - 1


def parseInteger(value: object, *, allow_decimal: bool = False) -> int:
    # Valida que el número sea un entero no negativo dentro del rango de SQLite. Al
    # importar, puede aceptar cantidades como 3.0 y rechaza las que tienen una parte
    # fraccionaria.
    text = str(value).strip()
    if allow_decimal:
        try:
            number = Decimal(text)
        except InvalidOperation as error:
            raise ValueError from error
        if (
            not number.is_finite()
            or not 0 <= number <= SQLITE_MAX_INT
            or number != number.to_integral_value()
        ):
            raise ValueError
        return int(number)
    if not text.isdecimal():
        raise ValueError
    result = int(text)
    if result > SQLITE_MAX_INT:
        raise ValueError
    return result


def parsePrice(value: object) -> float:
    # Acepta coma o punto como separador decimal y comprueba que el precio sea finito,
    # no negativo y esté dentro del rango permitido.
    price = float(str(value).strip().replace(",", "."))
    if not math.isfinite(price) or not 0 <= price <= SQLITE_MAX_INT:
        raise ValueError
    return price


def parseName(value: object) -> str:
    # Quita los espacios de los extremos y verifica que el nombre tenga contenido y se
    # pueda guardar como texto en SQLite.
    if not isinstance(value, str) or not value.strip() or "\x00" in value:
        raise ValueError
    # SQLite usa UTF-8. Un JSON puede contener sustitutos Unicode aislados.
    value.encode("utf-8")
    return value.strip()


@dataclass
class Product:
    # Reúne el ID, el nombre, el precio unitario y la cantidad de un producto.

    product_id: int
    name: str
    price: float
    quantity: int

    @property
    def totalValue(self) -> float:
        # Multiplica el precio unitario por la cantidad disponible para calcular el
        # valor de las existencias.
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
    # Agrupa los criterios de búsqueda, los filtros y el orden que se aplican al
    # consultar los productos.

    search: str = ""
    stock_status: str = "all"  # all | low | out | ok
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    sort_key: str = "id"
    sort_reverse: bool = False


@dataclass
class InventoryState:
    # Conserva los filtros, el orden y la página actual cuando se vuelve a crear la
    # vista del inventario.

    search: str = ""
    stock_status: str = "all"
    price_min: Optional[float] = None
    price_max: Optional[float] = None
    sort_key: str = "id"
    sort_reverse: bool = False
    page: int = 1


@dataclass
class InventoryStats:
    # Reúne los totales del inventario y la cantidad de productos con stock bajo o
    # agotado.

    product_count: int = 0
    unit_count: int = 0
    total_value: float = 0.0
    low_stock_count: int = 0
    out_of_stock_count: int = 0


@dataclass
class ImportResult:
    # Agrupa los resultados de la importación para mostrar un resumen al usuario.

    inserted: int = 0
    updated: int = 0
    skipped: int = 0
    errors: List[str] = field(default_factory=list)
