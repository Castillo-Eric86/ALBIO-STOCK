# ALBIOSTOCK Legacy - inventario simple para PCs y sistemas viejos.
#
# Compatible con Python 3.4 o superior (la última versión que corre en
# Windows XP; también anda en Windows 7/8/10, Linux viejos y macOS).
# No usa f-strings, type hints, dataclasses ni dependencias externas.
#
# Se ejecuta con:
#     python Inventory-Tkinter.py
#
# La base data.db se crea al lado de este archivo, así se puede llevar
# en un pendrive o copiar toda la carpeta a otra PC.

import math
import os
import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data.db")

# Paleta pensada para pantallas viejas: fondo cálido, tarjetas blancas,
# encabezado oscuro y colores de alerta suaves pero legibles.
COLOR_BACKGROUND = "#F2EFE8"
COLOR_CARD = "#FFFFFF"
COLOR_HEADER = "#2E3236"
COLOR_HEADER_TEXT = "#FFFFFF"
COLOR_HEADER_MUTED = "#CFCFCF"
COLOR_TEXT = "#2B2B2B"
COLOR_MUTED = "#6B6B6B"
COLOR_BORDER = "#D8D2C4"
COLOR_ACCENT = "#2E6F95"
COLOR_ACCENT_ACTIVE = "#245A79"
COLOR_DANGER = "#B23A48"
COLOR_DANGER_ACTIVE = "#8E2C38"
COLOR_NEUTRAL = "#E6E0D3"
COLOR_NEUTRAL_ACTIVE = "#D6CEBD"
COLOR_TOTAL = "#6B5B95"
COLOR_TOTAL_ACTIVE = "#55477A"
COLOR_ROW_ALT = "#F7F9FB"
COLOR_LOW = "#FFF1D6"
COLOR_OUT = "#FBE0E0"
COLOR_STATUS = "#E9E4D8"

FONT_TITLE = ("Arial", 20, "bold")
FONT_SUBTITLE = ("Arial", 10)
FONT_LABEL = ("Arial", 10, "bold")
FONT_ENTRY = ("Arial", 11)
FONT_BUTTON = ("Arial", 10, "bold")
FONT_TABLE = ("Arial", 10)
FONT_SECTION = ("Arial", 10, "bold")

# A partir de esta cantidad se pinta la fila como stock bajo.
LOW_STOCK_LIMIT = 5


def maximizeWindow(window):
    # Intenta maximizar en Windows, Linux y macOS. Si el sistema no lo
    # soporta, deja un tamaño razonable para pantallas viejas.
    try:
        if os.name == "nt":
            window.state("zoomed")
        else:
            window.attributes("-zoomed", True)
    except tk.TclError:
        window.geometry("1024x600")


def configureStyles():
    # Prepara los colores y las fuentes de la edición clásica. Si el tema seleccionado
    # no está disponible, conserva el que ofrece el sistema.
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    try:
        style.configure(
            ".",
            background=COLOR_BACKGROUND,
            foreground=COLOR_TEXT,
            font=FONT_ENTRY,
        )
        style.configure(
            "Card.TLabelframe",
            background=COLOR_CARD,
            bordercolor=COLOR_BORDER,
            relief="solid",
        )
        style.configure(
            "Card.TLabelframe.Label",
            background=COLOR_CARD,
            foreground=COLOR_ACCENT,
            font=FONT_SECTION,
        )
        style.configure("Card.TLabel", background=COLOR_CARD, foreground=COLOR_TEXT)
        style.configure("TEntry", fieldbackground=COLOR_CARD, padding=4)
        style.configure(
            "Treeview",
            background=COLOR_CARD,
            fieldbackground=COLOR_CARD,
            foreground=COLOR_TEXT,
            rowheight=26,
            font=FONT_TABLE,
        )
        style.configure(
            "Treeview.Heading",
            background="#DDE6EE",
            foreground=COLOR_HEADER,
            font=FONT_SECTION,
        )
        style.map(
            "Treeview",
            background=[("selected", COLOR_ACCENT)],
            foreground=[("selected", "#FFFFFF")],
        )
        # Botones de colores: (estilo, color, color activo, color de texto).
        buttons = (
            ("Accent.TButton", COLOR_ACCENT, COLOR_ACCENT_ACTIVE, "#FFFFFF"),
            ("Danger.TButton", COLOR_DANGER, COLOR_DANGER_ACTIVE, "#FFFFFF"),
            ("Neutral.TButton", COLOR_NEUTRAL, COLOR_NEUTRAL_ACTIVE, COLOR_TEXT),
            ("Total.TButton", COLOR_TOTAL, COLOR_TOTAL_ACTIVE, "#FFFFFF"),
        )
        for name, color, active, text_color in buttons:
            style.configure(
                name,
                background=color,
                foreground=text_color,
                borderwidth=0,
                focuscolor=color,
                padding=(10, 6),
                font=FONT_BUTTON,
            )
            style.map(name, background=[("active", active), ("pressed", active)])
    except tk.TclError:
        pass


