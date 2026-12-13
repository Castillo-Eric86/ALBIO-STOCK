# Compila ALBIOSTOCK con PyInstaller para el sistema actual.
#
# Uso:
#     python build.py            # carpeta dist/ALBIOSTOCK (abre más rápido)
#     python build.py --onefile  # un único ejecutable (más fácil de copiar)
#
# Requiere PyInstaller instalado (ver packaging/requirements-build.txt).
# No compila cruzado: cada sistema operativo se compila en su propio SO.
# La licencia se empaqueta junto al ejecutable para poder verla desde Ajustes.

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def _checkEnvironment() -> list[str]:
    # Revisa que estén Tkinter, PyInstaller y el punto de entrada.
    #
    # Devuelve la lista de problemas encontrados (vacía si está todo bien).
    # Los scripts de `packaging/` llaman a este archivo después de preparar el
    # entorno, así el mensaje de error es claro en cualquier sistema.
    problems = []
    try:
        import tkinter  # noqa: F401
    except ImportError:
        problems.append(
            "Falta Tkinter. En Ubuntu/Debian: sudo apt install python3-tk"
        )
    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        problems.append(
            "Falta PyInstaller. Instalalo con: "
            "python -m pip install -r packaging/requirements-build.txt"
        )
    if not (ROOT / "main.py").exists():
        problems.append("No se encontró main.py en la raíz del proyecto.")
    return problems


def main() -> int:
    # Arma el comando de PyInstaller y lo ejecuta.
    #
    # Primero llama a `_checkEnvironment`. Lee `--onefile` de la línea de
    # comandos. Todos los artefactos quedan en `dist/` y los temporales en
    # `build/`.
    problems = _checkEnvironment()
    if problems:
        print("No se puede compilar todavía:")
        for problem in problems:
            print(" -", problem)
        return 1

    onefile = "--onefile" in sys.argv[1:]
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--clean",
        "--windowed",
        "--name",
        "ALBIOSTOCK",
        "--onefile" if onefile else "--onedir",
        "--add-data",
        f"{ROOT / 'LICENSE'}{os.pathsep}.",
        "--distpath",
        str(ROOT / "dist"),
        "--workpath",
        str(ROOT / "build"),
        "--specpath",
        str(ROOT / "build"),
        str(ROOT / "main.py"),
    ]
    if sys.platform == "darwin":
        command += ["--osx-bundle-identifier", "com.castilloeric86.inventorytkinter"]

    print("Compilando ALBIOSTOCK...")
    print(" ".join(command))
    result = subprocess.run(command, cwd=ROOT)
    if result.returncode != 0:
        print("\nLa compilación falló. Revisá el mensaje de PyInstaller de arriba.")
        return result.returncode

    if sys.platform == "darwin":
        output = ROOT / "dist" / "ALBIOSTOCK.app"
    elif onefile:
        name = "ALBIOSTOCK.exe" if sys.platform.startswith("win") else "ALBIOSTOCK"
        output = ROOT / "dist" / name
    else:
        output = ROOT / "dist" / "ALBIOSTOCK"
    print(f"\nListo. El resultado está en:\n  {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
