# Importación y exportación de productos en CSV y JSON.
#
# Lo usan `InventoryApp._importProducts` y `_exportProducts`. Todo se hace
# con la biblioteca estándar (`csv` y `json`), así no suma dependencias.

from __future__ import annotations

import csv
import json
from decimal import Decimal
from pathlib import Path
from typing import Dict, List, Tuple

from .files import atomicTextFile
from .models import Product, parseInteger, parseName, parsePrice

# Nombres aceptados para cada columna: sirve para leer archivos
# de la edición simple (itemId, itemName, ...) sin pedir conversión.
# Lo usa `_productFromMapping`.
FIELD_ALIASES: Dict[str, Tuple[str, ...]] = {
    "id": ("id", "itemid", "item_id", "product_id", "productid", "codigo", "code"),
    "name": ("name", "itemname", "item_name", "nombre", "product", "producto"),
    "price": ("price", "itemprice", "item_price", "precio"),
    "quantity": ("quantity", "itemquantity", "item_quantity", "cantidad", "stock"),
}


def readProductsFile(path: str | Path) -> Tuple[List[Product], List[str]]:
    # Elige el lector según la extensión del archivo y devuelve los productos válidos
    # junto con los errores de las filas descartadas.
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
    elif file_path.suffix.lower() == ".csv":
        _writeCsv(file_path, products)
    else:
        raise ValueError("Usá un archivo .csv o .json para exportar.")


# ----------------------------------------------------------------------
# Lectura
# ----------------------------------------------------------------------
def _readCsv(path: Path) -> Tuple[List[Product], List[str]]:
    # Lee el archivo CSV fila por fila. Registra los errores y conserva el primer
    # producto válido de cada ID.
    products: List[Product] = []
    errors: List[str] = []
    seen_ids: set[int] = set()
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file, strict=True)
        if not reader.fieldnames:
            return products, ["El archivo está vacío."]
        headers = [key.strip().lower() for key in reader.fieldnames]
        if len(headers) != len(set(headers)):
            raise ValueError("El CSV contiene encabezados repetidos.")
        for row in reader:
            line_number = reader.line_num
            if None in row:
                errors.append(f"Línea {line_number}: hay columnas de más.")
                continue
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
    # Lee una lista de productos o un objeto que la contiene en la clave products o
    # items. Informa los errores y omite los ID repetidos.
    with open(path, "r", encoding="utf-8-sig") as file:
        raw = json.load(file, parse_float=Decimal)
    if isinstance(raw, dict):
        raw = raw.get("products", raw.get("items"))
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
        # Busca el primer nombre de columna admitido que tenga un valor para el campo
        # solicitado.
        for alias in FIELD_ALIASES[field]:
            if alias in normalized and normalized[alias] not in (None, ""):
                return normalized[alias]
        return None

    try:
        product_id = parseInteger(pick("id"))
    except ValueError:
        return None, f"Línea {line_number}: ID inválido."
    try:
        name = parseName(pick("name"))
    except ValueError:
        return None, f"Línea {line_number}: nombre vacío o inválido."
    # Un campo ausente no debe reemplazar el precio o stock existente por 0.
    try:
        price = parsePrice(pick("price"))
    except ValueError:
        return None, f"Línea {line_number}: precio vacío o inválido."
    try:
        quantity = parseInteger(pick("quantity"), allow_decimal=True)
    except ValueError:
        return None, f"Línea {line_number}: cantidad vacía o inválida."

    return Product(product_id=product_id, name=name, price=price, quantity=quantity), None


# ----------------------------------------------------------------------
# Escritura
# ----------------------------------------------------------------------
def _writeCsv(path: Path, products: List[Product]) -> None:
    # Guarda el inventario en CSV y protege los nombres que una planilla de cálculo
    # podría interpretar como fórmulas.
    with atomicTextFile(path) as file:
        writer = csv.writer(file, quoting=csv.QUOTE_NONNUMERIC)
        writer.writerow(["id", "name", "price", "quantity"])
        for product in products:
            # Reducir la interpretación de nombres como fórmulas al abrir
            # el CSV en una planilla. parseName quita el tab al reimportar.
            name = product.name.strip()
            if name.startswith(tuple("=+-@＝＋－＠")):
                name = "\t" + name
            writer.writerow([product.product_id, name, product.price, product.quantity])


def _writeJson(path: Path, products: List[Product]) -> None:
    # Convierte los productos en una lista de objetos JSON y conserva las tildes y demás
    # caracteres del nombre.
    data = [
        {
            "id": product.product_id,
            "name": product.name,
            "price": product.price,
            "quantity": product.quantity,
        }
        for product in products
    ]
    with atomicTextFile(path) as file:
        json.dump(data, file, indent=2, ensure_ascii=False, allow_nan=False)