# ----------------------------------------------------------------------
# Base de datos
# ----------------------------------------------------------------------
def initializeDatabase():
    # Crea data.db y la tabla inventory si todavía no existen.
    # Es la misma tabla de la versión original, así los datos viejos
    # se pueden seguir abriendo.
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute(
            "CREATE TABLE IF NOT EXISTS inventory("
            "itemId INTEGER, itemName TEXT, itemPrice REAL, itemQuantity INTEGER)"
        )
        connection.commit()
    finally:
        connection.close()


def readProducts():
    # Devuelve las filas como (rowid, id, nombre, precio, cantidad).
    # El rowid identifica cada fila aunque haya IDs repetidos.
    connection = sqlite3.connect(DB_PATH)
    try:
        rows = connection.execute(
            "SELECT rowid, itemId, itemName, itemPrice, itemQuantity "
            "FROM inventory ORDER BY rowid DESC"
        ).fetchall()
    finally:
        connection.close()
    return rows


def addProduct(item_id, name, price, quantity):
    # Agrega un producto y cierra la conexión incluso si ocurre un error al guardarlo.
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute(
            "INSERT INTO inventory VALUES (?, ?, ?, ?)",
            (item_id, name, price, quantity),
        )
        connection.commit()
    finally:
        connection.close()


def updateProduct(row_id, item_id, name, price, quantity):
    # Modifica la fila elegida usando su rowid.
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute(
            "UPDATE inventory SET itemId = ?, itemName = ?, "
            "itemPrice = ?, itemQuantity = ? WHERE rowid = ?",
            (item_id, name, price, quantity, row_id),
        )
        connection.commit()
    finally:
        connection.close()


def deleteProduct(row_id):
    # Borra una sola fila por rowid.
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("DELETE FROM inventory WHERE rowid = ?", (row_id,))
        connection.commit()
    finally:
        connection.close()


def productIdExists(item_id):
    # Indica si ya hay un producto con ese ID (para no duplicarlo).
    connection = sqlite3.connect(DB_PATH)
    try:
        row = connection.execute(
            "SELECT 1 FROM inventory WHERE itemId = ?", (item_id,)
        ).fetchone()
    finally:
        connection.close()
    return row is not None


# ----------------------------------------------------------------------
# Formulario y acciones
# ----------------------------------------------------------------------
def clearFields():
    # Vacía los cuatro campos del formulario.
    for entry in (entryId, entryName, entryPrice, entryQuantity):
        entry.delete(0, tk.END)


def readForm():
    # Lee y valida los campos. Devuelve (id, nombre, precio, cantidad)
    # o None si hay un error (y muestra el mensaje).
    try:
        item_id = int(entryId.get())
        price = float(entryPrice.get().replace(",", "."))
        quantity = int(entryQuantity.get())
    except ValueError:
        messagebox.showerror(
            "Error", "Revisá los datos: ID y cantidad enteros, precio numérico."
        )
        return None
    name = entryName.get().strip()
    if not name:
        messagebox.showerror("Error", "El nombre no puede estar vacío.")
        return None
    if not math.isfinite(price) or max(item_id, price, quantity) > 2**63 - 1:
        messagebox.showerror("Error", "Revisá el ID, el precio y la cantidad. Hay valores fuera de rango.")
        return None
    if item_id < 0 or price < 0 or quantity < 0:
        messagebox.showerror("Error", "No se permiten valores negativos.")
        return None
    return item_id, name, price, quantity


def refreshTree():
    # Vuelve a dibujar la tabla y la barra de estado. Llama a readProducts.
    for item in tree.get_children():
        tree.delete(item)

    rows = readProducts()
    product_count = len(rows)
    unit_count = 0
    total_value = 0.0

    for index, row in enumerate(rows):
        item_id = row[1]
        name = row[2] or ""
        price = row[3] or 0
        quantity = row[4] or 0
        unit_count += quantity
        total_value += price * quantity

        # Una sola etiqueta por fila: agotado, stock bajo o rayado.
        if quantity <= 0:
            tag = "out"
        elif quantity <= LOW_STOCK_LIMIT:
            tag = "low"
        elif index % 2:
            tag = "odd"
        else:
            tag = ""
        tree.insert(
            "",
            "end",
            iid=str(row[0]),
            values=(item_id, name, price, quantity),
            tags=(tag,) if tag else (),
        )

    statusLabel.configure(
        text="{} productos · {} unidades · valor: ${:,.2f}".format(
            product_count, unit_count, total_value
        )
    )


