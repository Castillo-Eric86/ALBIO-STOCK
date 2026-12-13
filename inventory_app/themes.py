# Sistema de temas de la aplicación.
#
# Cada tema define una paleta completa. `applyTtkTheme` la traduce a
# estilos de ttk, así ningún widget queda con texto ilegible.

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

DEFAULT_THEME = "dark"


@dataclass(frozen=True)
class Theme:
    # Paleta de colores de un tema.
    # Paleta de colores de un tema.

    key: str
    name_key: str
    mode: str  # light | dark | contrast
    background: str
    surface: str
    surface_alt: str
    header: str
    text: str
    text_muted: str
    border: str
    accent: str
    accent_hover: str
    accent_text: str
    danger: str
    danger_text: str
    warning: str
    success: str
    selection: str
    sidebar: str
    sidebar_text: str
    sidebar_active: str
    sidebar_active_text: str


THEMES: Dict[str, Theme] = {
    "light": Theme(
        key="light",
        name_key="theme.light",
        mode="light",
        background="#F3F4F6",
        surface="#FFFFFF",
        surface_alt="#F9FAFB",
        header="#EEF0F3",
        text="#111827",
        text_muted="#6B7280",
        border="#D1D5DB",
        accent="#2563EB",
        accent_hover="#1D4ED8",
        accent_text="#FFFFFF",
        danger="#DC2626",
        danger_text="#FFFFFF",
        warning="#B45309",
        success="#15803D",
        selection="#DBEAFE",
        sidebar="#FFFFFF",
        sidebar_text="#374151",
        sidebar_active="#EFF6FF",
        sidebar_active_text="#1D4ED8",
    ),
    "light_blue": Theme(
        key="light_blue",
        name_key="theme.light_blue",
        mode="light",
        background="#EAF1FB",
        surface="#FFFFFF",
        surface_alt="#F4F8FE",
        header="#DCE8F9",
        text="#0F2540",
        text_muted="#5B7189",
        border="#C3D5EC",
        accent="#1D4ED8",
        accent_hover="#1E40AF",
        accent_text="#FFFFFF",
        danger="#B91C1C",
        danger_text="#FFFFFF",
        warning="#92400E",
        success="#166534",
        selection="#CFE0FA",
        sidebar="#F7FAFF",
        sidebar_text="#334E68",
        sidebar_active="#DCE8F9",
        sidebar_active_text="#1D4ED8",
    ),
    "light_green": Theme(
        key="light_green",
        name_key="theme.light_green",
        mode="light",
        background="#EDF5EE",
        surface="#FFFFFF",
        surface_alt="#F6FBF6",
        header="#E0EEE2",
        text="#14281A",
        text_muted="#55715D",
        border="#C9DFCC",
        accent="#15803D",
        accent_hover="#166534",
        accent_text="#FFFFFF",
        danger="#B91C1C",
        danger_text="#FFFFFF",
        warning="#92400E",
        success="#15803D",
        selection="#D7EEDB",
        sidebar="#F7FCF8",
        sidebar_text="#2F4A36",
        sidebar_active="#E0EEE2",
        sidebar_active_text="#15803D",
    ),
    "dark": Theme(
        key="dark",
        name_key="theme.dark",
        mode="dark",
        background="#14161A",
        surface="#1C1F24",
        surface_alt="#22262C",
        header="#282C33",
        text="#E5E7EB",
        text_muted="#9CA3AF",
        border="#343A42",
        accent="#3B82F6",
        accent_hover="#2563EB",
        accent_text="#FFFFFF",
        danger="#EF4444",
        danger_text="#FFFFFF",
        warning="#F59E0B",
        success="#22C55E",
        selection="#1E3A5F",
        sidebar="#181B20",
        sidebar_text="#C4CAD3",
        sidebar_active="#242A33",
        sidebar_active_text="#60A5FA",
    ),
    "dark_blue": Theme(
        key="dark_blue",
        name_key="theme.dark_blue",
        mode="dark",
        background="#0E1726",
        surface="#152238",
        surface_alt="#1B2B45",
        header="#20334F",
        text="#E6EDF7",
        text_muted="#93A5BD",
        border="#2C4363",
        accent="#60A5FA",
        accent_hover="#3B82F6",
        accent_text="#0B1220",
        danger="#EF4444",
        danger_text="#FFFFFF",
        warning="#FBBF24",
        success="#34D399",
        selection="#1E3A5F",
        sidebar="#101B2E",
        sidebar_text="#B7C6DA",
        sidebar_active="#1D3050",
        sidebar_active_text="#93C5FD",
    ),
    "dark_violet": Theme(
        key="dark_violet",
        name_key="theme.dark_violet",
        mode="dark",
        background="#17121F",
        surface="#211A2C",
        surface_alt="#2A2138",
        header="#332845",
        text="#EDE9F5",
        text_muted="#A79BB8",
        border="#3E3350",
        accent="#A78BFA",
        accent_hover="#8B5CF6",
        accent_text="#17121F",
        danger="#EF4444",
        danger_text="#FFFFFF",
        warning="#FBBF24",
        success="#34D399",
        selection="#3B2A5C",
        sidebar="#1B1524",
        sidebar_text="#C9BEDB",
        sidebar_active="#2A2138",
        sidebar_active_text="#C4B5FD",
    ),
    "high_contrast": Theme(
        key="high_contrast",
        name_key="theme.high_contrast",
        mode="contrast",
        background="#000000",
        surface="#000000",
        surface_alt="#0D0D0D",
        header="#1A1A1A",
        text="#FFFFFF",
        text_muted="#D4D4D4",
        border="#FFFFFF",
        accent="#FFD400",
        accent_hover="#FFE14D",
        accent_text="#000000",
        danger="#FF4D4D",
        danger_text="#000000",
        warning="#FFC400",
        success="#00E676",
        selection="#333300",
        sidebar="#000000",
        sidebar_text="#FFFFFF",
        sidebar_active="#1A1A00",
        sidebar_active_text="#FFD400",
    ),
}


