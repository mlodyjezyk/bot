"""Polish Discord application-command translations."""
from __future__ import annotations

import discord
from discord import app_commands


_COMMAND_NAMES = {
    "profile": "profil",
    "profile_gear": "profil_sprzet",
    "profile_aim": "profil_celowanie",
    "profile_rank": "profil_ranga",
    "profile_remove_rank": "usun_range",
    "pb": "pb",
    "pb_remove": "usun_pb",
    "compare": "porownaj",
    "teach": "naucz",
    "memory": "pamiec",
    "forget": "zapomnij",
    "mouse_search": "myszy",
    "gear": "polec_sprzet",
    "reset": "wyczysc_hist",
}

_COMMAND_DESCRIPTIONS = {
    "View your or another member's gear, aim & rank profile": "Zobacz profil sprzętu, celowania i rang swój lub innego gracza",
    "Set or update your peripherals on your community profile": "Ustaw lub zmień peryferia w swoim profilu",
    "Set or update your DPI, polling rate, sensitivity & cm/360": "Ustaw DPI, polling rate, czułość i cm/360",
    "Stack a game rank or aim benchmark onto your profile": "Dodaj rangę gry lub wynik aim benchmarku do profilu",
    "Remove a game or benchmark rank from your profile": "Usuń rangę gry lub benchmark z profilu",
    "Add or update an aim benchmark personal best": "Dodaj lub zaktualizuj rekord benchmarku aim",
    "Remove a personal best from your profile": "Usuń rekord PB z profilu",
    "Compare your gear, cm/360, and ranks with another member": "Porównaj sprzęt, cm/360 i rangi z innym graczem",
    "[Admin] Teach the bot a server rule, slang, or hardware tip": "[Admin] Naucz bota zasad, slangu lub wskazówki sprzętowej",
    "[Admin] View taught community notes for this server": "[Admin] Zobacz zapamiętane informacje o serwerze",
    "[Admin] Delete a taught community note by ID": "[Admin] Usuń zapamiętaną informację po jej ID",
    "Search the verified mouse catalog by specs and MSRP": "Przeszukaj katalog myszy według specyfikacji i ceny MSRP",
    "Get a quick, grounded peripheral recommendation": "Uzyskaj rekomendację peryferiów opartą na źródłach",
    "Clear your saved conversation history in this channel": "Wyczyść zapisaną historię rozmowy w tym kanale",
    "Calculate eDPI, cm/360, and convert sensitivity across games": "Oblicz eDPI, cm/360 i przelicz czułość między grami",
}

_PARAMETER_NAMES = {
    "member": "gracz",
    "mouse": "mysz",
    "mousepad": "podkladka",
    "skates": "slizgacze",
    "keyboard": "klawiatura",
    "monitor": "monitor",
    "audio": "audio",
    "grip": "chwyt",
    "bio": "opis",
    "dpi": "dpi",
    "polling_rate": "polling_rate",
    "main_game": "glowna_gra",
    "sens": "czulosc",
    "cm_per_360": "cm_na_360",
    "game": "gra",
    "rank": "ranga",
    "scenario": "scenariusz",
    "score": "wynik",
    "note_id": "id_notatki",
    "max_price": "max_cena",
    "max_weight_g": "max_waga_g",
    "connection": "polaczenie",
    "min_polling_hz": "min_polling_hz",
    "shape": "ksztalt",
    "category": "kategoria",
    "budget": "budzet",
    "details": "szczegoly",
    "from_game": "z_gry",
    "to_game": "do_gry",
    "sensitivity": "czulosc",
}

