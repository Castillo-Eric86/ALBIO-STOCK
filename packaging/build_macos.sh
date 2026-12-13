#!/usr/bin/env bash
# Compila ALBIOSTOCK en macOS.
#
# Se recomienda el Python oficial de python.org (incluye Tcl/Tk).
# El resultado es dist/ALBIOSTOCK.app (y una carpeta dist/ALBIOSTOCK).
# Hay que compilar en cada arquitectura que se quiera distribuir (Intel y Apple Silicon).
#
# Uso:
#   packaging/build_macos.sh
#   packaging/build_macos.sh --onefile
set -euo pipefail

cd "$(dirname "$0")/.."

# Chequeo previo: el Python de Homebrew no trae Tkinter por defecto.
if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "Falta Tkinter. Usá el Python de python.org o instalá: brew install python-tk" >&2
    exit 1
fi

if [ ! -d ".venv-build" ]; then
    python3 -m venv .venv-build
fi
# shellcheck disable=SC1091
source .venv-build/bin/activate

python -m pip install --upgrade pip
python -m pip install -r packaging/requirements-build.txt

python build.py "$@"

# Empaqueta el .app para subirlo a GitHub Releases.
if [ -d "dist/ALBIOSTOCK.app" ]; then
    ditto -c -k --sequesterRsrc --keepParent "dist/ALBIOSTOCK.app" "dist/ALBIOSTOCK-macos.zip"
    echo "Paquete creado: dist/ALBIOSTOCK-macos.zip"
fi
