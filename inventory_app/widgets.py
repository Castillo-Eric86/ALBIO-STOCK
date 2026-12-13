# Widgets reutilizables y utilidades de interfaz.
#
# Los usan `inventory_view.py`, `settings_view.py`, `dialogs.py` y
# `app.py`. Son widgets livianos, pensados para no cargar la interfaz en
# equipos viejos.

from __future__ import annotations

import os
import subprocess
import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from .i18n import Translator
from .themes import Theme, blendColors

FONT_CANDIDATES = (
    "Segoe UI",
    "Inter",
    "Ubuntu",
    "Cantarell",
    "Noto Sans",
    "DejaVu Sans",
    "Helvetica",
    "Arial",
)


def pickFontFamily(root: tk.Misc) -> str:
    # Elige la primera fuente disponible con buen aspecto en cada sistema.
    #
    # Recorre `FONT_CANDIDATES` comparando con `tkfont.families`. La llama
    # `InventoryApp.__init__` una sola vez y el resultado se reutiliza en
    # todos los estilos.
    available = set(tkfont.families(root))
    for candidate in FONT_CANDIDATES:
        if candidate in available:
            return candidate
    return "TkDefaultFont"


def centerWindow(window: tk.Misc, parent: tk.Misc | None = None) -> None:
    # Centra una ventana sobre su padre (o sobre la pantalla).
    #
    # Llama a `update_idletasks` primero para que Tk sepa el tamaño real.
    # La usa `ProductDialog` y la ventana principal.
    window.update_idletasks()
    width = window.winfo_width()
    height = window.winfo_height()
    if parent is not None and parent.winfo_exists():
        parent.update_idletasks()
        x = parent.winfo_rootx() + max(0, (parent.winfo_width() - width) // 2)
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - height) // 3)
    else:
        x = max(0, (window.winfo_screenwidth() - width) // 2)
        y = max(0, (window.winfo_screenheight() - height) // 2)
    window.geometry(f"+{x}+{y}")


def openPath(path: str | os.PathLike[str]) -> None:
    # Abre una carpeta en el explorador del sistema operativo.
    #
    # Usa `os.startfile` en Windows, `open` en macOS y `xdg-open` en Linux.
    # La llama `SettingsView` para mostrar dónde vive la base.
    target = str(path)
    if sys.platform.startswith("win"):
        os.startfile(target)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", target])
    else:
        subprocess.Popen(["xdg-open", target])


class StatChip(ttk.Frame):
    # Tarjeta chica con un número y una etiqueta.
    # Tarjeta chica con un número grande y una etiqueta.
    #
    # La usa `InventoryView` para los totales de arriba de la tabla.

    def __init__(self, parent: tk.Misc, label: str, value: str = "0") -> None:
        # Constructor: deja la instancia lista para usarse.
        super().__init__(parent, style="Card.TFrame", padding=(14, 8))
        self.value_label = ttk.Label(self, text=value, style="StatValue.TLabel")
        self.value_label.pack(anchor="w")
        self.label = ttk.Label(self, text=label, style="StatLabel.TLabel")
        self.label.pack(anchor="w")

    def setValue(self, value: str) -> None:
        # Actualiza el número visible.
        #
        # Llama a `ttk.Label.configure`. Lo usa `InventoryView._updateStats`.
        self.value_label.configure(text=value)

    def setLabel(self, label: str) -> None:
        # Actualiza el texto de la etiqueta.
        #
        # Llama a `ttk.Label.configure`. Hoy no lo usa nadie, pero queda
        # para poder traducir las tarjetas sin recrearlas.
        self.label.configure(text=label)


class ThemePreview(ttk.Frame):
    # Muestra los colores del tema con ejemplos.
    # Muestra los colores del tema actual con texto y badges de ejemplo.
    #
    # Lo crea `SettingsView` cada vez que se abre la pestaña de ajustes.

    def __init__(
        # Constructor: deja la instancia lista para usarse.
        self,
        parent: tk.Misc,
        theme: Theme,
        translator: Translator,
        font_family: str,
    ) -> None:
        super().__init__(parent, style="Card.TFrame")
        self.theme = theme
        self.translator = translator
        self.font_family = font_family
        self._buildInterface()

    def _buildInterface(self) -> None:
        # Dibuja las muestras de color, el texto y los badges.
        #
        # Llama a `Translator.translate` para los textos y a `blendColors`
        # para los fondos suaves de "Stock bajo" y "Sin stock".
        theme = self.theme
        translator = self.translator
        family = self.font_family

        swatches = [
            ("settings.preview", theme.background),
            ("settings.preview_text", theme.text),
            ("settings.preview_muted", theme.text_muted),
            ("settings.preview_accent", theme.accent),
            ("settings.preview_low", theme.warning),
            ("settings.preview_out", theme.danger),
        ]
        swatch_row = tk.Frame(self, bg=theme.surface)
        swatch_row.pack(fill="x")
        for key, color in swatches:
            item = tk.Frame(swatch_row, bg=theme.surface)
            item.pack(side="left", padx=(0, 10))
            canvas = tk.Canvas(
                item,
                width=38,
                height=22,
                bg=color,
                highlightthickness=1,
                highlightbackground=theme.border,
            )
            canvas.pack()
            tk.Label(
                item,
                text=translator.translate(key),
                bg=theme.surface,
                fg=theme.text_muted,
                font=(family, 8),
            ).pack()

        sample = tk.Frame(
            self,
            bg=theme.surface,
            highlightthickness=1,
            highlightbackground=theme.border,
        )
        sample.pack(fill="x", pady=(10, 0))
        tk.Label(
            sample,
            text=translator.translate("settings.preview_text"),
            bg=theme.surface,
            fg=theme.text,
            font=(family, 10, "bold"),
        ).pack(anchor="w", padx=10, pady=(8, 0))
        tk.Label(
            sample,
            text=translator.translate("settings.preview_muted"),
            bg=theme.surface,
            fg=theme.text_muted,
            font=(family, 9),
        ).pack(anchor="w", padx=10)

        badges = tk.Frame(sample, bg=theme.surface)
        badges.pack(anchor="w", padx=10, pady=(6, 8))
        badge_data = [
            (translator.translate("inventory.status_ok"), theme.accent, theme.accent_text),
            (
                translator.translate("inventory.status_low"),
                blendColors(theme.surface, theme.warning, 0.28),
                theme.text,
            ),
            (
                translator.translate("inventory.status_out"),
                blendColors(theme.surface, theme.danger, 0.28),
                theme.text,
            ),
        ]
        for text, background, foreground in badge_data:
            tk.Label(
                badges,
                text=text,
                bg=background,
                fg=foreground,
                padx=8,
                pady=2,
                font=(family, 8, "bold"),
            ).pack(side="left", padx=(0, 6))


class ScrollableFrame(ttk.Frame):
    # Frame con scroll vertical.
    # Frame con scroll vertical para contenido que puede no entrar.
    #
    # Lo usa `SettingsView` cuando la ventana es chica. Adentro tiene un
    # `tk.Canvas` con un frame real y una barra de scroll de ttk.

    def __init__(self, parent: tk.Misc, background: str) -> None:
        # Constructor: deja la instancia lista para usarse.
        super().__init__(parent)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0, bg=background)
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        self.scrollbar.grid(row=0, column=1, sticky="ns")
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        # `inner` es el frame de verdad; el canvas sólo lo muestra.
        self.inner = ttk.Frame(self.canvas)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        # Cuando cambia el tamaño de cualquiera de los dos, se recalcula.
        self.inner.bind("<Configure>", self._onInnerConfigure)
        self.canvas.bind("<Configure>", self._onCanvasConfigure)
        # La rueda del mouse se activa sólo mientras el cursor está encima.
        self.canvas.bind("<Enter>", self._bindMouseWheel)
        self.canvas.bind("<Leave>", self._unbindMouseWheel)

    def _onInnerConfigure(self, _event: tk.Event) -> None:
        # Actualiza la zona scrolleable cuando crece el contenido.
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _onCanvasConfigure(self, event: tk.Event) -> None:
        # Hace que el contenido ocupe todo el ancho disponible.
        self.canvas.itemconfigure(self._window, width=event.width)

    def _bindMouseWheel(self, _event: tk.Event) -> None:
        # Engancha la rueda del mouse (Windows/macOS y Linux).
        self.canvas.bind_all("<MouseWheel>", self._onMouseWheel)
        self.canvas.bind_all("<Button-4>", self._onMouseWheelLinux)
        self.canvas.bind_all("<Button-5>", self._onMouseWheelLinux)

    def _unbindMouseWheel(self, _event: tk.Event) -> None:
        # Suelta la rueda del mouse al salir del frame.
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Button-4>")
        self.canvas.unbind_all("<Button-5>")

    def _onMouseWheel(self, event: tk.Event) -> None:
        # Desplaza una unidad según el evento de rueda estándar.
        delta = -1 if event.delta > 0 else 1
        self.canvas.yview_scroll(delta, "units")

    def _onMouseWheelLinux(self, event: tk.Event) -> None:
        # Igual que `_onMouseWheel`, pero para los botones 4/5 de X11.
        delta = -1 if event.num == 4 else 1
        self.canvas.yview_scroll(delta, "units")