_PARAMETER_DESCRIPTIONS = {
    "Optional member to inspect (defaults to you)": "Gracz do podglądu; domyślnie Ty",
    "e.g. Endgame Gear OP1 8K V2": "Np. Endgame Gear OP1 8K V2",
    "e.g. Artisan FX Zero Soft": "Np. Artisan FX Zero Soft",
    "e.g. X-raypad Jade": "Np. X-raypad Jade",
    "e.g. Wooting 60HE / ATK RS7 V2": "Np. Wooting 60HE lub ATK RS7 V2",
    "e.g. 240Hz OLED / BenQ XL2566K": "Np. OLED 240 Hz lub BenQ XL2566K",
    "e.g. Truthear Zero Red / HyperX Cloud II": "Np. Truthear Zero Red lub HyperX Cloud II",
    "e.g. 18.5x10 cm Claw": "Np. 18,5 x 10 cm, claw",
    "Short tagline or favorite KovaaK's scenario": "Krótki opis lub ulubiony scenariusz KovaaK's",
    "Mouse DPI (e.g. 800)": "DPI myszy, np. 800",
    "Polling rate in Hz (e.g. 1000, 4000, 8000)": "Polling rate w Hz, np. 1000, 4000 lub 8000",
    "Main game for auto cm/360 calculation": "Główna gra do automatycznego obliczenia cm/360",
    "In-game sensitivity (e.g. 0.35)": "Czułość w grze, np. 0,35",
    "Manual cm/360 override (optional if main_game + dpi + sens are given)": "Ręczne cm/360; opcjonalne przy podaniu gry, DPI i czułości",
    "Game or benchmark (e.g. Valorant, CS2, Faceit, Voltaic, KovaaK's)": "Gra lub benchmark, np. Valorant, CS2, Faceit, Voltaic, KovaaK's",
    "Your rank or score (e.g. Ascendant 2, 22k Premier, Jade Complete)": "Twoja ranga lub wynik, np. Ascendant 2 albo Jade Complete",
    "Scenario or benchmark name (e.g. VT 1w4ts Novice S5)": "Nazwa scenariusza lub benchmarku, np. VT 1w4ts Novice S5",
    "Your personal best score": "Twój najlepszy wynik",
    "Scenario or benchmark name shown on your profile": "Nazwa scenariusza lub benchmarku widoczna na profilu",
    "Member to compare setups with": "Gracz do porównania zestawów",
    "Short topic (e.g. 'Server slang', 'Mousepad rule', 'Trusted shop')": "Krótki temat, np. slang serwera lub sprawdzony sklep",
    "What the bot should remember for this server": "Informacja, którą bot ma zapamiętać dla serwera",
    "Note ID shown in /memory": "ID informacji widoczne w /pamiec",
    "Maximum manufacturer MSRP, not a live store price": "Maksymalna cena katalogowa MSRP, nie aktualna cena sklepu",
    "Maximum mouse weight in grams": "Maksymalna waga myszy w gramach",
    "Wired or wireless connection": "Połączenie przewodowe lub bezprzewodowe",
    "Minimum maximum polling rate in Hz": "Minimalny maksymalny polling rate w Hz",
    "Exact shape category from the catalog": "Dokładna kategoria kształtu z katalogu",
    "Mouse, keyboard, mousepad, monitor, or headset": "Mysz, klawiatura, podkładka, monitor lub słuchawki",
    "Budget with currency (e.g. 400 PLN or $100)": "Budżet z walutą, np. 400 PLN",
    "Grip style, hand size, switch preference, or main games": "Chwyt, rozmiar dłoni, preferencje przełączników lub główne gry",
}

_CHOICES = {"Wired": "Przewodowa", "Wireless": "Bezprzewodowa"}


class PolishTranslator(app_commands.Translator):
    async def translate(
        self,
        string: app_commands.locale_str,
        locale: discord.Locale,
        context: app_commands.TranslationContext,
    ) -> str | None:
        if locale is not discord.Locale.polish:
            return None

        message = string.message
        location = context.location
        if location is app_commands.TranslationContextLocation.command_name:
            return _COMMAND_NAMES.get(message)
        if location is app_commands.TranslationContextLocation.command_description:
            return _COMMAND_DESCRIPTIONS.get(message)
        if location is app_commands.TranslationContextLocation.parameter_name:
            return _PARAMETER_NAMES.get(message)
        if location is app_commands.TranslationContextLocation.parameter_description:
            return _PARAMETER_DESCRIPTIONS.get(message)
        if location is app_commands.TranslationContextLocation.choice_name:
            return _CHOICES.get(message)
        return None
