from __future__ import annotations

import asyncio
import unittest

import discord
from discord import app_commands

from localization import PolishTranslator


class PolishTranslatorTests(unittest.TestCase):
    def test_command_names_are_localized_without_changing_internal_names(self):
        context = app_commands.TranslationContext(
            app_commands.TranslationContextLocation.command_name,
            None,
        )
        translated = asyncio.run(
            PolishTranslator().translate(
                app_commands.locale_str("profile_gear"),
                discord.Locale.polish,
                context,
            )
        )

        self.assertEqual(translated, "profil_sprzet")

    def test_pb_commands_have_polish_names(self):
        context = app_commands.TranslationContext(
            app_commands.TranslationContextLocation.command_name,
            None,
        )
        for source, expected in (("pb", "pb"), ("pb_remove", "usun_pb")):
            with self.subTest(source=source):
                translated = asyncio.run(
                    PolishTranslator().translate(
                        app_commands.locale_str(source),
                        discord.Locale.polish,
                        context,
                    )
                )
                self.assertEqual(translated, expected)

    def test_unsupported_locales_keep_the_default_command_name(self):
        context = app_commands.TranslationContext(
            app_commands.TranslationContextLocation.command_name,
            None,
        )
        translated = asyncio.run(
            PolishTranslator().translate(
                app_commands.locale_str("profile_gear"),
                discord.Locale.american_english,
                context,
            )
        )

        self.assertIsNone(translated)


if __name__ == "__main__":
    unittest.main()
