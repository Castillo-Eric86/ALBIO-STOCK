# Configuración persistente de la aplicación.
#
# Los ajustes se guardan en un JSON dentro de la carpeta de configuración
# del usuario, así no ensucian el repositorio y se conservan entre sesiones.

from __future__ import annotations

import json
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from .files import atomicTextFile
from .themes import DEFAULT_THEME, THEMES

APP_DIR_NAME = "ALBIOSTOCK"
LANGUAGES = ("es", "en")


def getConfigDir() -> str:
    # Devuelve la carpeta de configuración según el sistema operativo.
    #
    # En Windows usa `%APPDATA%`, en macOS `~/Library/Application Support`
    # y en Linux `$XDG_CONFIG_HOME` (o `~/.config`). La llama
    # `SettingsManager.__init__` para armar la ruta del JSON.
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, APP_DIR_NAME)
    if sys.platform == "darwin":
        return os.path.join(
            os.path.expanduser("~"), "Library", "Application Support", APP_DIR_NAME
        )
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
        os.path.expanduser("~"), ".config"
    )
    return os.path.join(base, APP_DIR_NAME)


def getLicensePath() -> str | None:
    # Busca el archivo LICENSE y devuelve su ruta (o None).
    #
    # Lo revisa primero junto al ejecutable empaquetado y después en la
    # raíz del proyecto. Lo usa `SettingsView._openLicense`.
    candidates = []
    if getattr(sys, "frozen", False):
        base = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
        candidates.extend([base / "LICENSE", Path(sys.executable).parent / "LICENSE"])
    candidates.append(Path(__file__).resolve().parent.parent / "LICENSE")
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return None


@dataclass
class AppSettings:
    # Agrupa las preferencias de la aplicación y sus valores iniciales.

    theme: str = DEFAULT_THEME
    language: str = "es"
    rows_per_page: int = 25
    low_stock_threshold: int = 5
    confirm_exit: bool = True
    backup_on_exit: bool = True


class SettingsManager:
    # Lee, valida y guarda las preferencias del usuario en un archivo JSON.

    def __init__(self, path: str | None = None) -> None:
        # Elige la ruta del archivo de configuración y carga los ajustes guardados.
        self.path = path or os.path.join(getConfigDir(), "settings.json")
        self.settings = self.loadSettings()

    def loadSettings(self) -> AppSettings:
        # Lee las preferencias del archivo JSON. Si falta un dato o tiene un formato
        # inválido, usa el valor predeterminado de esa opción.
        defaults = AppSettings()
        try:
            with open(self.path, "r", encoding="utf-8") as file:
                raw = json.load(file)
        except (OSError, ValueError, RecursionError):
            return defaults
        if not isinstance(raw, dict):
            return defaults

        theme = raw.get("theme", defaults.theme)
        if not isinstance(theme, str) or theme not in THEMES:
            theme = defaults.theme
        language = raw.get("language", defaults.language)
        if language not in LANGUAGES:
            language = defaults.language

        return AppSettings(
            theme=theme,
            language=language,
            rows_per_page=_clampValue(
                raw.get("rows_per_page"), 10, 200, defaults.rows_per_page
            ),
            low_stock_threshold=_clampValue(
                raw.get("low_stock_threshold"), 0, 999, defaults.low_stock_threshold
            ),
            confirm_exit=_readBool(raw.get("confirm_exit"), defaults.confirm_exit),
            backup_on_exit=_readBool(raw.get("backup_on_exit"), defaults.backup_on_exit),
        )

    def saveSettings(self) -> None:
        # Crea la carpeta de configuración si hace falta y reemplaza el archivo de
        # ajustes una vez que termina de escribir el nuevo.
        path = Path(self.path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with atomicTextFile(path) as file:
            json.dump(asdict(self.settings), file, indent=2, ensure_ascii=False)

    def resetSettings(self) -> AppSettings:
        # Restaura los valores por defecto y los guarda.
        #
        # La llama `InventoryApp.restoreDefaults` cuando el usuario
        # confirma "Restaurar valores".
        self.settings = AppSettings()
        self.saveSettings()
        return self.settings


def _readBool(value: object, default: bool) -> bool:
    # Acepta únicamente valores booleanos. Si recibe texto u otro tipo de dato, devuelve
    # el valor predeterminado.
    return value if isinstance(value, bool) else default


def _clampValue(value: object, minimum: int, maximum: int, default: int) -> int:
    # Convierte un valor a entero y lo deja dentro del rango permitido.
    #
    # Si no se puede convertir devuelve `default`. Lo usa `loadSettings`.
    try:
        number = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError, OverflowError):
        return default
    return max(minimum, min(maximum, number))
