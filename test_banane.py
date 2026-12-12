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

print("WSZYSTKIE TESTY OK")
