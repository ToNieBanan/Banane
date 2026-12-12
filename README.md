# 🍌 Banane — przeglądarka internetowa

Banane to prawdziwa przeglądarka internetowa na komputer (Windows),
zbudowana na silniku Chromium. Wygląda i działa jak Google, tylko
z bananem i własnym asystentem AI o imieniu **Bananek**.

## Pobieranie

W zakładce **Releases** znajdziesz:

- 💻 **Banane-Setup.exe** — instalator: akceptujesz warunki, wybierasz
  folder, a instalator pobiera przeglądarkę i dodaje **skrót na pulpit**
  (i do menu Start).
- 💻 **Banane.exe** — sama przeglądarka, bez instalacji.

## Co potrafi

- **Strona startowa jak Google** — duży napis **Banane** na grafice
  banana, wyszukiwarka i przyciski **Szukaj** / **Szczęśliwy traf**.
- **Wyszukiwanie jak w Google** — wpisujesz i masz wyniki, a nad nimi
  zakładki: **Wszystkie**, **Grafika**, **Produkty** i
  **✨ Tryb AI (Bananek)**.
- **✨ Tryb AI (Bananek)** — Bananek pisze odpowiedź na to, co wpisałeś
  w wyszukiwarce. Jest też panel czatu z Bananekiem (przycisk
  „✨ Bananek AI” u góry). Bananek odpowiada po polsku: lokalnie
  (proste pytania, matematyka, żarty) oraz przez wyszukiwanie w sieci
  ze streszczeniem wyników i źródłami. Jeśli ustawisz klucz API
  (zmienna `BANANEK_API_KEY` / `OPENAI_API_KEY`), Bananek korzysta
  z modelu AI.
- **Karty** (Ctrl+T nowa, Ctrl+W zamknij, Ctrl+L pasek adresu),
  wstecz / dalej / odśwież, pasek adresu z wyszukiwaniem.
- **Zakładki** (gwiazdka ☆ albo Ctrl+D) i **historia** w menu ☰.
- **Pierwsze kroki** przy pierwszym uruchomieniu: powitanie, wybór
  wyszukiwarki (Google / Bing / DuckDuckGo), motyw jasny/ciemny,
  import zakładek z Chrome / Edge.
- **Motyw jasny i ciemny** 🌙
- **Aktualizacje** ⬇ — Banane sama sprawdza na GitHubie, czy jest
  nowsza wersja. Jak się pojawi (np. v2.0), u góry wyskoczy pasek
  **„Dostępna aktualizacja”** z przyciskiem **Pobierz i zainstaluj**.
  Można też sprawdzić ręcznie: menu ☰ → **Sprawdź aktualizacje**.

## Dla programistów

- `banane.py` — przeglądarka (Python + PySide6 / QtWebEngine)
- `banane_setup.py` — instalator (tkinter)
- `make_logo.py` — generuje logo i ikonę z grafiki banana
- `test_banane.py` — testy logiki
- `.github/workflows/build-exe.yml` — GitHub Actions buduje
  `Banane.exe` i `Banane-Setup.exe` na Windows i publikuje do Releases
  pod tagiem wersji z `banane.py` (np. `v2.0`)

## Jak wydać nową wersję (np. v2.0)

1. W `banane.py` zmień `VERSION = "1.0.0"` na `VERSION = "2.0"`.
2. Wypchnij zmiany na `main` (albo wypchnij tag `v2.0`).
3. GitHub Actions zbuduje `Banane.exe` i `Banane-Setup.exe`
   i opublikuje Release **Banane v2.0**.
4. Stara Banane przy następnym uruchomieniu sama pokaże pasek
   „Dostępna aktualizacja: Banane v2.0” i pozwoli ją pobrać
   i zainstalować. Instalator zawsze pobiera najnowszą wersję
   (`releases/latest/download/Banane.exe`).

Uruchomienie ze źródeł:

```
pip install PySide6
python banane.py
```

## Licencja

© ToNieBanan. Wszelkie prawa zastrzeżone. Pobieranie i używanie
programu jest dozwolone. Bez zgody autora nie wolno kopiować ani
rozpowszechniać kodu i programu, dekompilować plików .exe ani
udostępniać zmienionych wersji. Szczegóły w pliku LICENSE.
