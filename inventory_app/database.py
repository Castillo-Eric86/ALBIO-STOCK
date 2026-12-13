# Capa de datos de la aplicación (SQLite).
#
# La app mantiene una única conexión abierta mientras funciona: abrir y
# cerrar una conexión en cada operación era robusto, pero pesado para
# computadoras viejas. Con WAL y un tiempo de espera configurado, varias
# instancias de la app pueden compartir la misma base sin pisarse.
#
# Funciones importantes:
# - `defaultDatabasePath` la usa `app.py` para saber dónde vive el archivo.
# - `Database` lo usan `inventory_view.py` y `settings_view.py`.
# - `Database.createBackup` se dispara desde `app.py` (menú y salida) y
#   desde el botón "Crear respaldo ahora" de los ajustes.

from __future__ import annotations

import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

from .models import ImportResult, InventoryFilters, InventoryStats, Product

# Columnas permitidas para ordenar desde la interfaz.
# La clave es la columna que manda la vista y el valor es el SQL seguro,
# así nunca se interpola texto del usuario en el ORDER BY.
SORT_COLUMNS = {
    "id": "id",
    "name": "name COLLATE NOCASE",
    "price": "price",
    "quantity": "quantity",
    "value": "(price * quantity)",
    "status": "quantity",
}

