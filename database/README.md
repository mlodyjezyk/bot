# Katalog sprzętu

Każda kategoria ma osobny plik z propozycjami oraz odpowiadający mu plik `_avoid.csv` z sytuacjami, w których danego modelu lepiej nie polecać.

## Pliki

- `mice.csv` / `mice_avoid.csv` — myszy
- `keyboards.csv` / `keyboards_avoid.csv` — klawiatury
- `mousepads_cloth.csv` / `mousepads_cloth_avoid.csv` — podkładki materiałowe
- `mousepads_glass.csv` / `mousepads_glass_avoid.csv` — podkładki szklane
- `microphones.csv` / `microphones_avoid.csv` — mikrofony
- `audio_interfaces.csv` / `audio_interfaces_avoid.csv` — interfejsy audio
- `headphones.csv` / `headphones_avoid.csv` — słuchawki nauszne
- `iems.csv` / `iems_avoid.csv` — słuchawki dokanałowe IEM
- `monitors.csv` / `monitors_avoid.csv` — monitory
- `skates_cloth.csv` / `skates_cloth_avoid.csv` — ślizgacze do podkładek materiałowych
- `skates_glass.csv` / `skates_glass_avoid.csv` — ślizgacze do podkładek szklanych
- `sleeves.csv` / `sleeves_avoid.csv` — rękawy gamingowe
- `grips.csv` / `grips_avoid.csv` — grip tape do myszy
- `shops.csv` / `shops_avoid.csv` — sklepy, marketplace'y i zakupy używane

Zalecenie `NIE KUPUJ: <zastosowanie>` w polu `avoid_when` to mocne odradzenie zakupu do wskazanego celu, nie ogólna ocena produktu. Dodawaj je tylko z konkretnym powodem: potwierdzonym ograniczeniem, powtarzalnym wynikiem testu lub komunikatem producenta. Zwykłe niedopasowanie chwytu, wagi czy ceny zostaje wpisem kontekstowym bez tego oznaczenia.

Przy wyborze do FPS sprawdzaj konkretny wariant: karta producenta potwierdza funkcje i wyposażenie, a niezależny test pozwala ocenić wykonanie, sensor, spójność kliknięć lub smużenie w ruchu. Pomiary jednej sztuki nie są statystyką awaryjności. Dotyczy to tak samo marek chińskich i bardziej znanych. Baza parametrów `/myszy` służy do porównywania specyfikacji, a nie do polecania wszystkich wpisanych modeli. Do modelu językowego trafia krótki wybór z pary CSV, z priorytetem dla nazw wymienionych w pytaniu.

CSV-y mają wspólny nagłówek:

`brand,model,price_band_pln,observed_price_pln,price_checked_on,key_data,recommended_for,avoid_when,comparison_basis,source_url,review_url,verified_on`

Cena i przedział budżetowy pozostają puste, jeśli nie mamy konkretnej, datowanej oferty w PLN. `source_url` prowadzi do specyfikacji producenta, dokumentacji lub podstawowego źródła danych; `review_url` wskazuje niezależny test/porównanie, jeśli je znaleźliśmy. Brak recenzji zostawiamy pusty, zamiast wstawiać niepowiązany link. Bot nie może dopowiadać brakujących parametrów ani cen. Wpisy `avoid` są kontekstowe: opisują wymaganie, przy którym ograniczenia danego produktu przeważają nad jego zaletami. Nie są globalną czarną listą. Klasy ślizgu podkładek i stopek są orientacyjne i zależą też od myszy, siły nacisku, zużycia oraz warunków.

Pełna baza parametrów myszy pozostaje w `../mice_seed.csv`; jej aktualne oferty sklepowe są snapshotami w `../mouse_offers_seed.csv` i po 30 dniach nie są traktowane jako świeże.
