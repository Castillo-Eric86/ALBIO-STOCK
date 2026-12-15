"""Escritura de archivos locales sin truncar el original si falla el guardado."""

from __future__ import annotations

import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, TextIO


@contextmanager
def atomicTextFile(path: Path) -> Iterator[TextIO]:
    # Permite escribir en un archivo temporal y reemplaza el original solo si se
    # completa el guardado. El archivo temporal se cierra antes del reemplazo para que
    # también funcione en Windows.
    file = tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
    )
    try:
        with file:
            yield file
            file.flush()
            os.fsync(file.fileno())
        os.replace(file.name, path)
    finally:
        Path(file.name).unlink(missing_ok=True)