def onSelect(event):
    # Pasa los datos de la fila elegida al formulario para modificarla.
    selection = tree.selection()
    if not selection:
        return
    values = tree.item(selection[0])["values"]
    clearFields()
    entryId.insert(0, values[0])
    entryName.insert(0, values[1])
    entryPrice.insert(0, values[2])
    entryQuantity.insert(0, values[3])


def createProduct():
    # Valida los datos, comprueba que el ID esté libre y agrega el producto a la tabla.
    data = readForm()
    if data is None:
        return
    if productIdExists(data[0]):
        messagebox.showerror(
            "ID repetido",
            "Ya existe un producto con ese ID. Seleccionalo en la tabla y usá Modificar.",
        )
        return
    addProduct(*data)
    refreshTree()
    clearFields()


def updateSelected():
    # Valida los cambios y actualiza la fila seleccionada sin repetir el ID de otro
    # producto.
    selection = tree.selection()
    if not selection:
        messagebox.showwarning("Atención", "Seleccioná un producto de la tabla.")
        return
    data = readForm()
    if data is None:
        return
    row_id = int(selection[0])
    if productIdExists(data[0]) and str(data[0]) != str(
        tree.item(selection[0])["values"][0]
    ):
        messagebox.showerror("ID repetido", "Ya existe otro producto con ese ID.")
        return
    updateProduct(row_id, *data)
    refreshTree()
    clearFields()


def deleteSelected():
    # Pide confirmación antes de eliminar la fila seleccionada y actualizar la tabla.
    selection = tree.selection()
    if not selection:
        messagebox.showwarning("Atención", "Seleccioná un producto de la tabla.")
        return
    if not messagebox.askyesno("Eliminar", "¿Eliminar el producto seleccionado?"):
        return
    deleteProduct(int(selection[0]))
    refreshTree()
    clearFields()


def calculateTotal():
    # Suma precio por cantidad y muestra el total en una ventana chica.
    connection = sqlite3.connect(DB_PATH)
    try:
        row = connection.execute(
            "SELECT COALESCE(SUM(itemPrice * itemQuantity), 0) FROM inventory"
        ).fetchone()
    finally:
        connection.close()
    total = row[0] or 0

    window = tk.Toplevel(root)
    window.title("Valor total del inventario")
    window.geometry("340x150")
    window.configure(bg=COLOR_BACKGROUND)
    card = tk.Frame(
        window, bg=COLOR_CARD, highlightthickness=1, highlightbackground=COLOR_BORDER
    )
    card.pack(fill="both", expand=True, padx=10, pady=10)
    tk.Label(
        card,
        text="Valor total del inventario",
        font=FONT_SUBTITLE,
        bg=COLOR_CARD,
        fg=COLOR_MUTED,
    ).pack(pady=(18, 0))
    tk.Label(
        card,
        text="${:,.2f}".format(total),
        font=("Arial", 18, "bold"),
        bg=COLOR_CARD,
        fg=COLOR_ACCENT,
    ).pack(pady=(2, 18))


# ----------------------------------------------------------------------
# Ventana principal
# ----------------------------------------------------------------------
root = tk.Tk()
root.title("ALBIOSTOCK Legacy - Inventario")
maximizeWindow(root)
root.configure(bg=COLOR_BACKGROUND)
root.minsize(820, 500)
configureStyles()

# Encabezado con la marca.
header = tk.Frame(root, bg=COLOR_HEADER)
header.grid(row=0, column=0, sticky="ew")
tk.Label(
    header,
    text="ALBIOSTOCK",
    font=FONT_TITLE,
    bg=COLOR_HEADER,
    fg=COLOR_HEADER_TEXT,
).pack(anchor="w", padx=18, pady=(12, 0))
tk.Label(
    header,
    text="Inventario simple · versión legacy para equipos viejos",
    font=FONT_SUBTITLE,
    bg=COLOR_HEADER,
    fg=COLOR_HEADER_MUTED,
).pack(anchor="w", padx=18, pady=(0, 12))