def availableThemes() -> List[Theme]:
    # Devuelve los temas en un orden estable.
    #
    # Lo usan `SettingsView` para llenar el selector y la vista previa.
    return list(THEMES.values())


def getTheme(key: str) -> Theme:
    # Busca un tema por clave y cae en el tema por defecto.
    #
    # La llaman `InventoryApp` al arrancar y al aplicar un tema.
    return THEMES.get(key, THEMES[DEFAULT_THEME])


def blendColors(color_a: str, color_b: str, ratio: float) -> str:
    # Mezcla dos colores hex.
    #
    # Sirve para generar fondos suaves de filas (stock bajo, agotado) a
    # partir del color de superficie y el color de alerta. Llama a
    # `_hexToRgb` y la usan `InventoryView` y `ThemePreview`.
    ratio = max(0.0, min(1.0, ratio))
    a = _hexToRgb(color_a)
    b = _hexToRgb(color_b)
    mixed = tuple(round(x + (y - x) * ratio) for x, y in zip(a, b))
    return "#{:02X}{:02X}{:02X}".format(*mixed)


def _hexToRgb(color: str) -> tuple[int, int, int]:
    # Convierte un color `#RRGGBB` en una tupla (rojo, verde, azul).
    #
    # Sólo la usa `blendColors`.
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def applyTtkTheme(root: tk.Misc, theme: Theme, font_family: str = "TkDefaultFont") -> None:
    # Aplica la paleta a todos los estilos de ttk que usa la app.
    #
    # Configura el estilo base, contenedores, etiquetas, botones, campos,
    # tabla, scrollbars y tarjetas. La llama `InventoryApp` al iniciar y
    # cada vez que se cambia de tema. No modifica la paleta: sólo la pinta.
    import tkinter as tk
    from tkinter import ttk

    root.configure(bg=theme.background)  # type: ignore[attr-defined]
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    base = (font_family, 10)
    bold = (font_family, 10, "bold")
    small = (font_family, 9)
    title = (font_family, 20, "bold")
    value = (font_family, 16, "bold")
    nav = (font_family, 11)

    # Estilos base: todo hereda colores legibles.
    style.configure(
        ".",
        background=theme.background,
        foreground=theme.text,
        fieldbackground=theme.surface,
        bordercolor=theme.border,
        lightcolor=theme.surface,
        darkcolor=theme.surface,
        troughcolor=theme.surface_alt,
        focuscolor=theme.accent,
        font=base,
    )

    # Contenedores y etiquetas.
    style.configure("TFrame", background=theme.background)
    style.configure("Content.TFrame", background=theme.background)
    style.configure("Sidebar.TFrame", background=theme.sidebar)
    style.configure("Card.TFrame", background=theme.surface)

    style.configure("TLabel", background=theme.background, foreground=theme.text)
    style.configure("Muted.TLabel", background=theme.background, foreground=theme.text_muted, font=small)
    style.configure("Title.TLabel", background=theme.background, foreground=theme.text, font=title)
    style.configure("Subtitle.TLabel", background=theme.background, foreground=theme.text_muted, font=small)
    style.configure("StatValue.TLabel", background=theme.surface, foreground=theme.text, font=value)
    style.configure("StatLabel.TLabel", background=theme.surface, foreground=theme.text_muted, font=small)
    style.configure("Error.TLabel", background=theme.background, foreground=theme.danger, font=small)
    style.configure("CardTitle.TLabel", background=theme.surface, foreground=theme.text, font=bold)
    style.configure("CardLabel.TLabel", background=theme.surface, foreground=theme.text)
    style.configure("CardMuted.TLabel", background=theme.surface, foreground=theme.text_muted, font=small)
    style.configure("Empty.TLabel", background=theme.surface, foreground=theme.text, font=(font_family, 13, "bold"))
    style.configure("EmptyHint.TLabel", background=theme.surface, foreground=theme.text_muted, font=small)

    style.configure("SidebarTitle.TLabel", background=theme.sidebar, foreground=theme.sidebar_text, font=(font_family, 14, "bold"))
    style.configure("SidebarSubtitle.TLabel", background=theme.sidebar, foreground=theme.text_muted, font=small)
    style.configure("SidebarVersion.TLabel", background=theme.sidebar, foreground=theme.text_muted, font=(font_family, 8))

    # Botones.
    style.configure(
        "TButton",
        padding=(12, 6),
        background=theme.surface_alt,
        foreground=theme.text,
        bordercolor=theme.border,
        relief="flat",
        focusthickness=0,
        font=base,
    )
    style.map(
        "TButton",
        background=[("pressed", theme.header), ("active", theme.header)],
        foreground=[("disabled", theme.text_muted)],
    )
    style.configure(
        "Accent.TButton",
        background=theme.accent,
        foreground=theme.accent_text,
        bordercolor=theme.accent,
        font=bold,
    )
    style.map(
        "Accent.TButton",
        background=[("pressed", theme.accent_hover), ("active", theme.accent_hover)],
        foreground=[("disabled", theme.text_muted)],
    )
    style.configure(
        "Danger.TButton",
        background=theme.danger,
        foreground=theme.danger_text,
        bordercolor=theme.danger,
        font=bold,
    )
    style.map("Danger.TButton", background=[("active", theme.danger), ("pressed", theme.danger)])
    style.configure(
        "DangerGhost.TButton",
        background=theme.surface,
        foreground=theme.danger,
        bordercolor=theme.border,
    )
    style.map("DangerGhost.TButton", background=[("active", theme.surface_alt), ("pressed", theme.surface_alt)])
    style.configure(
        "Ghost.TButton",
        background=theme.background,
        foreground=theme.text_muted,
        bordercolor=theme.background,
        padding=(8, 6),
    )
    style.map("Ghost.TButton", background=[("active", theme.surface_alt)], foreground=[("active", theme.text)])
    style.configure(
        "Nav.TButton",
        background=theme.sidebar,
        foreground=theme.sidebar_text,
        bordercolor=theme.sidebar,
        anchor="w",
        padding=(16, 10),
        font=nav,
    )
    style.map(
        "Nav.TButton",
        background=[("active", theme.sidebar_active)],
        foreground=[("active", theme.sidebar_active_text)],
    )
    style.configure(
        "NavActive.TButton",
        background=theme.sidebar_active,
        foreground=theme.sidebar_active_text,
        bordercolor=theme.sidebar_active,
        anchor="w",
        padding=(16, 10),
        font=(font_family, 11, "bold"),
    )

    # Campos de entrada.
    for name in ("TEntry", "TSpinbox"):
        style.configure(
            name,
            fieldbackground=theme.surface,
            foreground=theme.text,
            insertcolor=theme.text,
            bordercolor=theme.border,
            padding=(8, 5),
            arrowcolor=theme.text_muted,
        )
        style.map(
            name,
            bordercolor=[("focus", theme.accent)],
            lightcolor=[("focus", theme.accent)],
            darkcolor=[("focus", theme.accent)],
        )
    style.configure(
        "TCombobox",
        fieldbackground=theme.surface,
        background=theme.surface_alt,
        foreground=theme.text,
        arrowcolor=theme.text_muted,
        bordercolor=theme.border,
        padding=(8, 5),
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", theme.surface)],
        foreground=[("readonly", theme.text)],
        selectbackground=[("readonly", theme.surface)],
        selectforeground=[("readonly", theme.text)],
        bordercolor=[("focus", theme.accent)],
    )
    style.configure(
        "TCheckbutton",
        background=theme.background,
        foreground=theme.text,
        focuscolor=theme.background,
    )
    style.map(
        "TCheckbutton",
        indicatorcolor=[("selected", theme.accent), ("!selected", theme.surface)],
        background=[("active", theme.background)],
    )
    style.configure(
        "Card.TCheckbutton",
        background=theme.surface,
        foreground=theme.text,
        focuscolor=theme.surface,
    )
    style.map(
        "Card.TCheckbutton",
        indicatorcolor=[("selected", theme.accent), ("!selected", theme.surface)],
        background=[("active", theme.surface)],
    )

    # Tabla.
    style.configure(
        "Treeview",
        background=theme.surface,
        fieldbackground=theme.surface,
        foreground=theme.text,
        bordercolor=theme.border,
        rowheight=30,
        font=base,
    )
    style.map(
        "Treeview",
        background=[("selected", theme.selection)],
        foreground=[("selected", theme.text)],
    )
    style.configure(
        "Treeview.Heading",
        background=theme.header,
        foreground=theme.text_muted,
        font=bold,
        padding=(8, 8),
        relief="flat",
        borderwidth=0,
    )
    style.map("Treeview.Heading", background=[("active", theme.surface_alt)])

    # Barras de desplazamiento y separadores.
    style.configure(
        "TScrollbar",
        background=theme.surface_alt,
        troughcolor=theme.background,
        bordercolor=theme.background,
        arrowcolor=theme.text_muted,
        gripcount=0,
    )
    style.map("TScrollbar", background=[("active", theme.border)])
    style.configure("TSeparator", background=theme.border)

    # Tarjetas con título (LabelFrame).
    style.configure(
        "Card.TLabelframe",
        background=theme.surface,
        bordercolor=theme.border,
        borderwidth=1,
        relief="solid",
        padding=(14, 10),
    )
    style.configure(
        "Card.TLabelframe.Label",
        background=theme.surface,
        foreground=theme.text_muted,
        font=bold,
    )

    # Listas desplegables de los combobox (son widgets clásicos).
    root.option_add("*TCombobox*Listbox.background", theme.surface)  # type: ignore[attr-defined]
    root.option_add("*TCombobox*Listbox.foreground", theme.text)  # type: ignore[attr-defined]
    root.option_add("*TCombobox*Listbox.selectBackground", theme.accent)  # type: ignore[attr-defined]
    root.option_add("*TCombobox*Listbox.selectForeground", theme.accent_text)  # type: ignore[attr-defined]