# Tabla principal. `id` lo elige el usuario desde el formulario.
SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    price REAL NOT NULL DEFAULT 0,
    quantity INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime'))
)
"""

# Índices que aceleran el orden por nombre, los filtros de stock y el
# rango de precio cuando el inventario crece. En una PC vieja la
# diferencia se nota con miles de productos.
INDEXES = """
CREATE INDEX IF NOT EXISTS idx_products_name ON products(name COLLATE NOCASE);
CREATE INDEX IF NOT EXISTS idx_products_quantity ON products(quantity);
CREATE INDEX IF NOT EXISTS idx_products_price ON products(price);
"""


def defaultDatabasePath() -> Path:
    # Ubica el archivo de la base de datos.
    #
    # Se puede forzar otra ruta con la variable de entorno INVENTORY_DB_PATH
    # (útil para compartir la base entre máquinas o para las pruebas).
    # Si la app está empaquetada usa la carpeta del ejecutable; si no,
    # la carpeta del proyecto. La llama `app.py` al arrancar.
    env_path = os.environ.get("INVENTORY_DB_PATH")
    if env_path:
        return Path(env_path).expanduser().resolve()
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent.parent
    return base / "data.db"


class Database:
    # Acceso a la base SQLite de productos.
    # Acceso a la base de productos con una conexión reutilizada.

    def __init__(self, path: Path | str) -> None:
        # Constructor: deja la instancia lista para usarse.
        self.path = Path(path)
        self.backup_dir = self.path.parent / "backups"
        self._connection: Optional[sqlite3.Connection] = None

    # ------------------------------------------------------------------
    # Conexión y esquema
    # ------------------------------------------------------------------
    def openConnection(self) -> sqlite3.Connection:
        # Devuelve la conexión abierta, creándola la primera vez.
        #
        # Llama a `sqlite3.connect` y configura la base pensando en equipos
        # viejos: WAL para que lectura y escritura no se bloqueen, `NORMAL`
        # de sincronización (más rápido que `FULL` y seguro con WAL), caché
        # de 8 MB y tablas temporales en memoria. Si el sistema de archivos
        # de red no soporta WAL, sigue funcionando en el modo por defecto.
        if self._connection is not None:
            return self._connection
        connection = sqlite3.connect(str(self.path), timeout=10)
        connection.row_factory = sqlite3.Row
        try:
            connection.execute("PRAGMA busy_timeout = 10000")
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA synchronous = NORMAL")
            connection.execute("PRAGMA temp_store = MEMORY")
            connection.execute("PRAGMA cache_size = -8000")
            connection.execute("PRAGMA foreign_keys = ON")
        except sqlite3.DatabaseError:
            # Algunos sistemas de archivos de red no soportan WAL.
            pass
        self._connection = connection
        return connection

    def closeConnection(self) -> None:
        # Cierra la conexión compartida.
        #
        # La llama `InventoryApp.onClose` cuando el usuario sale, así
        # SQLite termina de escribir el WAL antes de apagar.
        if self._connection is not None:
            try:
                self._connection.close()
            except sqlite3.Error:
                pass
            self._connection = None

    def initializeDatabase(self) -> None:
        # Crea la tabla y los índices, y migra la base vieja si existe.
        #
        # Llama a `openConnection` y a `_migrateLegacyTable`. Es lo primero
        # que ejecuta `app.py` antes de mostrar la ventana.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = self.openConnection()
        connection.execute(SCHEMA)
        connection.executescript(INDEXES)
        self._migrateLegacyTable(connection)
        connection.commit()

    def _migrateLegacyTable(self, connection: sqlite3.Connection) -> None:
        # Pasa los datos de la versión vieja a la tabla nueva sin perder nada.
        #
        # La tabla original `inventory` se conserva renombrada como respaldo
        # (`inventory_legacy_backup`). Si ya existe un respaldo anterior, le
        # agrega la fecha para no pisarlo. Sólo migra filas con ID válido y
        # conserva la primera aparición de cada ID repetido.
        legacy = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'inventory'"
        ).fetchone()
        if legacy is None:
            return
        backup_name = "inventory_legacy_backup"
        exists = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
            (backup_name,),
        ).fetchone()
        if exists is not None:
            backup_name = f"inventory_legacy_backup_{datetime.now():%Y%m%d_%H%M%S}"
        connection.execute(f'ALTER TABLE "inventory" RENAME TO "{backup_name}"')
        connection.execute(
            f"""
            INSERT OR IGNORE INTO products (id, name, price, quantity)
            SELECT itemId,
                   COALESCE(itemName, ''),
                   COALESCE(itemPrice, 0),
                   COALESCE(itemQuantity, 0)
            FROM "{backup_name}"
            WHERE itemId IS NOT NULL
            """
        )

    # ------------------------------------------------------------------
    # CRUD
    # ------------------------------------------------------------------
    def addProduct(self, product: Product) -> None:
        # Inserta un producto nuevo.
        #
        # Lo llama `InventoryView.openProductDialog` después de validar el
        # formulario. Si el ID ya existe, SQLite lanza `IntegrityError` y la
        # vista muestra el error.
        connection = self.openConnection()
        connection.execute(
            "INSERT INTO products (id, name, price, quantity) VALUES (?, ?, ?, ?)",
            (product.product_id, product.name, product.price, product.quantity),
        )
        connection.commit()

    def updateProduct(self, original_id: int, product: Product) -> None:
        # Actualiza un producto, permitiendo incluso cambiar su ID.
        #
        # `original_id` es el ID que tenía antes de editar; el resto de los
        # valores viene del diálogo. Lo llama `InventoryView.openProductDialog`.
        connection = self.openConnection()
        connection.execute(
            """
            UPDATE products
            SET id = ?, name = ?, price = ?, quantity = ?,
                updated_at = datetime('now', 'localtime')
            WHERE id = ?
            """,
            (
                product.product_id,
                product.name,
                product.price,
                product.quantity,
                original_id,
            ),
        )
        connection.commit()

    def deleteProduct(self, product_id: int) -> None:
        # Elimina un producto por ID.
        #
        # Lo llama `InventoryView.deleteSelected` después de confirmar.
        connection = self.openConnection()
        connection.execute("DELETE FROM products WHERE id = ?", (product_id,))
        connection.commit()

    def getProduct(self, product_id: int) -> Optional[Product]:
        # Busca un producto puntual y lo devuelve como `Product`.
        #
        # Lo usan `InventoryView._selectedProduct` y las pruebas.
        row = self.openConnection().execute(
            "SELECT id, name, price, quantity FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
        return _rowToProduct(row) if row else None

    def productExists(self, product_id: int, exclude_id: Optional[int] = None) -> bool:
        # Indica si el ID ya está en uso.
        #
        # Con `exclude_id` ignora ese producto, así al editarlo no choca
        # consigo mismo. Lo llama `ProductDialog._saveProduct`.
        connection = self.openConnection()
        if exclude_id is None:
            row = connection.execute(
                "SELECT 1 FROM products WHERE id = ?", (product_id,)
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT 1 FROM products WHERE id = ? AND id <> ?",
                (product_id, exclude_id),
            ).fetchone()
        return row is not None

    def nextAvailableId(self) -> int:
        # Devuelve el próximo ID libre (el mayor + 1).
        #
        # Lo usa `ProductDialog` para sugerir el ID al crear un producto.
        row = self.openConnection().execute(
            "SELECT COALESCE(MAX(id), 0) + 1 FROM products"
        ).fetchone()
        return int(row[0])

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def listProducts(
        self,
        filters: InventoryFilters,
        limit: int = 25,
        offset: int = 0,
        low_stock_threshold: int = 5,
    ) -> Tuple[List[Product], int]:
        # Devuelve una página de productos y el total que coincide.
        #
        # Llama a `_buildFilters` para armar el WHERE, cuenta las filas
        # coincidentes y trae sólo las de la página pedida (con LIMIT/OFFSET).
        # Así la tabla no carga miles de filas en memoria. Lo usa
        # `InventoryView.reloadInventory`.
        where, params = self._buildFilters(filters, low_stock_threshold)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        order_column = SORT_COLUMNS.get(filters.sort_key, "id")
        direction = "DESC" if filters.sort_reverse else "ASC"
        connection = self.openConnection()

        total = connection.execute(
            f"SELECT COUNT(*) FROM products {where_sql}", params
        ).fetchone()[0]
        rows = connection.execute(
            f"""
            SELECT id, name, price, quantity
            FROM products {where_sql}
            ORDER BY {order_column} {direction}, id ASC
            LIMIT ? OFFSET ?
            """,
            (*params, limit, offset),
        ).fetchall()
        return [_rowToProduct(row) for row in rows], int(total)

    def _buildFilters(
        self, filters: InventoryFilters, low_stock_threshold: int
    ) -> Tuple[List[str], List[object]]:
        # Arma las condiciones SQL de búsqueda, stock y rango de precio.
        #
        # Devuelve dos listas: los fragmentos del WHERE y sus parámetros.
        # Todo valor del usuario viaja como parámetro `?`, nunca concatenado.
        # Lo llama `listProducts`.
        where: List[str] = []
        params: List[object] = []
        search = filters.search.strip()
        if search:
            where.append("(CAST(id AS TEXT) LIKE ? OR name LIKE ? COLLATE NOCASE)")
            params.extend([f"%{search}%", f"%{search}%"])
        if filters.stock_status == "low":
            where.append("quantity > 0 AND quantity <= ?")
            params.append(low_stock_threshold)
        elif filters.stock_status == "out":
            where.append("quantity <= 0")
        elif filters.stock_status == "ok":
            where.append("quantity > ?")
            params.append(low_stock_threshold)
        if filters.price_min is not None:
            where.append("price >= ?")
            params.append(filters.price_min)
        if filters.price_max is not None:
            where.append("price <= ?")
            params.append(filters.price_max)
        return where, params

    def getStats(self, low_stock_threshold: int) -> InventoryStats:
        # Calcula los totales que se ven arriba de la tabla.
        #
        # Es una sola consulta agregada: cantidad de productos, unidades,
        # valor total y cuántos están con stock bajo o agotados. Lo llama
        # `InventoryView._updateStats`.
        connection = self.openConnection()
        row = connection.execute(
            """
            SELECT COUNT(*) AS product_count,
                   COALESCE(SUM(quantity), 0) AS unit_count,
                   COALESCE(SUM(price * quantity), 0) AS total_value,
                   COALESCE(SUM(CASE WHEN quantity > 0 AND quantity <= ? THEN 1 ELSE 0 END), 0) AS low_count,
                   COALESCE(SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END), 0) AS out_count
            FROM products
            """,
            (low_stock_threshold,),
        ).fetchone()
        return InventoryStats(
            product_count=int(row["product_count"]),
            unit_count=int(row["unit_count"]),
            total_value=float(row["total_value"]),
            low_stock_count=int(row["low_count"]),
            out_of_stock_count=int(row["out_count"]),
        )

    def allProducts(self) -> List[Product]:
        # Devuelve todos los productos ordenados por ID.
        #
        # Lo usa `InventoryApp._exportProducts` antes de escribir el CSV/JSON.
        rows = self.openConnection().execute(
            "SELECT id, name, price, quantity FROM products ORDER BY id"
        ).fetchall()
        return [_rowToProduct(row) for row in rows]

    # ------------------------------------------------------------------
    # Importación y respaldos
    # ------------------------------------------------------------------
    def importProducts(self, products: List[Product]) -> ImportResult:
        # Inserta o actualiza productos en una sola transacción.
        #
        # Recorre la lista, consulta si el ID existe y hace INSERT o UPDATE.
        # Devuelve un `ImportResult` con los conteos. Lo llama
        # `InventoryApp._importProducts`.
        result = ImportResult()
        connection = self.openConnection()
        for product in products:
            exists = connection.execute(
                "SELECT 1 FROM products WHERE id = ?", (product.product_id,)
            ).fetchone()
            if exists:
                connection.execute(
                    """
                    UPDATE products
                    SET name = ?, price = ?, quantity = ?,
                        updated_at = datetime('now', 'localtime')
                    WHERE id = ?
                    """,
                    (
                        product.name,
                        product.price,
                        product.quantity,
                        product.product_id,
                    ),
                )
                result.updated += 1
            else:
                connection.execute(
                    "INSERT INTO products (id, name, price, quantity) VALUES (?, ?, ?, ?)",
                    (
                        product.product_id,
                        product.name,
                        product.price,
                        product.quantity,
                    ),
                )
                result.inserted += 1
        connection.commit()
        return result

    def createBackup(self) -> Path:
        # Copia la base a `backups/` y conserva los últimos 10 respaldos.
        #
        # Usa la API de respaldo de SQLite, que copia una base consistente
        # aunque haya escrituras pendientes en el WAL. La llaman
        # `InventoryApp.createBackup` y `InventoryApp.onClose`.
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        target = self.backup_dir / f"{self.path.stem}-{stamp}.db"
        destination = sqlite3.connect(target)
        try:
            self.openConnection().backup(destination)
        finally:
            destination.close()
        backups = sorted(self.backup_dir.glob(f"{self.path.stem}-*.db"))
        for old in backups[:-10]:
            try:
                old.unlink()
            except OSError:
                pass
        return target


def _rowToProduct(row: sqlite3.Row) -> Product:
    # Convierte una fila de SQLite en un `Product`.
    #
    # La usan todas las consultas de lectura de la clase `Database`.
    return Product(
        product_id=int(row["id"]),
        name=str(row["name"]),
        price=float(row["price"]),
        quantity=int(row["quantity"]),
    )
