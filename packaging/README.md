# Compilar ALBIOSTOCK

La app es Python + Tkinter puro, así que "compilar" significa empaquetarla
con **PyInstaller** en un ejecutable que no necesita Python instalado.

> PyInstaller **no compila cruzado**: hay que compilar cada sistema en su
> propio sistema operativo (o usar el workflow de GitHub Actions que está
> en `.github/workflows/build.yml`).

Los scripts chequean lo mínimo antes de arrancar: que Python tenga Tkinter,
que exista `venv` (en Linux), y `build.py` avisa si falta PyInstaller o el
punto de entrada. Si todo está bien, crean un entorno virtual en
`.venv-build/`, instalan las dependencias y compilan.

## Requisitos por sistema

| Sistema | Requisitos | Comando |
| --- | --- | --- |
| Ubuntu / Debian | `sudo apt install python3 python3-tk python3-venv` | `packaging/build_linux.sh` |
| Windows | Python oficial (con Tcl/Tk) | `packaging\build_windows.bat` |
| macOS | Python de python.org (con Tcl/Tk) | `packaging/build_macos.sh` |

Todos aceptan `--onefile` para generar un único archivo:

```bash
packaging/build_linux.sh --onefile
packaging\build_windows.bat --onefile
packaging/build_macos.sh --onefile
```

El resultado queda en `dist/`:

- `dist/ALBIOSTOCK/` (modo carpeta, el que abre más rápido en PCs viejas).
- `dist/ALBIOSTOCK` / `ALBIOSTOCK.exe` si usás `--onefile`.
- En macOS, `dist/ALBIOSTOCK.app`.
- Los scripts de Linux y macOS además crean un `.tar.gz` / `.zip` listo
  para subir a GitHub Releases.

Si ejecutaste la aplicación dentro de `dist/`, mové la carpeta de la app
con su base y sus respaldos fuera de `dist/` antes de recompilar. El proceso
de compilación reemplaza la carpeta de salida. Para proteger los datos,
`build.py` se detiene si encuentra archivos de base de datos allí.

## Compatibilidad con sistemas viejos

- **Windows 7**: es el último Windows que soporta Python 3.8; compilá con
  Python 3.8 instalado en Windows 7/8. En Windows 8/10/11 usá Python 3.10+.
- **Linux viejo**: el binario depende de la `glibc` del sistema donde se
  compila. Para que corra en distribuciones antiguas, compilá en la más
  vieja que quieras soportar (por ejemplo Debian 10 / Ubuntu 18.04).
- **macOS**: compilá en cada arquitectura (Intel / Apple Silicon) o usá
  un Python universal2. El `.app` no está firmado; macOS puede pedir
  confirmación la primera vez.

## GitHub Actions

Escribí el texto de la publicación en [release.md](release.md).
El workflow `.github/workflows/build.yml` compila en Ubuntu, Windows y
macOS cuando subís un tag `v*` (o lo lanzás a mano desde la pestaña
Actions). Con un tag, además, crea una **Release** con los tres paquetes
listos para descargar; sin tag, los deja como artefactos de la ejecución
(requieren cuenta de GitHub para bajarlos).

```bash
git tag v1.1.1
git push origin v1.1.1
```
