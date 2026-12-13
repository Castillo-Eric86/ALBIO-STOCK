# ALBIOSTOCK

ALBIOSTOCK es una aplicación de escritorio para llevar el inventario de un
almacén, mercado o supermercado. Guarda los productos en una base local, no
necesita internet y funciona en computadoras no muy nuevas.

**Versión 1.1.0**

## Qué podés hacer

- Cargar, editar y borrar productos con ID, nombre, precio y cantidad.
- Buscar y filtrar el inventario por nombre, ID, estado de stock o rango de precio.
- Ver al instante los totales: productos, unidades, valor del inventario, stock
  bajo y productos agotados.
- Ordenar por cualquier columna y moverte entre páginas.
- Importar y exportar en CSV o JSON.
- Hacer respaldos de la base de datos.
- Elegir entre 7 temas (claros, oscuros y alto contraste) y cambiar entre
  español e inglés.

## ¿Para qué sirve?

Para saber qué tenés y cuánto stock te queda sin complicarte: sirve en
almacenes, mercados, supermercados, kioscos, ferreterías, farmacias, depósitos
o cualquier emprendimiento que necesite llevar un inventario simple.

## Ejecutarla con Python (opcional)

Si preferís no usar el ejecutable, necesitás Python 3.8 o superior con Tkinter.
En Linux Mint, Ubuntu o Debian:

```bash
sudo apt install python3-tk
python3 main.py
```

En Windows y macOS, Tkinter viene incluido en el instalador oficial de Python.

## Descargar

Los ejecutables se publican en la pestaña **Releases** de GitHub:

- `ALBIOSTOCK-linux.tar.gz` → Linux (Ubuntu, Debian, Mint y similares)
- `ALBIOSTOCK-windows.zip` → Windows 8, 10 y 11
- `ALBIOSTOCK-macos.zip` → macOS

Descomprimí el archivo y ejecutá `ALBIOSTOCK`.

En Linux, si dice "permiso denegado":

```bash
chmod +x ALBIOSTOCK
./ALBIOSTOCK
```

En macOS, la primera vez puede pedir confirmación: clic derecho sobre la app →
**Abrir**.

## Autor y licencia

Hecho por **Castillo-Eric86**, estudiante de programación. No tengo un
conocimiento avanzado de Python y solo mejoro un repositorio que deje hace tiempo.

Se distribuye con licencia **MIT + Commons Clause**: se puede usar, copiar,
modificar y compartir gratis, incluso con fines comerciales, pero no se puede
vender ni ofrecer como servicio alojado. Es *source available*, no open source
según la OSI. El texto completo está en [LICENSE](LICENSE).
