# ALBIOSTOCK

Inventario de escritorio para comercios y depósitos. Buscá productos, actualizá
precios y detectá qué necesitás reponer. Funciona sin conexión y guarda los datos
en una base SQLite local.

**Versión del código 1.1.1** · [Descargar](https://github.com/Castillo-Eric86/ALBIO-STOCK/releases) · [Probar con datos de ejemplo](#probar-la-demo) · [Compilar](packaging/README.md)

![Inventario de ALBIOSTOCK en español, con totales, filtros y productos con stock bajo o agotado](docs/capturas/inventario.png)

## Un recorrido por la aplicación

En este ejemplo hay 30 productos, 12 con stock bajo y 3 agotados. Para armar
una lista de reposición, elegí **Stock bajo** y hacé clic en **Cantidad**.
Podés acotar la lista por precio. Los totales de arriba siguen mostrando el
inventario completo.

| Reposición por cantidad y precio | Edición de un producto |
| :---: | :---: |
| [![Once productos con stock bajo y precio de hasta 5000, ordenados por cantidad](docs/capturas/reposicion.png)](docs/capturas/reposicion.png) | [![Formulario para cambiar el ID, el nombre, el precio y la cantidad](docs/capturas/producto.png)](docs/capturas/producto.png) |
| **Ajustes y respaldos** | **Interfaz en inglés** |
| [![Tema claro azul, umbral de stock, idioma y opciones de respaldo](docs/capturas/ajustes.png)](docs/capturas/ajustes.png) | [![Tema violeta oscuro con el inventario ordenado por valor de mayor a menor](docs/capturas/ingles.png)](docs/capturas/ingles.png) |

Hacé clic en las capturas para ampliarlas. En **Ajustes** podés elegir entre
siete temas, cambiar de idioma, definir el umbral de stock bajo y ajustar
cuántas filas se muestran por página.

## Probar la demo

Con el código descargado, abrí una terminal en la carpeta del proyecto.
Necesitás Python 3.8 o posterior con Tkinter. En Linux Mint, Ubuntu y Debian
podés instalar Tkinter con `sudo apt install python3-tk`.

```bash
python3 demo.py
```

La demo carga los [30 productos ficticios de las capturas](docs/inventario-ejemplo.csv).
El inventario, los ajustes y los respaldos de la demo se borran al salir.
Los archivos que exportes a otras carpetas se conservan.

Para trabajar con tu inventario, usá `python3 main.py`. En Windows podés usar
`py demo.py` y `py main.py`.

## Usar un ejecutable

En [Releases](https://github.com/Castillo-Eric86/ALBIO-STOCK/releases) elegí
el archivo para tu sistema y descomprimilo en una carpeta donde puedas guardar
datos. Revisá la versión publicada antes de descargarla.

| Sistema | Archivo | Abrí |
| --- | --- | --- |
| Linux | `ALBIOSTOCK-linux.tar.gz` | `ALBIOSTOCK` |
| Windows | `ALBIOSTOCK-windows.zip` | `ALBIOSTOCK.exe` |
| macOS | `ALBIOSTOCK-macos.zip` | `ALBIOSTOCK.app` |

Si Linux indica «Permiso denegado», abrí una terminal junto al ejecutable y
corré `chmod +x ALBIOSTOCK` y luego `./ALBIOSTOCK`.

## Importar y exportar

Desde **Archivo** podés importar CSV o JSON y exportar el inventario completo,
aunque la tabla esté filtrada. Un CSV en UTF-8 tiene esta estructura.

```csv
id,name,price,quantity
1001,Arroz largo fino 1 kg,1850,24
1002,Aceite de girasol 900 ml,3290,4
```

- Las cuatro columnas son obligatorias. Usá enteros no negativos para el ID y
  la cantidad. Si un precio lleva coma decimal, escribilo entre comillas.
- **Un ID existente actualiza el producto.** Si un ID aparece dos veces en el
  archivo, se usa la primera fila válida. Antes de confirmar, podés revisar
  cuántas filas se omitirán y los primeros errores.
- La aplicación crea un respaldo antes de importar. Si falla la copia, se
  cancela la importación. Si falla la escritura, se deshacen los cambios del lote.
- El CSV antepone una tabulación a nombres que una planilla podría interpretar
  como fórmulas. Para conservar el texto original al intercambiar datos, usá JSON.

## Cuidar los datos

En **Ajustes → Base de datos** podés ver la ruta de `data.db`, abrir su carpeta
y crear un respaldo. También podés indicar otra ruta con `INVENTORY_DB_PATH`.

La carpeta `backups/` conserva los diez respaldos más recientes. Antes de
actualizar, creá uno y guardá una copia fuera de la carpeta de la aplicación.
Para revisar una copia en Linux, colocala en una carpeta aparte con el nombre
`copia.db` y ejecutá desde el proyecto, ajustando la ruta si hace falta.

```bash
copia="$HOME/Documentos/copia.db"
if test -f "$copia"; then
    INVENTORY_DB_PATH="$copia" python3 main.py
else
    echo "Revisá la ruta de la copia."
fi
```

La base, los respaldos y las exportaciones contienen datos sin cifrar.
Guardalos en una carpeta privada y evitá subirlos a GitHub.

## Atajos

| Acción | Teclas |
| --- | --- |
| Crear un producto | `Ctrl + N` |
| Buscar | `Ctrl + F` |
| Editar una fila seleccionada | `Enter` o doble clic |
| Eliminar con confirmación | `Supr` |
| Importar CSV | `Ctrl + I` |
| Exportar CSV | `Ctrl + Mayús + E` |
| Salir | `Ctrl + Q` |

<details>
<summary>Ver la edición clásica para equipos antiguos</summary>

La [edición clásica](legacy/Inventory-Tkinter.py) reúne el formulario y la
tabla en una sola ventana. Guarda su propia base en `legacy/data.db`.

![Edición clásica de ALBIOSTOCK con el formulario de alta y la tabla de productos](docs/capturas/legacy.png)

</details>

## Pruebas y desarrollo

```bash
python3 -m unittest discover -s tests -v
```

Para incluir las pruebas de interfaz en Linux con una pantalla virtual,
instalá `xvfb` y `xauth` y ejecutá lo siguiente.

```bash
ALBIOSTOCK_GUI_TESTS=1 xvfb-run -a python3 -m unittest discover -s tests -v
```

Consultá la [guía de compilación](packaging/README.md) para generar ejecutables.

## Autor y licencia

Proyecto de **[Castillo-Eric86](https://github.com/Castillo-Eric86)**, estudiante
de programación. Distribuido bajo [MIT + Commons Clause](LICENSE).
