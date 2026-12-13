#!/usr/bin/env bash
# Compila ALBIOSTOCK en Ubuntu, Debian o cualquier Linux.
#
# Antes de correrlo hace falta:
#   sudo apt install python3 python3-tk python3-venv
#
# Uso:
#   packaging/build_linux.sh
#   packaging/build_linux.sh --onefile
set -euo pipefail

cd "$(dirname "$0")/.."

# Chequeos previos: sin Tkinter o sin venv el build no puede arrancar.
if ! python3 -c "import tkinter" >/dev/null 2>&1; then
    echo "Falta Tkinter. Instalalo con: sudo apt install python3-tk" >&2
    exit 1
fi
if ! python3 -c "import venv" >/dev/null 2>&1; then
    echo "Falta el módulo venv. Instalalo con: sudo apt install python3-venv" >&2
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

# Empaqueta el resultado para subirlo a GitHub Releases.
if [ -d "dist/ALBIOSTOCK" ]; then
    tar -czf "dist/ALBIOSTOCK-linux.tar.gz" -C dist ALBIOSTOCK
    echo "Paquete creado: dist/ALBIOSTOCK-linux.tar.gz"
fi