# Tarjeta del formulario.
form = ttk.LabelFrame(root, text=" Producto ", style="Card.TLabelframe", padding=12)
form.grid(row=1, column=0, sticky="ew", padx=14, pady=(14, 8))
form.columnconfigure(1, weight=1)
form.columnconfigure(3, weight=1)

ttk.Label(form, text="ID", style="Card.TLabel").grid(row=0, column=0, sticky="w")
ttk.Label(form, text="Nombre", style="Card.TLabel").grid(
    row=0, column=2, sticky="w", padx=(12, 0)
)
entryId = ttk.Entry(form, font=FONT_ENTRY)
entryId.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 8))
entryName = ttk.Entry(form, font=FONT_ENTRY)
entryName.grid(row=1, column=2, columnspan=2, sticky="ew", padx=(12, 0), pady=(2, 8))

ttk.Label(form, text="Precio", style="Card.TLabel").grid(row=2, column=0, sticky="w")
ttk.Label(form, text="Cantidad", style="Card.TLabel").grid(
    row=2, column=2, sticky="w", padx=(12, 0)
)
entryPrice = ttk.Entry(form, font=FONT_ENTRY)
entryPrice.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 0))
entryQuantity = ttk.Entry(form, font=FONT_ENTRY)
entryQuantity.grid(row=3, column=2, columnspan=2, sticky="ew", padx=(12, 0), pady=(2, 0))
entryId.focus_set()

# Botones de acción.
buttons = tk.Frame(root, bg=COLOR_BACKGROUND)
buttons.grid(row=2, column=0, sticky="ew", padx=14)
for index in range(4):
    buttons.columnconfigure(index, weight=1)

createButton = ttk.Button(
    buttons, text="+ Nuevo producto", style="Accent.TButton", command=createProduct
)
createButton.grid(row=0, column=0, sticky="ew", padx=(0, 6), pady=4)

deleteButton = ttk.Button(
    buttons, text="Eliminar", style="Danger.TButton", command=deleteSelected
)
deleteButton.grid(row=0, column=1, sticky="ew", padx=(0, 6), pady=4)

updateButton = ttk.Button(
    buttons, text="Modificar", style="Neutral.TButton", command=updateSelected
)
updateButton.grid(row=0, column=2, sticky="ew", padx=(0, 6), pady=4)

totalButton = ttk.Button(
    buttons, text="Valor total", style="Total.TButton", command=calculateTotal
)
totalButton.grid(row=0, column=3, sticky="ew", pady=4)

# Tabla con barra de desplazamiento (útil en pantallas chicas).
tableFrame = tk.Frame(
    root, bg=COLOR_CARD, highlightthickness=1, highlightbackground=COLOR_BORDER
)
tableFrame.grid(row=3, column=0, sticky="nsew", padx=14, pady=(10, 8))
tableFrame.rowconfigure(0, weight=1)
tableFrame.columnconfigure(0, weight=1)

tree = ttk.Treeview(
    tableFrame,
    columns=("Numero", "Nombre", "Precio", "Cantidad"),
    show="headings",
)
tree.column("Numero", anchor="w", width=90)
tree.column("Nombre", anchor="w", width=260)
tree.column("Precio", anchor="w", width=110)
tree.column("Cantidad", anchor="w", width=100)
tree.heading("Numero", text="Número", anchor="w")
tree.heading("Nombre", text="Nombre", anchor="w")
tree.heading("Precio", text="Precio", anchor="w")
tree.heading("Cantidad", text="Cantidad", anchor="w")
tree.grid(row=0, column=0, sticky="nsew")
tree.bind("<<TreeviewSelect>>", onSelect)

# Colores de fila: alternado, stock bajo y agotado.
tree.tag_configure("odd", background=COLOR_ROW_ALT)
tree.tag_configure("low", background=COLOR_LOW)
tree.tag_configure("out", background=COLOR_OUT)

scrollbar = ttk.Scrollbar(tableFrame, orient="vertical", command=tree.yview)
tree.configure(yscrollcommand=scrollbar.set)
scrollbar.grid(row=0, column=1, sticky="ns")

# Barra de estado inferior.
statusLabel = tk.Label(
    root, text="", anchor="w", bg=COLOR_STATUS, fg=COLOR_MUTED, padx=14, pady=5
)
statusLabel.grid(row=4, column=0, sticky="ew")

# La tabla es lo único que se estira al agrandar la ventana.
root.grid_rowconfigure(3, weight=1)
root.grid_columnconfigure(0, weight=1)

# Inicializar la base antes de leerla y dibujar la tabla.
initializeDatabase()
refreshTree()

if __name__ == "__main__":
    root.mainloop()
