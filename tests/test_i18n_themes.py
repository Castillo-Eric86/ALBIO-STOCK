# Pruebas de traducciones, formatos y temas.

from __future__ import annotations

import re
import unittest

from inventory_app.i18n import TRANSLATIONS, Translator
from inventory_app.themes import DEFAULT_THEME, THEMES, availableThemes, blendColors, getTheme


class TranslationTests(unittest.TestCase):
    # Pruebas de traducciones y formatos.
    def testBothLanguagesShareKeys(self) -> None:
        # Comprueba que haya una traducción en ambos idiomas para cada clave.
        self.assertEqual(set(TRANSLATIONS["es"]), set(TRANSLATIONS["en"]))

    def testFallbackForUnknownKey(self) -> None:
        # Verifica que se muestre la clave cuando falta la traducción.
        translator = Translator("es")
        self.assertEqual(translator.translate("clave.inexistente"), "clave.inexistente")

    def testInterpolation(self) -> None:
        # Comprueba que el número de página aparezca en el mensaje traducido.
        translator = Translator("es")
        self.assertIn("3", translator.translate("common.page", page=3, pages=5))

    def testMoneyFormat(self) -> None:
        # Verifica el símbolo de moneda y los separadores de miles y decimales en ambos
        # idiomas.
        self.assertEqual(Translator("es").formatMoney(1234.5), "$ 1.234,50")
        self.assertEqual(Translator("en").formatMoney(1234.5), "$1,234.50")

    def testNumberFormat(self) -> None:
        # Comprueba el separador de miles de las cantidades en español e inglés.
        self.assertEqual(Translator("es").formatNumber(12345), "12.345")
        self.assertEqual(Translator("en").formatNumber(12345), "12,345")


class ThemeTests(unittest.TestCase):
    # Pruebas de las paletas de temas.
    def testExpectedThemes(self) -> None:
        # Verifica que haya al menos siete temas y que sus claves no se repitan.
        self.assertGreaterEqual(len(THEMES), 7)
        keys = [theme.key for theme in availableThemes()]
        self.assertEqual(len(keys), len(set(keys)))

    def testHexColorsAreValid(self) -> None:
        # Comprueba que los códigos de color tengan seis dígitos hexadecimales.
        hex_color = re.compile(r"^#[0-9A-Fa-f]{6}$")
        for theme in availableThemes():
            for field, value in theme.__dict__.items():
                if isinstance(value, str) and value.startswith("#"):
                    self.assertRegex(value, hex_color, f"{theme.key}.{field}")

    def testUnknownThemeFallsBack(self) -> None:
        # Verifica que se use el tema predeterminado si la clave no existe.
        self.assertEqual(getTheme("nope").key, DEFAULT_THEME)

    def testBlend(self) -> None:
        # Comprueba el color intermedio y los dos extremos de la mezcla de colores.
        self.assertEqual(blendColors("#000000", "#FFFFFF", 0.5), "#808080")
        self.assertEqual(blendColors("#FFFFFF", "#000000", 0.0), "#FFFFFF")
        self.assertEqual(blendColors("#FFFFFF", "#000000", 1.0), "#000000")


if __name__ == "__main__":
    unittest.main()
