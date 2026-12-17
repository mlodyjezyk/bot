# Bocik

Polski bot Discord do rozmów o sprzęcie gamingowym, ustawieniach, celowaniu i profilu gracza. Odpowiada po oznaczeniu bota albo w odpowiedzi na jego wiadomość.

## Wymagania

- Python 3.10 lub nowszy
- Aplikacja bota Discord z włączonym **Message Content Intent**
- Klucz do co najmniej jednego dostawcy AI: OpenRouter albo Google Gemini

## Instalacja

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
```

Wypełnij `DISCORD_TOKEN` oraz skonfiguruj dostawcę AI w środowisku hosta lub lokalnie w `.env`. Nie publikuj pliku `.env` ani nie wklejaj jego wartości do zgłoszeń.

| Tryb | Ustawienia |
| --- | --- |
| OpenRouter (domyślnie) | `OPENROUTER_API_KEY` |
| Gemini jako główny dostawca | `AI_PRIMARY_PROVIDER=gemini` i `GEMINI_API_KEY` z [Google AI Studio](https://aistudio.google.com/apikey). Jeśli `OPENROUTER_API_KEY` też jest ustawiony, OpenRouter pozostaje rezerwą. |
| OpenRouter z rezerwą Gemini | `OPENROUTER_API_KEY`, `GEMINI_FALLBACK_ENABLED=true` i `GEMINI_API_KEY` |

Gemini korzysta z osobnego limitu i rozliczeń Google. Przed włączeniem sprawdź [cennik i limity](https://ai.google.dev/gemini-api/docs/pricing) swojego projektu. Domyślny model to `gemini-3.5-flash-lite`; `GEMINI_MODEL` pozwala go zmienić. Po zmianie konfiguracji uruchom bota ponownie.

Uruchom bota:

```bash
python bot.py
```

Komendy Discorda synchronizują się przy starcie. Nazwy i opisy są lokalizowane na polski dla użytkowników z polskim locale; wewnętrzne nazwy pozostają kompatybilne.

## OpenRouter

Domyślnie odpowiedzi OpenRoutera idą na `nvidia/nemotron-3.5-lightning:free`, a screeny na `nvidia/nemotron-3.5-super-vl:free`. Po limicie albo pustej odpowiedzi bot przechodzi do kolejnego modelu z listy, ale wykonuje najwyżej trzy próby łącznie w OpenRouterze. `openrouter/free` jest na końcu listy i nie zawsze zostanie osiągnięty. Nadpisując model dla wybranego poziomu w `.env`, użyj wariantu `:free`.

| Zmienna | Rola |
| --- | --- |
| `OPENROUTER_DEFAULT_MODEL` | Model dla wszystkich poziomów, domyślnie `nvidia/nemotron-3.5-lightning:free` |
| `OPENROUTER_VISION_MODEL` | Model dla wiadomości ze screenem, domyślnie `nvidia/nemotron-3.5-super-vl:free` |
| `OPENROUTER_MODEL_CHAT` | Nadpisanie modelu dla krótkiej rozmowy |
| `OPENROUTER_MODEL_GEAR` | Odpowiedzi o sprzęcie z lokalnymi danymi |
| `OPENROUTER_MODEL_WEB` | Pytania wymagające aktualnego web search |
| `OPENROUTER_MODEL_PERSONAL` | Dopasowanie do profilu użytkownika |
| `OPENROUTER_FALLBACK_MODELS` | Bezpłatne modele/routery awaryjne, używane po limicie lub błędzie providera |

Bot nie odpytuje modeli równolegle. Do jednej próby ustawia limit **512 tokenów wyjścia w zwykłej rozmowie** albo **1200 w poradzie sprzętowej, wyszukiwaniu lub odpowiedzi z profilem**. Po wyczerpaniu limitu nie podwaja budżetu na tym samym modelu. Gemini to najwyżej jedna osobna próba; jeśli jest włączony razem z OpenRouterem, całe żądanie może kosztować więcej niż pojedyncza próba. Przy pytaniach o aktualne informacje bot raz pobiera wyniki DuckDuckGo i używa tego samego kontekstu po zmianie dostawcy. Wysyła wybrane wpisy zamiast całej bazy i ogranicza długość historii. Limity wyjścia nie obejmują tokenów wejścia ani przetwarzania obrazu.

Wiadomości, które bot przetwarza, oraz dołączony do nich kontekst są wysyłane do wybranego providera. Profile i historia są dołączane tylko dla poziomów, które ich wymagają. Zwykła rozmowa nie zapisuje historii w SQLite. Zapisana historia rozmów jest automatycznie usuwana po 30 dniach; `/wyczysc_hist` usuwa ją od razu.

## Komendy

- `/profil` - interaktywna karta profilu z zakładkami sprzętu, celowania, rang i PB
- `/profil_sprzet`, `/profil_celowanie`, `/profil_ranga` - zarządzanie profilem
- `/porownaj` - porównanie profili
- `/pb`, `/usun_pb` - zapisywanie i usuwanie wyników PB; karta profilu ma zakładki i formularz PB
- `/sens` - obliczenia eDPI, cm/360 i przeliczenie czułości
- `/myszy` - wyszukiwanie w lokalnym katalogu myszy
- `/polec_sprzet` - rekomendacja sprzętu
- `/naucz`, `/pamiec`, `/zapomnij` - notatki serwera dla administratorów
- `/wyczysc_hist` - usunięcie historii rozmowy w kanale

Ranga Valorant jest pobierana z ról serwera. Osobiste wiadomości i profile innych osób nie są używane jako preferencje autora; przy pytaniu o sprzęt kanałowe tło jest ograniczane do autora i bezpośredniego adresata odpowiedzi.

## Katalog sprzętu

`mice_seed.csv` zawiera myszy wymienione w bociku. Każdy rekord ma źródło i datę weryfikacji; brakujące pola celowo pozostają puste, jeśli parametr wariantu nie jest potwierdzony. Bot importuje plik do lokalnej bazy SQLite przy starcie.

`mouse_offers_seed.csv` przechowuje datowane migawki ofert sklepów w PLN. `/mouse_search` filtruje cenę wyłącznie na podstawie dostępnej oferty z ostatnich 30 dni. Migawki mogą się zdezaktualizować.

Folder `database/` ma dwa pliki CSV dla każdej kategorii: polecane propozycje oraz `*_avoid.csv` z konkretnymi sytuacjami, w których dany model jest złym wyborem. Podkładki są osobno podzielone na cloth i glass. Wpisy zawierają dane porównawcze, źródło i datę; puste ceny nie oznaczają bieżącej ceny sklepowej. Szczegóły schematu są w [database/README.md](database/README.md).

## Testy

```bash
python -m unittest discover -s tests
```

## Układ projektu

- `bot.py` - aplikacja Discord, komendy i obsługa wiadomości
- `conversation_router.py` - wybór poziomu odpowiedzi i zakresu kontekstu
- `openrouter_provider.py` - opcjonalna integracja z OpenRouter
- `profile_ui.py`, `profile_data.py`, `sens.py`, `sens_cmd.py`, `valorant_roles.py` - profile, PB, obliczenia i rangi
- `db.py`, `products.py`, `hardware_catalog.py`, `schema.sql`, `database/`, `mice_seed.csv`, `mouse_offers_seed.csv` - lokalny katalog peryferiów
- `localization.py` - polskie lokalizacje komend Discorda
