# Importación y exportación de productos en CSV y JSON.
#
# Lo usan `InventoryApp._importProducts` y `_exportProducts`. Todo se hace
# con la biblioteca estándar (`csv` y `json`), así no suma dependencias.

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List, Tuple

from .models import Product

# Nombres aceptados para cada columna: sirve para leer archivos
# de la versión vieja (itemId, itemName, ...) sin pedir conversión.
# Lo usa `_productFromMapping`.
FIELD_ALIASES: Dict[str, Tuple[str, ...]] = {
    "id": ("id", "itemid", "item_id", "product_id", "productid", "codigo", "code"),
    "name": ("name", "itemname", "item_name", "nombre", "product", "producto"),
    "price": ("price", "itemprice", "item_price", "precio"),
    "quantity": ("quantity", "itemquantity", "item_quantity", "cantidad", "stock"),
}


def readProductsFile(path: str | Path) -> Tuple[List[Product], List[str]]:
    # Lee productos desde CSV o JSON.
    #
    # Devuelve la lista de productos válidos y los errores encontrados,
    # sin cortar la importación por una fila rota. Según la extensión
    # llama a `_readJson` o `_readCsv`.
    file_path = Path(path)
    suffix = file_path.suffix.lower()
    if suffix == ".json":
        return _readJson(file_path)
    if suffix in (".csv", ".txt"):
        return _readCsv(file_path)
    raise ValueError(f"Formato no soportado: {suffix or file_path.name}")


def writeProductsFile(path: str | Path, products: List[Product]) -> None:
    # Guarda los productos en CSV o JSON según la extensión.
    #
    # Llama a `_writeJson` o `_writeCsv`. Lo usa `InventoryApp._exportProducts`.
    file_path = Path(path)
    if file_path.suffix.lower() == ".json":
        _writeJson(file_path, products)
    else:
        _writeCsv(file_path, products)


# ----------------------------------------------------------------------
# Lectura
# ----------------------------------------------------------------------
def _readCsv(path: Path) -> Tuple[List[Product], List[str]]:
    # Lee un CSV fila por fila con `csv.DictReader`.
    #
    # Cada fila pasa por `_productFromMapping`; las inválidas se acumulan
    # en `errors` y las de ID repetido se omiten. Devuelve (productos, errores).
    products: List[Product] = []
    errors: List[str] = []
    seen_ids: set[int] = set()
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not reader.fieldnames:
            return products, ["El archivo está vacío."]
        for line_number, row in enumerate(reader, start=2):
            product, error = _productFromMapping(row, line_number)
            if error:
                errors.append(error)
                continue
            if product is None:
                continue
            if product.product_id in seen_ids:
                errors.append(f"Línea {line_number}: ID {product.product_id} repetido, se omite.")
                continue
            seen_ids.add(product.product_id)
            products.append(product)
    return products, errors


def _readJson(path: Path) -> Tuple[List[Product], List[str]]:
    # Lee un JSON con `json.load`.
    #
    # Acepta una lista de objetos o un objeto con las claves `products` o
    # `items`. Cada elemento pasa por `_productFromMapping`; los IDs
    # repetidos se omiten. Devuelve (productos, errores).
    with open(path, "r", encoding="utf-8") as file:
        raw = json.load(file)
    if isinstance(raw, dict):
        raw = raw.get("products", raw.get("items", []))
    if not isinstance(raw, list):
        raise ValueError("El JSON tiene que ser una lista de productos.")
    products: List[Product] = []
    errors: List[str] = []
    seen_ids: set[int] = set()
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            errors.append(f"Elemento {index}: no es un objeto de producto.")
            continue
        product, error = _productFromMapping(item, index)
        if error:
            errors.append(error)
            continue
        if product is None:
            continue
        if product.product_id in seen_ids:
            errors.append(f"Elemento {index}: ID {product.product_id} repetido, se omite.")
            continue
        seen_ids.add(product.product_id)
        products.append(product)
    return products, errors


def _productFromMapping(
    row: Dict[str, object], line_number: int
) -> Tuple[Product | None, str | None]:
    # Normaliza una fila con nombres de columna variables.
    #
    # Busca cada campo entre los alias de `FIELD_ALIASES`, valida los tipos
    # y devuelve `(Product, None)` o `(None, mensaje de error)`. La usan
    # `_readCsv` y `_readJson`.
    normalized = {
        str(key).strip().lower(): value for key, value in row.items() if key is not None
    }

    def pick(field: str) -> object:
        # Devuelve el primer alias presente con valor no vacío.
        for alias in FIELD_ALIASES[field]:
            if alias in normalized and normalized[alias] not in (None, ""):
                return normalized[alias]
        return None

    raw_id = pick("id")
    try:
        product_id = int(str(raw_id).strip())
    except (TypeError, ValueError):
        return None, f"Línea {line_number}: ID inválido ({raw_id!r})."
    if product_id < 0:
        return None, f"Línea {line_number}: el ID no puede ser negativo."

    name = str(pick("name") or "").strip()
    if not name:
        return None, f"Línea {line_number}: falta el nombre."

    raw_price = pick("price")
    try:
        price = float(str(raw_price).replace(",", ".")) if raw_price is not None else 0.0
    except ValueError:
        return None, f"Línea {line_number}: precio inválido ({raw_price!r})."
    if price < 0:
        return None, f"Línea {line_number}: el precio no puede ser negativo."

    raw_quantity = pick("quantity")
    try:
        quantity = int(float(str(raw_quantity))) if raw_quantity is not None else 0
    except ValueError:
        return None, f"Línea {line_number}: cantidad inválida ({raw_quantity!r})."
    if quantity < 0:
        return None, f"Línea {line_number}: la cantidad no puede ser negativa."

    return Product(product_id=product_id, name=name, price=price, quantity=quantity), None


# ----------------------------------------------------------------------
# Escritura
# ----------------------------------------------------------------------
def _writeCsv(path: Path, products: List[Product]) -> None:
    # Escribe el CSV con encabezado `id,name,price,quantity`.
    #
    # Usa `csv.writer` y lo llama `writeProductsFile`.
    with open(path, "w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "name", "price", "quantity"])
        for product in products:
            writer.writerow(
                [product.product_id, product.name, product.price, product.quantity]
            )


def _writeJson(path: Path, products: List[Product]) -> None:
    # Escribe una lista de objetos JSON legible (indentada).
    #
    # Convierte cada `Product` en un diccionario y usa `json.dump`.
    # Lo llama `writeProductsFile`.
    data = [
        {
            "id": product.product_id,
            "name": product.name,
            "price": product.price,
            "quantity": product.quantity,
        }
        for product in products
    ]
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False)
