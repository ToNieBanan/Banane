# -*- coding: utf-8 -*-
"""Testy logiki Banane (bez GUI): adresy, wyszukiwanie, Bananek lokalny."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banane  # noqa: E402
import banane_setup  # noqa: E402


def check(name, cond):
    print(("OK  " if cond else "FAIL") + " " + name)
    if not cond:
        raise SystemExit(1)


# adres vs wyszukiwanie
check("domena to adres", banane.looks_like_url("youtube.com"))
check("adres z https", banane.looks_like_url("https://github.com/ToNieBanan"))
check("zapytanie ze spacjami to nie adres",
      not banane.looks_like_url("jak zrobić ciasto"))
url, q = banane.normalize_input("youtube.com")
check("domena dostaje https", url == "https://youtube.com" and q is None)
url, q = banane.normalize_input("minecraft serwer", "google")
check("wyszukiwanie google", "google.com/search" in url and q == "minecraft serwer")
check("grafika google", "tbm=isch" in banane.search_url("banan", "google", "images"))
check("produkty google", "tbm=shop" in banane.search_url("klawiatura", "google", "shopping"))
check("grafika bing", "bing.com/images" in banane.search_url("banan", "bing", "images"))
check("produkty bing", "bing.com/shop" in banane.search_url("mysz", "bing", "shopping"))
check("szczesliwy traf", "btnI" in banane.search_url("banan", "google", "lucky"))

# Bananek lokalny
check("powitanie", "Bananek" in banane.local_answer("cześć"))
check("kim jestes", "Bananek" in banane.local_answer("kim jesteś?"))
check("matematyka", "42" in banane.local_answer("ile to 6*7"))
check("matematyka plus", "15" in banane.local_answer("10+5"))
check("zart", banane.local_answer("opowiedz żart") is not None)
check("godzina", banane.local_answer("która godzina") is not None)
check("pytanie do sieci", banane.local_answer("kto wygrał mundial 2022") is None)
check("bezpieczna matematyka odrzuca kod", banane.safe_math("__import__('os')") is None)

# ustawienia
s = banane.load_settings()
check("domyslna wyszukiwarka", s["engine"] in banane.ENGINES)
check("zakladki domyslne", len(s["bookmarks"]) >= 1)

# instalator
check("url instalatora", banane_setup.EXE_URL.endswith("/Banane.exe"))
check("folder domyslny", banane_setup.default_folder().endswith("Banane"))
check("warunki maja akceptacje", "Akceptuję" in banane_setup.TERMS)

# aktualizacje: porownanie wersji
check("parse v2.0", banane.parse_version("v2.0") == (2, 0))
check("parse Banane v2.0.1", banane.parse_version("Banane v2.0.1") == (2, 0, 1))
check("parse pusta", banane.parse_version("") == ())
check("2.0 nowsza niz 1.0.0", banane.is_newer_version("v2.0", "1.0.0"))
check("1.0 rowna 1.0.0", not banane.is_newer_version("v1.0", "1.0.0"))
check("1.0.1 nowsza niz 1.0", banane.is_newer_version("1.0.1", "1.0"))
check("0.9 starsza niz 1.0", not banane.is_newer_version("v0.9", "1.0"))
check("10.0 nowsza niz 2.0", banane.is_newer_version("v10.0", "2.0"))
check("brak wersji to nie aktualizacja", not banane.is_newer_version("", "1.0"))

# aktualizacje: wybor pliku z Releases
assets = [
    {"name": "Banane.exe", "browser_download_url": "https://x/Banane.exe", "size": 10},
    {"name": "Banane-Setup.exe", "browser_download_url": "https://x/Banane-Setup.exe", "size": 5},
]
check("instalator ma pierwszenstwo",
      banane.pick_update_asset(assets)["name"] == "Banane-Setup.exe")
check("Bananev2.0.exe tez dziala",
      banane.pick_update_asset(
          [{"name": "Bananev2.0.exe", "browser_download_url": "https://x/b.exe"}]
      )["name"] == "Bananev2.0.exe")
check("brak assetow", banane.pick_update_asset([]) is None)

# aktualizacje: parsowanie odpowiedzi GitHub API
rel = banane.parse_release({
    "tag_name": "v2.0", "name": "Banane v2.0",
    "html_url": "https://github.com/ToNieBanan/Banane/releases/tag/v2.0",
    "assets": assets})
check("release wersja", rel["version"] == "2.0")
check("release link instalatora", rel["download_url"].endswith("Banane-Setup.exe"))
check("release bez tagu", banane.parse_release({"tag_name": ""}) is None)
check("api najnowszego wydania", banane.UPDATE_API_URL.endswith(
    "/repos/ToNieBanan/Banane/releases/latest"))
check("instalator pobiera najnowsza wersje",
      "/releases/latest/download/" in banane_setup.EXE_URL)

print("WSZYSTKIE TESTY OK")
