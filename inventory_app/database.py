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
import re
import sqlite3
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import List, Optional, Tuple

from .models import SQLITE_MAX_INT, ImportResult, InventoryFilters, InventoryStats, Product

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
    # Busca la ruta definida en INVENTORY_DB_PATH. Si falta, usa data.db junto al
    # ejecutable o en la carpeta principal del proyecto.
    env_path = os.environ.get("INVENTORY_DB_PATH")
    if env_path:
        return Path(env_path).expanduser().resolve()
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent.parent
    return base / "data.db"


class ProductChangedError(Exception):
    # Permite avisar al usuario que debe revisar la lista antes de volver a intentar el
    # cambio.
    """El producto cambió en otra ventana mientras se editaba o borraba."""


class Database:
    # Administra los productos y los respaldos del inventario con una conexión
    # compartida a SQLite.

    def __init__(self, path: Path | str) -> None:
        # Define las rutas de la base y de sus respaldos. La conexión se abre al usarla
        # por primera vez.
        self.path = Path(path)
        self.backup_dir = self.path.parent / "backups"
        self._connection: Optional[sqlite3.Connection] = None

    # ------------------------------------------------------------------
    # Conexión y esquema
    # ------------------------------------------------------------------
    def openConnection(self) -> sqlite3.Connection:
        # Reutiliza la conexión abierta o crea una nueva. Configura el tiempo de espera
        # y el modo WAL para permitir consultas mientras se guardan cambios.
        if self._connection is not None:
            return self._connection
        # Una base nueva es privada en sistemas POSIX. Respetar los permisos
        # y la fecha de modificación de cualquier archivo que ya exista.
        if os.name == "posix" and str(self.path) != ":memory:":
            try:
                self.path.touch(mode=0o600, exist_ok=False)
            except FileExistsError:
                pass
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
        # Crea la tabla y los índices, y importa la tabla de la edición simple si existe.
        #
        # Llama a `openConnection` y a `_migrateInventoryTable`. Es lo primero
        # que ejecuta `app.py` antes de mostrar la ventana.
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = self.openConnection()
        # Incluir el cambio de nombre de la tabla en la misma transacción
        # que la copia. Si falla, el próximo inicio podrá volver a intentarlo.
        with connection:
            connection.executescript("BEGIN IMMEDIATE;\n" + SCHEMA + ";\n" + INDEXES)
            self._migrateInventoryTable(connection)

    def _migrateInventoryTable(self, connection: sqlite3.Connection) -> None:
        # Copia los productos válidos de la edición simple y conserva la tabla original
        # con otro nombre. Si se repite un ID, mantiene la primera fila válida sin
        # reemplazar productos existentes.
        inventory_table = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'inventory'"
        ).fetchone()
        if inventory_table is None:
            return
        backup_name = "inventory_source_backup"
        exists = connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name = ?",
            (backup_name,),
        ).fetchone()
        if exists is not None:
            backup_name = f"inventory_source_backup_{datetime.now():%Y%m%d_%H%M%S}"
        connection.execute(f'ALTER TABLE "inventory" RENAME TO "{backup_name}"')
        connection.execute(
            f"""
            INSERT OR IGNORE INTO products (id, name, price, quantity)
            SELECT itemId,
                   COALESCE(itemName, ''),
                   COALESCE(itemPrice, 0),
                   COALESCE(itemQuantity, 0)
            FROM "{backup_name}"
            WHERE typeof(itemId) = 'integer' AND itemId >= 0
              AND typeof(COALESCE(itemQuantity, 0)) = 'integer'
              AND COALESCE(itemQuantity, 0) >= 0
              AND typeof(COALESCE(itemPrice, 0)) IN ('real', 'integer')
              AND COALESCE(itemPrice, 0) BETWEEN 0 AND {SQLITE_MAX_INT}
            ORDER BY rowid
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
        with self.openConnection() as connection:
            connection.execute(
                "INSERT INTO products (id, name, price, quantity) VALUES (?, ?, ?, ?)",
                (product.product_id, product.name, product.price, product.quantity),
            )

    def updateProduct(
        self, original_id: int, product: Product, *, expected: Product | None = None
    ) -> None:
        # Actualiza los datos del producto y permite cambiar su ID. Si se recibe la
        # versión original, comprueba que siga vigente en la misma operación.
        where, params = self._productCondition(original_id, expected)
        with self.openConnection() as connection:
            cursor = connection.execute(
                f"""
                UPDATE products
                SET id = ?, name = ?, price = ?, quantity = ?,
                    updated_at = datetime('now', 'localtime')
                WHERE {where}
                """,
                (product.product_id, product.name, product.price, product.quantity, *params),
            )
            if cursor.rowcount == 0:
                raise ProductChangedError

    def deleteProduct(self, product_id: int, *, expected: Product | None = None) -> None:
        # Elimina el producto por ID. Si se indicó una versión esperada y la fila cambió
        # o ya no existe, informa el conflicto.
        where, params = self._productCondition(product_id, expected)
        with self.openConnection() as connection:
            cursor = connection.execute(f"DELETE FROM products WHERE {where}", params)
            if cursor.rowcount == 0:
                raise ProductChangedError

    @staticmethod
    def _productCondition(product_id: int, expected: Product | None) -> Tuple[str, tuple]:
        # Arma la condición de búsqueda y sus parámetros. Si se recibió el producto
        # original, compara también el nombre, el precio y la cantidad.
        if expected is None:
            return "id = ?", (product_id,)
        return (
            "id = ? AND name = ? AND price = ? AND quantity = ?",
            (product_id, expected.name, expected.price, expected.quantity),
        )

    def getProduct(self, product_id: int) -> Optional[Product]:
        # Busca un producto por ID y devuelve None si no existe.
        row = self.openConnection().execute(
            "SELECT id, name, price, quantity FROM products WHERE id = ?",
            (product_id,),
        ).fetchone()
        return _rowToProduct(row) if row else None

    def productExists(self, product_id: int, exclude_id: Optional[int] = None) -> bool:
        # Comprueba si el ID está ocupado. Al editar, puede excluir el producto actual
        # para permitir que conserve su ID.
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
        # Sugiere el número siguiente al mayor ID registrado. Si se alcanzó el límite de
        # SQLite, busca el primer ID positivo disponible.
        connection = self.openConnection()
        largest = connection.execute("SELECT COALESCE(MAX(id), 0) FROM products").fetchone()[0]
        if largest < SQLITE_MAX_INT:
            return largest + 1
        # Si ya se usó el entero máximo, buscar el primer hueco positivo.
        return connection.execute(
            """
            SELECT MIN(id + 1) FROM (SELECT 0 AS id UNION ALL SELECT id FROM products)
            WHERE id < ? AND id + 1 NOT IN (SELECT id FROM products)
            """,
            (SQLITE_MAX_INT,),
        ).fetchone()[0]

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
            # La búsqueda es literal, incluso en nombres como "Leche 3%".
            escaped = search.replace("!", "!!").replace("%", "!%").replace("_", "!_")
            where.append("(CAST(id AS TEXT) LIKE ? ESCAPE '!' OR name LIKE ? ESCAPE '!')")
            params.extend([f"%{escaped}%", f"%{escaped}%"])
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
        # Calcula los totales y los niveles de stock del inventario completo, aunque
        # haya filtros activos en la tabla.
        connection = self.openConnection()
        sql = """
            SELECT COUNT(*) AS product_count,
                   COALESCE(SUM(quantity), 0) AS unit_count,
                   COALESCE(SUM(price * quantity), 0) AS total_value,
                   COALESCE(SUM(CASE WHEN quantity > 0 AND quantity <= ? THEN 1 ELSE 0 END), 0) AS low_count,
                   COALESCE(SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END), 0) AS out_count
            FROM products
        """
        try:
            row = connection.execute(sql, (low_stock_threshold,)).fetchone()
            unit_count = row["unit_count"]
        except sqlite3.OperationalError as error:
            if "integer overflow" not in str(error):
                raise
            # SQLite no puede sumar más de 2**63-1 unidades. Python sí.
            unit_count = sum(r[0] for r in connection.execute("SELECT quantity FROM products"))
            row = connection.execute(
                sql.replace("SUM(quantity)", "0"), (low_stock_threshold,)
            ).fetchone()
        return InventoryStats(
            product_count=int(row["product_count"]),
            unit_count=int(unit_count),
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
        # Actualiza por ID e inserta si no hubo coincidencias.
        # Devuelve un `ImportResult` con los conteos. Lo llama
        # `InventoryApp._importProducts`.
        result = ImportResult()
        connection = self.openConnection()
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            for product in products:
                params = (product.name, product.price, product.quantity, product.product_id)
                cursor = connection.execute(
                    """
                    UPDATE products
                    SET name = ?, price = ?, quantity = ?,
                        updated_at = datetime('now', 'localtime')
                    WHERE id = ?
                    """,
                    params,
                )
                if cursor.rowcount:
                    result.updated += 1
                else:
                    connection.execute(
                        "INSERT INTO products (name, price, quantity, id) VALUES (?, ?, ?, ?)",
                        params,
                    )
                    result.inserted += 1
        return result

    def createBackup(self) -> Path:
        # Copia la base a `backups/` y conserva los últimos 10 respaldos.
        #
        # Usa la API de respaldo de SQLite, que copia una base consistente
        # aunque haya escrituras pendientes en el WAL. La llaman
        # `InventoryApp.createBackup` y `InventoryApp.onClose`.
        source = self.openConnection()
        if source.in_transaction:
            raise sqlite3.OperationalError("Hay cambios pendientes en la base.")
        self.backup_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        with NamedTemporaryFile(
            prefix=f"{self.path.stem}-{stamp}-", suffix=".db", dir=self.backup_dir, delete=False
        ) as file:
            target = Path(file.name)
        try:
            with closing(sqlite3.connect(target)) as destination:
                source.backup(destination)
        except Exception:
            target.unlink(missing_ok=True)
            raise

        # Reconocer los dos formatos de fecha de los respaldos sin borrar
        # copias manuales ni interpretar caracteres de la ruta como comodines.
        pattern = re.compile(
            re.escape(self.path.stem) + r"-[0-9]{8}-[0-9]{6}(?:-[0-9]{6}-[a-z0-9_]+)?\.db"
        )
        backups = sorted(
            path for path in self.backup_dir.iterdir()
            if path.name != target.name and pattern.fullmatch(path.name)
            and path.is_file() and not path.is_symlink()
        )
        for old in backups[:-9]:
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
