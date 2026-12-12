# -*- coding: utf-8 -*-
"""Banane - przegladarka internetowa z trybem AI Bananek.

Prawdziwa przegladarka na silniku Chromium (QtWebEngine):
karty, pasek adresu, wyszukiwanie jak Google (Wszystkie / Grafika /
Produkty / Tryb AI Bananek), zakladki, historia, motyw jasny/ciemny,
pierwsze kroki przy pierwszym uruchomieniu.

Tryb AI Bananek: zakladka w wynikach wyszukiwania + panel czatu.
Jesli ustawiony jest klucz API (zmienna BANANEK_API_KEY / OPENAI_API_KEY
albo w ustawieniach), Bananek odpowiada przez API zgodne z OpenAI.
Bez klucza dziala lokalnie: proste odpowiedzi + wyszukiwanie w sieci
i streszczenie wynikow po polsku.
"""
import ast
import datetime
import html
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import threading
import urllib.parse
import urllib.request

APP_NAME = "Banane"
VERSION = "1.0.0"

# Aktualizacje: najnowsze wydanie z GitHub Releases repozytorium Banane.
GITHUB_REPO = "ToNieBanan/Banane"
UPDATE_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases"

ENGINES = {
    "google": {
        "name": "Google",
        "search": "https://www.google.com/search?q={q}&hl=pl",
        "images": "https://www.google.com/search?q={q}&tbm=isch&hl=pl",
        "shopping": "https://www.google.com/search?q={q}&tbm=shop&hl=pl",
        "lucky": "https://www.google.com/search?q={q}&btnI=1&hl=pl",
    },
    "bing": {
        "name": "Bing",
        "search": "https://www.bing.com/search?q={q}&setlang=pl",
        "images": "https://www.bing.com/images/search?q={q}&setlang=pl",
        "shopping": "https://www.bing.com/shop?q={q}&setlang=pl",
        "lucky": "https://www.bing.com/search?q={q}&setlang=pl",
    },
    "duckduckgo": {
        "name": "DuckDuckGo",
        "search": "https://duckduckgo.com/?q={q}&kl=pl-pl",
        "images": "https://duckduckgo.com/?q={q}&iax=images&ia=images",
        "shopping": "https://duckduckgo.com/?q={q}+kup&ia=web",
        "lucky": "https://duckduckgo.com/?q=!ducky+{q}",
    },
}

DEFAULT_SETTINGS = {
    "engine": "google",
    "theme": "light",
    "first_run_done": False,
    "bookmarks": [
        {"title": "YouTube", "url": "https://www.youtube.com"},
        {"title": "Minecraft", "url": "https://www.minecraft.net/pl-pl"},
        {"title": "GitHub", "url": "https://github.com/ToNieBanan"},
        {"title": "Wikipedia", "url": "https://pl.wikipedia.org"},
    ],
    "history": [],
    "ai_api_key": "",
    "ai_model": "gpt-4o-mini",
    "skipped_update_version": "",
}


def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


def settings_dir():
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    path = os.path.join(base, "Banane")
    os.makedirs(path, exist_ok=True)
    return path


def load_settings():
    path = os.path.join(settings_dir(), "ustawienia.json")
    data = dict(DEFAULT_SETTINGS)
    try:
        with open(path, encoding="utf-8") as f:
            data.update(json.load(f))
    except Exception:
        pass
    return data


def save_settings(data):
    path = os.path.join(settings_dir(), "ustawienia.json")
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def looks_like_url(text):
    text = text.strip()
    if not text or " " in text:
        return False
    if re.match(r"^(https?|file)://", text):
        return True
    if text.startswith("localhost"):
        return True
    return bool(re.match(r"^[\w-]+(\.[\w-]+)+([/?#:].*)?$", text))


def normalize_input(text, engine="google", kind="search"):
    """Tekst z paska adresu -> (url, zapytanie_wyszukiwania_lub_None)."""
    text = (text or "").strip()
    if not text:
        return "", None
    if looks_like_url(text):
        if "://" not in text:
            text = "https://" + text
        return text, None
    eng = ENGINES.get(engine, ENGINES["google"])
    url = eng[kind].format(q=urllib.parse.quote_plus(text))
    return url, text


def search_url(query, engine="google", kind="search"):
    eng = ENGINES.get(engine, ENGINES["google"])
    return eng[kind].format(q=urllib.parse.quote_plus(query))


# ------------------------------------------------------------- aktualizacje

def parse_version(text):
    """'v2.0' / 'Banane v2.0.1' / '2.0' -> (2, 0, 1). Brak liczb -> ()."""
    match = re.search(r"(\d+(?:\.\d+)*)", str(text or ""))
    if not match:
        return ()
    return tuple(int(part) for part in match.group(1).split("."))


def is_newer_version(latest, current=VERSION):
    """Czy wersja latest jest nowsza od current (2.0 > 1.0.0, 1.0 == 1.0.0)."""
    new, old = parse_version(latest), parse_version(current)
    if not new:
        return False
    size = max(len(new), len(old))
    new += (0,) * (size - len(new))
    old += (0,) * (size - len(old))
    return new > old


def pick_update_asset(assets):
    """Wybiera plik do pobrania: najpierw instalator, potem sama przegladarka.

    Obsluguje nazwy Banane-Setup.exe, Banane.exe i Bananev2.0.exe."""
    assets = [a for a in (assets or []) if a.get("browser_download_url")]
    for pattern in (r"setup.*\.exe$", r"^banane.*\.exe$", r"\.exe$"):
        for asset in assets:
            if re.search(pattern, asset.get("name", ""), re.I):
                return asset
    return None


def parse_release(data):
    """Odpowiedz GitHub API -> slownik aktualizacji albo None."""
    if not isinstance(data, dict):
        return None
    tag = data.get("tag_name") or data.get("name") or ""
    version = ".".join(str(p) for p in parse_version(tag))
    if not version:
        return None
    asset = pick_update_asset(data.get("assets"))
    return {
        "version": version,
        "tag": tag,
        "name": data.get("name") or f"Banane v{version}",
        "notes": (data.get("body") or "").strip(),
        "page_url": data.get("html_url") or RELEASES_URL,
        "asset_name": asset.get("name") if asset else "",
        "download_url": asset.get("browser_download_url") if asset else "",
        "size": asset.get("size") or 0 if asset else 0,
    }


def check_for_update(current=VERSION, timeout=10):
    """Sprawdza najnowsze wydanie na GitHubie.

    Zwraca (aktualizacja_lub_None, blad_lub_None). Aktualizacja jest tylko
    wtedy, gdy wydanie jest nowsze od biezacej wersji. Brak internetu nie
    jest bledem krytycznym - zwracamy komunikat po polsku."""
    req = urllib.request.Request(UPDATE_API_URL, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"Banane/{VERSION}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
    except Exception:
        return None, ("Nie udało się sprawdzić aktualizacji. "
                      "Sprawdź połączenie z internetem i spróbuj ponownie.")
    release = parse_release(data)
    if release and is_newer_version(release["version"], current):
        return release, None
    return None, None


def download_update(url, dest, progress=None, timeout=30):
    """Pobiera plik aktualizacji; progress(pobrane_bajty, calosc_bajty)."""
    req = urllib.request.Request(url, headers={
        "User-Agent": f"Banane/{VERSION}"})
    done = 0
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        with open(dest, "wb") as f:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                f.write(chunk)
                done += len(chunk)
                if progress:
                    progress(done, total)
    return dest


# ---------------------------------------------------------------- Bananek AI

JOKES = [
    "Dlaczego banan poszedł do lekarza? Bo źle się obierał! 🍌",
    "Co mówi banan do banana? Trzymaj się skórki, będzie ślisko! 😄",
    "Dlaczego banany nigdy nie są smutne? Bo zawsze mają uśmiech od ucha do ucha! 🍌",
]


def safe_math(expr):
    expr = expr.replace(",", ".").replace("x", "*").replace("×", "*")
    expr = expr.replace(":", "/")
    if not re.fullmatch(r"[0-9+\-*/(). ]+", expr):
        return None
    try:
        tree = ast.parse(expr, mode="eval")

        def ev(node):
            if isinstance(node, ast.Expression):
                return ev(node.body)
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
                return node.value
            if isinstance(node, ast.BinOp):
                a, b = ev(node.left), ev(node.right)
                if isinstance(node.op, ast.Add):
                    return a + b
                if isinstance(node.op, ast.Sub):
                    return a - b
                if isinstance(node.op, ast.Mult):
                    return a * b
                if isinstance(node.op, ast.Div):
                    return a / b
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
                return -ev(node.operand)
            raise ValueError

        result = ev(tree)
        if isinstance(result, float) and result.is_integer():
            result = int(result)
        return result
    except Exception:
        return None


def local_answer(question):
    """Proste lokalne odpowiedzi Bananka. None = trzeba szukac w sieci."""
    q = question.strip().lower()
    if not q:
        return "Napisz coś, a chętnie pomogę! 🍌"
    if re.search(r"\b(cześć|czesc|hej|witaj|dzień dobry|siema)\b", q):
        return "Cześć! Jestem Bananek 🍌 Zapytaj mnie o cokolwiek, a poszukam odpowiedzi."
    if "kim jesteś" in q or "kim jestes" in q or "jak masz na imię" in q:
        return ("Jestem Bananek, asystent AI w przeglądarce Banane 🍌 "
                "Pomagam szukać informacji, streszczam wyniki wyszukiwania i odpowiadam na pytania.")
    if "żart" in q or "zart" in q or "dowcip" in q:
        return random.choice(JOKES)
    if "godzina" in q or "która" in q and "godzin" in q:
        return "Teraz jest " + datetime.datetime.now().strftime("%H:%M") + " 🕐"
    if "dzień" in q and ("dzisiaj" in q or "dziś" in q or "data" in q):
        return "Dzisiaj jest " + datetime.datetime.now().strftime("%d.%m.%Y") + " 📅"
    m = re.search(r"(?:ile to|policz|oblicz)?\s*([0-9][0-9+\-*/(). x×:,]*[0-9)])\s*=?\s*\??$", q)
    if m and any(op in m.group(1) for op in "+-*/x×:"):
        result = safe_math(m.group(1))
        if result is not None:
            return f"{m.group(1).strip()} = {result} 🧮"
    if "dzięk" in q or "dziek" in q:
        return "Nie ma za co! 🍌 Jak coś jeszcze, to pytaj."
    return None


def _fetch_brave(query, limit=5):
    """Pobiera wyniki z Brave Search i zwraca [(tytul, opis, url)]."""
    url = "https://search.brave.com/search?q=" + urllib.parse.quote_plus(query)
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/131.0 Safari/537.36",
        "Accept-Language": "pl-PL,pl;q=0.9"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        page = resp.read().decode("utf-8", "ignore")

    def clean(s):
        s = re.sub(r"<!--.*?-->", "", s, flags=re.S)
        return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()

    results = []
    titles = list(re.finditer(
        r'<div class="title search-snippet-title[^"]*" title="([^"]*)">', page))
    for match in titles:
        before = page[max(0, match.start() - 3000):match.start()]
        cite = re.findall(r'class="snippet-url[^"]*">(.*?)</cite>', before, re.S)
        source = clean(cite[-1]).replace(" ", "") if cite else ""
        if source and not source.startswith("http"):
            source = "https://" + source.split("›")[0]
        after = page[match.end():match.end() + 1800]
        snippet = re.search(r'class="content [^"]*">(.*?)</div>', after, re.S)
        text = clean(snippet.group(1)) if snippet else ""
        title = html.unescape(match.group(1)).strip()
        if title and text:
            results.append((title, text, source))
        if len(results) >= limit:
            break
    return results


def _fetch_bing(query, limit=5):
    """Zapasowe wyniki z Binga."""
    url = ("https://www.bing.com/search?q=" + urllib.parse.quote_plus(query)
           + "&setlang=pl")
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/131.0 Safari/537.36",
        "Accept-Language": "pl-PL,pl;q=0.9"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        page = resp.read().decode("utf-8", "ignore")
    clean = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
    results = []
    for block in re.findall(r'<li class="b_algo".*?</li>', page, re.S):
        link = re.search(r'<h2[^>]*>\s*<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',
                         block, re.S)
        if not link:
            continue
        snippet = re.search(r'<p[^>]*>(.*?)</p>', block, re.S)
        results.append((clean(link.group(2)),
                        clean(snippet.group(1)) if snippet else "",
                        html.unescape(link.group(1))))
        if len(results) >= limit:
            break
    return results


def fetch_search_snippets(query, limit=5):
    """Wyniki wyszukiwania dla Bananka: Brave, a jak nie dziala to Bing."""
    for fetcher in (_fetch_brave, _fetch_bing):
        try:
            results = fetcher(query, limit)
            if results:
                return results
        except Exception:
            continue
    return []


def bananek_answer(question, settings):
    """Odpowiedz Bananka: API jesli jest klucz, inaczej lokalnie + siec."""
    key = (settings.get("ai_api_key") or os.environ.get("BANANEK_API_KEY")
           or os.environ.get("OPENAI_API_KEY") or "")
    if key:
        try:
            body = json.dumps({
                "model": settings.get("ai_model") or "gpt-4o-mini",
                "messages": [
                    {"role": "system", "content":
                     "Jesteś Bananek, miły asystent AI w przeglądarce Banane. "
                     "Odpowiadaj po polsku, krótko i zrozumiale, możesz używać emoji banana."},
                    {"role": "user", "content": question},
                ],
            }).encode("utf-8")
            req = urllib.request.Request(
                "https://api.openai.com/v1/chat/completions", data=body,
                headers={"Content-Type": "application/json",
                         "Authorization": "Bearer " + key})
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.load(resp)
            return data["choices"][0]["message"]["content"].strip()
        except Exception:
            pass  # spadamy do trybu lokalnego
    local = local_answer(question)
    if local:
        return local
    try:
        results = fetch_search_snippets(question)
    except Exception:
        results = []
    if not results:
        return ("Nie udało mi się znaleźć odpowiedzi w sieci 😕 "
                "Spróbuj wpisać zapytanie inaczej albo zobacz zakładkę Wszystkie.")
    lines = [f"Poszukałem dla Ciebie: „{question}” 🍌 Oto najważniejsze informacje:\n"]
    for title, snippet, url in results:
        if snippet:
            lines.append(f"• {snippet}")
    lines.append("\nŹródła:")
    for title, snippet, url in results:
        lines.append(f"🔗 {title}\n{url}")
    return "\n".join(lines)

# ---------------------------------------------------------------------- GUI

try:
    from PySide6.QtCore import Qt, QUrl, QThread, Signal, QSize, QTimer
    from PySide6.QtGui import QAction, QIcon, QPixmap, QKeySequence, QShortcut
    from PySide6.QtWidgets import (
        QApplication, QMainWindow, QWidget, QTabWidget, QVBoxLayout, QHBoxLayout,
        QLineEdit, QPushButton, QLabel, QToolButton, QMenu, QDialog, QComboBox,
        QRadioButton, QButtonGroup, QTextBrowser, QSplitter, QProgressBar,
        QMessageBox, QStackedWidget, QFrame, QListWidget, QListWidgetItem,
    )
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile
    HAS_QT = True
except Exception:  # brak Qt - testy logiki dzialaja bez GUI
    HAS_QT = False


if HAS_QT:

    class AnswerThread(QThread):
        done = Signal(str)

        def __init__(self, question, settings):
            super().__init__()
            self.question = question
            self.settings = settings

        def run(self):
            self.done.emit(bananek_answer(self.question, self.settings))

    class UpdateCheckThread(QThread):
        """Sprawdza aktualizacje w tle, zeby nie blokowac przegladarki."""
        done = Signal(object, object)   # aktualizacja lub None, blad lub None

        def run(self):
            update, error = check_for_update()
            self.done.emit(update, error)

    class UpdateDownloadThread(QThread):
        progress = Signal(int, int)     # pobrane, calosc (bajty)
        done = Signal(str)              # sciezka pobranego pliku
        failed = Signal(str)

        def __init__(self, url, dest):
            super().__init__()
            self.url = url
            self.dest = dest

        def run(self):
            try:
                download_update(self.url, self.dest,
                                progress=lambda d, t: self.progress.emit(d, t))
                self.done.emit(self.dest)
            except Exception:
                self.failed.emit(
                    "Nie udało się pobrać aktualizacji. "
                    "Sprawdź połączenie z internetem i spróbuj ponownie.")

    class StartPage(QWidget):
        """Strona startowa jak Google: logo Banane + wyszukiwarka."""
        searched = Signal(str, str)   # zapytanie, rodzaj (search/lucky/ai)

        def __init__(self, settings):
            super().__init__()
            self.settings = settings
            layout = QVBoxLayout(self)
            layout.setAlignment(Qt.AlignCenter)
            layout.setSpacing(18)

            logo = QLabel()
            pix = QPixmap(resource_path("logo-banane.png"))
            if not pix.isNull():
                logo.setPixmap(pix.scaledToWidth(520, Qt.SmoothTransformation))
            else:
                logo.setText("🍌 Banane")
                logo.setStyleSheet("font-size:64px;font-weight:bold;color:#f5b301;")
            logo.setAlignment(Qt.AlignCenter)
            layout.addWidget(logo)

            self.box = QLineEdit()
            self.box.setPlaceholderText("Szukaj w Banane albo wpisz adres strony")
            self.box.setFixedSize(560, 48)
            self.box.setStyleSheet(
                "QLineEdit{border:1px solid #dfe1e5;border-radius:24px;"
                "padding:0 20px;font-size:16px;background:white;color:#202124;}"
                "QLineEdit:focus{border-color:#f5b301;}")
            self.box.returnPressed.connect(lambda: self._go("search"))
            row = QHBoxLayout()
            row.setAlignment(Qt.AlignCenter)
            row.addWidget(self.box)
            layout.addLayout(row)

            buttons = QHBoxLayout()
            buttons.setAlignment(Qt.AlignCenter)
            buttons.setSpacing(12)
            for label, kind in [("Szukaj", "search"),
                                ("Szczęśliwy traf", "lucky"),
                                ("✨ Tryb AI (Bananek)", "ai")]:
                btn = QPushButton(label)
                btn.setFixedHeight(40)
                btn.setStyleSheet(
                    "QPushButton{background:#f8f9fa;border:1px solid #f8f9fa;"
                    "border-radius:6px;padding:0 18px;font-size:14px;color:#3c4043;}"
                    "QPushButton:hover{border-color:#dadce0;}")
                btn.clicked.connect(lambda _=False, k=kind: self._go(k))
                buttons.addWidget(btn)
            layout.addLayout(buttons)

            hint = QLabel("Banane 🍌  •  wyszukiwanie, grafika, produkty i Tryb AI Bananek")
            hint.setAlignment(Qt.AlignCenter)
            hint.setStyleSheet("color:#80868b;font-size:13px;")
            layout.addWidget(hint)

        def _go(self, kind):
            text = self.box.text().strip()
            if text:
                self.searched.emit(text, kind)

    class BananekPanel(QWidget):
        """Panel czatu z Bananekiem (Tryb AI)."""
        open_url = Signal(str)

        def __init__(self, settings):
            super().__init__()
            self.settings = settings
            self.thread = None
            layout = QVBoxLayout(self)
            title = QLabel("🍌 Bananek AI")
            title.setStyleSheet("font-size:20px;font-weight:bold;color:#b8860b;")
            layout.addWidget(title)
            sub = QLabel("Zapytaj mnie o cokolwiek — odpowiem po polsku.")
            sub.setStyleSheet("color:#80868b;")
            layout.addWidget(sub)
            self.chat = QTextBrowser()
            self.chat.setOpenExternalLinks(False)
            self.chat.anchorClicked.connect(lambda u: self.open_url.emit(u.toString()))
            layout.addWidget(self.chat, 1)
            row = QHBoxLayout()
            self.input = QLineEdit()
            self.input.setPlaceholderText("Napisz do Bananka…")
            self.input.returnPressed.connect(self.send)
            row.addWidget(self.input, 1)
            btn = QPushButton("Wyślij")
            btn.clicked.connect(self.send)
            row.addWidget(btn)
            layout.addLayout(row)
            self._add("Bananek", "Cześć! Jestem Bananek 🍌 W czym mogę pomóc?")

        def _add(self, who, text):
            safe = html.escape(text).replace("\n", "<br>")
            safe = re.sub(r"(https?://[^\s<]+)",
                          r'<a href="\1">\1</a>', safe)
            color = "#b8860b" if who == "Bananek" else "#1a73e8"
            self.chat.append(f'<p><b style="color:{color}">{who}:</b><br>{safe}</p>')
            bar = self.chat.verticalScrollBar()
            bar.setValue(bar.maximum())

        def ask(self, question):
            self.input.setText(question)
            self.send()

        def send(self):
            question = self.input.text().strip()
            if not question:
                return
            self.input.clear()
            self._add("Ty", question)
            self._add("Bananek", "Myślę… 🍌")
            self.thread = AnswerThread(question, self.settings)
            self.thread.done.connect(lambda ans: self._add("Bananek", ans))
            self.thread.start()

    class BrowserTab(QWidget):
        """Jedna karta: strona startowa / web / Tryb AI."""
        title_changed = Signal(str)
        url_changed = Signal(str)

        def __init__(self, settings, profile):
            super().__init__()
            self.settings = settings
            self.query = None          # zapytanie wyszukiwania tej karty
            self.kind = "search"
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)

            # Pasek zakladek wynikow jak w Google
            self.search_bar = QWidget()
            srow = QHBoxLayout(self.search_bar)
            srow.setContentsMargins(16, 6, 16, 6)
            self.search_buttons = {}
            for label, kind in [("Wszystkie", "search"), ("Grafika", "images"),
                                ("Produkty", "shopping"),
                                ("✨ Tryb AI (Bananek)", "ai")]:
                btn = QPushButton(label)
                btn.setCheckable(True)
                btn.setStyleSheet(
                    "QPushButton{border:none;background:transparent;padding:6px 10px;"
                    "font-size:14px;color:#5f6368;}"
                    "QPushButton:checked{color:#b8860b;font-weight:bold;"
                    "border-bottom:3px solid #f5b301;}"
                    "QPushButton:hover{color:#202124;}")
                btn.clicked.connect(lambda _=False, k=kind: self.show_kind(k))
                self.search_buttons[kind] = btn
                srow.addWidget(btn)
            srow.addStretch(1)
            self.search_bar.setVisible(False)
            layout.addWidget(self.search_bar)

            self.stack = QStackedWidget()
            self.start = StartPage(settings)
            self.start.searched.connect(self.on_start_search)
            self.web = QWebEngineView()
            self.web.setPage(QWebEnginePage(profile, self.web))
            self.ai = BananekPanel(settings)
            self.stack.addWidget(self.start)
            self.stack.addWidget(self.web)
            self.stack.addWidget(self.ai)
            layout.addWidget(self.stack, 1)

            self.web.titleChanged.connect(self.title_changed.emit)
            self.web.urlChanged.connect(lambda u: self.url_changed.emit(u.toString()))
            self.ai.open_url.connect(lambda u: self.load_url(u))

        def on_start_search(self, text, kind):
            if kind == "ai":
                self.query = text
                self.show_kind("ai")
                self.ai.ask(text)
            elif kind == "lucky":
                url, q = normalize_input(text, self.settings["engine"], "lucky")
                self.query = q
                self.load_url(url)
            else:
                url, q = normalize_input(text, self.settings["engine"], "search")
                self.query = q
                self.load_url(url)
            self._refresh_bar()

        def show_kind(self, kind):
            self.kind = kind
            if kind == "ai":
                self.stack.setCurrentWidget(self.ai)
                self.title_changed.emit("Tryb AI (Bananek)")
                if self.query:
                    self.ai.ask(self.query)
            else:
                self.stack.setCurrentWidget(self.web)
                if self.query:
                    self.web.setUrl(QUrl(search_url(
                        self.query, self.settings["engine"], kind)))
            self._refresh_bar()

        def _refresh_bar(self):
            self.search_bar.setVisible(bool(self.query))
            for kind, btn in self.search_buttons.items():
                btn.setChecked(kind == self.kind)

        def load_url(self, url):
            self.stack.setCurrentWidget(self.web)
            self.kind = "search"
            self.web.setUrl(QUrl(url))
            self._refresh_bar()

        def navigate(self, text):
            url, q = normalize_input(text, self.settings["engine"], "search")
            self.query = q
            self.load_url(url)

        def go_home(self):
            self.query = None
            self.stack.setCurrentWidget(self.start)
            self.title_changed.emit("Banane")
            self.url_changed.emit("")
            self._refresh_bar()

        def current_url(self):
            if self.stack.currentWidget() is self.web:
                return self.web.url().toString()
            return ""

    class FirstRunWizard(QDialog):
        """Pierwsze kroki przy pierwszym uruchomieniu."""
        def __init__(self, settings, parent=None):
            super().__init__(parent)
            self.settings = settings
            self.setWindowTitle("Banane — pierwsze kroki 🍌")
            self.setFixedSize(560, 460)
            self.step = 0
            layout = QVBoxLayout(self)
            self.pages = QStackedWidget()
            layout.addWidget(self.pages, 1)

            # 1 powitanie
            p1 = QWidget(); l1 = QVBoxLayout(p1)
            logo = QLabel(); pix = QPixmap(resource_path("logo-banane.png"))
            if not pix.isNull():
                logo.setPixmap(pix.scaledToWidth(380, Qt.SmoothTransformation))
            logo.setAlignment(Qt.AlignCenter); l1.addWidget(logo)
            t = QLabel("Witaj w przeglądarce Banane! 🍌\n"
                       "Szukaj jak w Google, oglądaj grafikę i produkty,\n"
                       "a w Trybie AI pomoże Ci Bananek.")
            t.setAlignment(Qt.AlignCenter); l1.addWidget(t)
            self.pages.addWidget(p1)

            # 2 wyszukiwarka
            p2 = QWidget(); l2 = QVBoxLayout(p2)
            l2.addWidget(QLabel("<b>Wybierz wyszukiwarkę</b>"))
            self.engine_group = QButtonGroup(self)
            for key, eng in ENGINES.items():
                rb = QRadioButton(eng["name"])
                rb.setChecked(settings["engine"] == key)
                self.engine_group.addButton(rb)
                rb.toggled.connect(lambda on, k=key: on and settings.update(engine=k))
                l2.addWidget(rb)
            l2.addStretch(1)
            self.pages.addWidget(p2)

            # 3 motyw
            p3 = QWidget(); l3 = QVBoxLayout(p3)
            l3.addWidget(QLabel("<b>Wybierz motyw</b>"))
            self.theme_group = QButtonGroup(self)
            for key, label in [("light", "☀️ Jasny"), ("dark", "🌙 Ciemny")]:
                rb = QRadioButton(label)
                rb.setChecked(settings["theme"] == key)
                self.theme_group.addButton(rb)
                rb.toggled.connect(lambda on, k=key: on and settings.update(theme=k))
                l3.addWidget(rb)
            l3.addStretch(1)
            self.pages.addWidget(p3)

            # 4 zakladki
            p4 = QWidget(); l4 = QVBoxLayout(p4)
            l4.addWidget(QLabel("<b>Zakładki</b>"))
            info = QLabel("Możesz zaimportować zakładki z Chrome / Edge / Firefox.\n"
                          "Kliknij przycisk, a Banane poszuka ich na tym komputerze.\n"
                          "Możesz też pominąć ten krok.")
            info.setWordWrap(True); l4.addWidget(info)
            self.import_label = QLabel("")
            btn = QPushButton("Importuj zakładki")
            btn.clicked.connect(self.do_import)
            l4.addWidget(btn); l4.addWidget(self.import_label)
            l4.addStretch(1)
            self.pages.addWidget(p4)

            # 5 gotowe
            p5 = QWidget(); l5 = QVBoxLayout(p5)
            done = QLabel("🎉 Gotowe!\n\nWpisz coś w wyszukiwarce, a w wynikach znajdziesz\n"
                          "zakładki Grafika, Produkty i ✨ Tryb AI (Bananek).")
            done.setAlignment(Qt.AlignCenter); l5.addWidget(done)
            self.pages.addWidget(p5)

            row = QHBoxLayout()
            self.back_btn = QPushButton("Wstecz")
            self.back_btn.clicked.connect(lambda: self.go(-1))
            self.next_btn = QPushButton("Dalej")
            self.next_btn.clicked.connect(lambda: self.go(1))
            row.addWidget(self.back_btn); row.addStretch(1); row.addWidget(self.next_btn)
            layout.addLayout(row)
            self.go(0)

        def go(self, delta):
            self.step = max(0, min(self.pages.count() - 1, self.step + delta))
            self.pages.setCurrentIndex(self.step)
            self.back_btn.setEnabled(self.step > 0)
            self.next_btn.setText("Zaczynamy! 🍌" if self.step == self.pages.count() - 1
                                  else "Dalej")
            if delta > 0 and self.step == self.pages.count() - 1 and \
                    getattr(self, "_finished_click", False):
                self.accept()
            self._finished_click = self.step == self.pages.count() - 1

        def do_import(self):
            found = import_bookmarks()
            if found:
                existing = {b["url"] for b in self.settings["bookmarks"]}
                added = [b for b in found if b["url"] not in existing]
                self.settings["bookmarks"].extend(added)
                self.import_label.setText(f"Zaimportowano {len(added)} zakładek ✅")
            else:
                self.import_label.setText("Nie znaleziono zakładek na tym komputerze.")

    def import_bookmarks():
        """Szuka zakladek Chrome/Edge (plik Bookmarks JSON)."""
        candidates = []
        home = os.path.expanduser("~")
        for rel in [r"AppData\Local\Google\Chrome\User Data\Default\Bookmarks",
                    r"AppData\Local\Microsoft\Edge\User Data\Default\Bookmarks",
                    ".config/google-chrome/Default/Bookmarks",
                    ".config/chromium/Default/Bookmarks"]:
            candidates.append(os.path.join(home, rel))
        results = []

        def walk(node):
            if isinstance(node, dict):
                if node.get("type") == "url" and node.get("url", "").startswith("http"):
                    results.append({"title": node.get("name") or node["url"],
                                    "url": node["url"]})
                for v in node.values():
                    walk(v)
            elif isinstance(node, list):
                for v in node:
                    walk(v)

        for path in candidates:
            try:
                with open(path, encoding="utf-8") as f:
                    walk(json.load(f))
                if results:
                    break
            except Exception:
                continue
        return results[:100]

    class MainWindow(QMainWindow):
        def __init__(self):
            super().__init__()
            self.settings = load_settings()
            self.setWindowTitle("Banane 🍌")
            self.resize(1280, 800)
            icon = QIcon(resource_path("icon.png"))
            if not icon.isNull():
                self.setWindowIcon(icon)
            self.profile = QWebEngineProfile("Banane", self)
            self.profile.setHttpUserAgent(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0 Safari/537.36 Banane/1.0")

            central = QWidget()
            layout = QVBoxLayout(central)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.setSpacing(0)

            nav = QHBoxLayout()
            nav.setContentsMargins(8, 6, 8, 6)
            self.back_btn = self._nav_btn("←", "Wstecz")
            self.fwd_btn = self._nav_btn("→", "Dalej")
            self.reload_btn = self._nav_btn("⟳", "Odśwież")
            self.home_btn = self._nav_btn("🏠", "Strona startowa")
            for b in (self.back_btn, self.fwd_btn, self.reload_btn, self.home_btn):
                nav.addWidget(b)
            self.address = QLineEdit()
            self.address.setPlaceholderText("Szukaj w Banane albo wpisz adres strony")
            self.address.setStyleSheet(
                "QLineEdit{border:1px solid #dfe1e5;border-radius:18px;"
                "padding:7px 16px;font-size:14px;}")
            self.address.returnPressed.connect(self.navigate)
            nav.addWidget(self.address, 1)
            self.star_btn = self._nav_btn("☆", "Dodaj do zakładek")
            nav.addWidget(self.star_btn)
            self.ai_btn = QPushButton("✨ Bananek AI")
            self.ai_btn.setStyleSheet(
                "QPushButton{background:#fff3cd;border:1px solid #f5b301;"
                "border-radius:16px;padding:6px 14px;font-weight:bold;color:#7a5b00;}")
            self.ai_btn.clicked.connect(self.open_ai)
            nav.addWidget(self.ai_btn)
            self.menu_btn = self._nav_btn("☰", "Menu")
            nav.addWidget(self.menu_btn)
            layout.addLayout(nav)

            # Pasek "Dostepna aktualizacja" (pokazuje sie po sprawdzeniu GitHuba)
            self.update_bar = QWidget()
            self.update_bar.setStyleSheet(
                "QWidget{background:#fff3cd;border-bottom:1px solid #f5b301;}")
            urow = QHBoxLayout(self.update_bar)
            urow.setContentsMargins(14, 7, 14, 7)
            self.update_label = QLabel("")
            self.update_label.setStyleSheet(
                "color:#7a5b00;font-weight:bold;background:transparent;")
            urow.addWidget(self.update_label)
            self.update_progress = QProgressBar()
            self.update_progress.setFixedWidth(180)
            self.update_progress.setVisible(False)
            urow.addWidget(self.update_progress)
            urow.addStretch(1)
            self.update_btn = QPushButton("⬇ Pobierz i zainstaluj")
            self.update_btn.setStyleSheet(
                "QPushButton{background:#f5b301;border:none;border-radius:14px;"
                "padding:6px 16px;font-weight:bold;color:#202124;}")
            self.update_btn.clicked.connect(self.download_and_install_update)
            urow.addWidget(self.update_btn)
            self.update_later_btn = QPushButton("Później")
            self.update_later_btn.setStyleSheet(
                "QPushButton{background:transparent;border:none;"
                "padding:6px 10px;color:#7a5b00;}")
            self.update_later_btn.clicked.connect(self.dismiss_update)
            urow.addWidget(self.update_later_btn)
            self.update_bar.setVisible(False)
            layout.addWidget(self.update_bar)
            self.pending_update = None
            self.update_check_thread = None
            self.update_download_thread = None

            self.bookmarks_bar = QHBoxLayout()
            self.bookmarks_bar.setContentsMargins(10, 2, 10, 4)
            layout.addLayout(self.bookmarks_bar)
            self.refresh_bookmarks()

            self.tabs = QTabWidget()
            self.tabs.setTabsClosable(True)
            self.tabs.setMovable(True)
            self.tabs.tabCloseRequested.connect(self.close_tab)
            self.tabs.currentChanged.connect(self.on_tab_changed)
            plus = QToolButton()
            plus.setText("+")
            plus.setToolTip("Nowa karta (Ctrl+T)")
            plus.clicked.connect(lambda: self.new_tab())
            self.tabs.setCornerWidget(plus, Qt.TopRightCorner)
            layout.addWidget(self.tabs, 1)

            self.progress = QProgressBar()
            self.progress.setFixedHeight(3)
            self.progress.setTextVisible(False)
            layout.addWidget(self.progress)
            self.setCentralWidget(central)

            self.back_btn.clicked.connect(lambda: self.current().web.back())
            self.fwd_btn.clicked.connect(lambda: self.current().web.forward())
            self.reload_btn.clicked.connect(lambda: self.current().web.reload())
            self.home_btn.clicked.connect(lambda: self.current().go_home())
            self.star_btn.clicked.connect(self.toggle_bookmark)
            self.menu_btn.clicked.connect(self.show_menu)
            QShortcut(QKeySequence("Ctrl+T"), self, lambda: self.new_tab())
            QShortcut(QKeySequence("Ctrl+W"), self,
                      lambda: self.close_tab(self.tabs.currentIndex()))
            QShortcut(QKeySequence("Ctrl+L"), self,
                      lambda: (self.address.setFocus(), self.address.selectAll()))
            QShortcut(QKeySequence("Ctrl+D"), self, self.toggle_bookmark)

            self.apply_theme()
            self.new_tab()
            if not self.settings.get("first_run_done"):
                wizard = FirstRunWizard(self.settings, self)
                wizard.exec()
                self.settings["first_run_done"] = True
                save_settings(self.settings)
                self.apply_theme()
                self.refresh_bookmarks()
            # Ciche sprawdzenie aktualizacji kilka sekund po starcie
            QTimer.singleShot(3000, lambda: self.check_updates(manual=False))

        # ------------------------------------------------------ aktualizacje
        def check_updates(self, manual=True):
            if self.update_check_thread and self.update_check_thread.isRunning():
                return
            if manual:
                self.update_label.setText("Sprawdzam aktualizacje… 🍌")
                self.update_btn.setVisible(False)
                self.update_later_btn.setVisible(False)
                self.update_bar.setVisible(True)
            self.update_check_thread = UpdateCheckThread()
            self.update_check_thread.done.connect(
                lambda upd, err: self.on_update_checked(upd, err, manual))
            self.update_check_thread.start()

        def on_update_checked(self, update, error, manual):
            if update and (manual or update["version"] !=
                           self.settings.get("skipped_update_version")):
                self.pending_update = update
                self.update_label.setText(
                    f"🍌 Dostępna aktualizacja: Banane v{update['version']} "
                    f"(masz v{VERSION})")
                self.update_btn.setVisible(True)
                self.update_later_btn.setVisible(True)
                self.update_progress.setVisible(False)
                self.update_bar.setVisible(True)
            elif manual:
                self.update_bar.setVisible(False)
                QMessageBox.information(
                    self, "Aktualizacje Banane",
                    error or f"Masz najnowszą wersję Banane v{VERSION} 🍌")
            # przy cichym sprawdzeniu brak internetu niczym nie przeszkadza

        def dismiss_update(self):
            if self.pending_update:
                self.settings["skipped_update_version"] = \
                    self.pending_update["version"]
                save_settings(self.settings)
            self.update_bar.setVisible(False)

        def download_and_install_update(self):
            update = self.pending_update
            if not update:
                return
            if not update["download_url"]:
                self.new_tab(update["page_url"])
                return
            name = update["asset_name"] or "Banane-Setup.exe"
            dest = os.path.join(tempfile.gettempdir(), name)
            self.update_btn.setEnabled(False)
            self.update_later_btn.setEnabled(False)
            self.update_progress.setVisible(True)
            self.update_progress.setValue(0)
            self.update_label.setText(
                f"Pobieram Banane v{update['version']}… 🍌")
            self.update_download_thread = UpdateDownloadThread(
                update["download_url"], dest)
            self.update_download_thread.progress.connect(
                self.on_update_progress)
            self.update_download_thread.done.connect(
                self.on_update_downloaded)
            self.update_download_thread.failed.connect(
                self.on_update_failed)
            self.update_download_thread.start()

        def on_update_progress(self, done, total):
            if total:
                self.update_progress.setMaximum(100)
                self.update_progress.setValue(int(done * 100 / total))
                self.update_label.setText(
                    f"Pobieram aktualizację… {done // 1048576} / "
                    f"{total // 1048576} MB 🍌")
            else:
                self.update_progress.setMaximum(0)  # nieznany rozmiar

        def on_update_downloaded(self, path):
            self.update_progress.setMaximum(100)
            self.update_progress.setValue(100)
            answer = QMessageBox.question(
                self, "Aktualizacja Banane",
                "Aktualizacja pobrana 🍌\n"
                "Uruchomić instalator teraz? Banane zostanie zamknięta, "
                "żeby instalator mógł podmienić pliki.")
            if answer != QMessageBox.Yes:
                self.update_label.setText(
                    f"Instalator pobrany: {path}")
                self.update_btn.setEnabled(True)
                self.update_later_btn.setEnabled(True)
                return
            try:
                if sys.platform.startswith("win"):
                    os.startfile(path)  # noqa: S606 - instalator z GitHuba
                else:
                    subprocess.Popen([path])
            except Exception:
                QMessageBox.warning(
                    self, "Aktualizacja Banane",
                    f"Nie udało się uruchomić instalatora.\n"
                    f"Znajdziesz go tutaj:\n{path}")
                return
            QApplication.quit()

        def on_update_failed(self, message):
            self.update_progress.setVisible(False)
            self.update_btn.setEnabled(True)
            self.update_later_btn.setEnabled(True)
            self.update_label.setText("🍌 " + message)

        def _nav_btn(self, text, tip):
            btn = QToolButton()
            btn.setText(text)
            btn.setToolTip(tip)
            btn.setStyleSheet("QToolButton{font-size:16px;padding:4px 8px;border:none;}")
            return btn

        def current(self):
            return self.tabs.currentWidget()

        def new_tab(self, url=None):
            tab = BrowserTab(self.settings, self.profile)
            idx = self.tabs.addTab(tab, "Banane")
            self.tabs.setCurrentIndex(idx)
            tab.title_changed.connect(
                lambda t, tab=tab: self.tabs.setTabText(
                    self.tabs.indexOf(tab), (t or "Banane")[:28]))
            tab.url_changed.connect(lambda u, tab=tab: self.on_url(tab, u))
            tab.web.loadProgress.connect(self.progress.setValue)
            tab.web.loadFinished.connect(lambda _ok: self.progress.setValue(0))
            if url:
                tab.navigate(url)
            return tab

        def close_tab(self, idx):
            if self.tabs.count() <= 1:
                self.current().go_home()
                return
            widget = self.tabs.widget(idx)
            self.tabs.removeTab(idx)
            widget.deleteLater()

        def on_tab_changed(self, _idx):
            tab = self.current()
            if tab:
                self.address.setText(tab.current_url())

        def on_url(self, tab, url):
            if tab is self.current():
                self.address.setText(url)
            if url.startswith("http"):
                hist = self.settings["history"]
                hist.append({"url": url, "title": self.tabs.tabText(
                    self.tabs.indexOf(tab)), "time": datetime.datetime.now().isoformat()})
                self.settings["history"] = hist[-300:]
                save_settings(self.settings)

        def navigate(self):
            self.current().navigate(self.address.text())

        def open_ai(self):
            tab = self.current()
            query = tab.query or self.address.text().strip()
            tab.query = query or None
            tab.show_kind("ai")
            if query:
                tab.ai.ask(query)

        def refresh_bookmarks(self):
            while self.bookmarks_bar.count():
                item = self.bookmarks_bar.takeAt(0)
                if item.widget():
                    item.widget().deleteLater()
            for bm in self.settings["bookmarks"][:14]:
                btn = QPushButton("🍌 " + bm["title"][:22])
                btn.setStyleSheet(
                    "QPushButton{border:none;background:transparent;"
                    "padding:3px 8px;font-size:13px;}"
                    "QPushButton:hover{background:#f1f3f4;border-radius:10px;}")
                btn.clicked.connect(lambda _=False, u=bm["url"]: self.new_tab(u))
                self.bookmarks_bar.addWidget(btn)
            self.bookmarks_bar.addStretch(1)

        def toggle_bookmark(self):
            tab = self.current()
            url = tab.current_url()
            if not url:
                return
            bookmarks = self.settings["bookmarks"]
            for bm in list(bookmarks):
                if bm["url"] == url:
                    bookmarks.remove(bm)
                    break
            else:
                bookmarks.append({"title": self.tabs.tabText(
                    self.tabs.currentIndex()) or url, "url": url})
            save_settings(self.settings)
            self.refresh_bookmarks()

        def show_menu(self):
            menu = QMenu(self)
            menu.addAction("Nowa karta", lambda: self.new_tab())
            menu.addAction("✨ Tryb AI (Bananek)", self.open_ai)
            hist_menu = menu.addMenu("Historia")
            for entry in reversed(self.settings["history"][-15:]):
                hist_menu.addAction(entry.get("title") or entry["url"],
                                    lambda _=False, u=entry["url"]: self.new_tab(u))
            engine_menu = menu.addMenu("Wyszukiwarka")
            for key, eng in ENGINES.items():
                act = engine_menu.addAction(eng["name"])
                act.setCheckable(True)
                act.setChecked(self.settings["engine"] == key)
                act.triggered.connect(
                    lambda _=False, k=key: self.set_engine(k))
            theme_act = menu.addAction("🌙 Motyw ciemny")
            theme_act.setCheckable(True)
            theme_act.setChecked(self.settings["theme"] == "dark")
            theme_act.triggered.connect(self.toggle_theme)
            menu.addAction("Pierwsze kroki…", self.run_wizard)
            menu.addAction("⬇ Sprawdź aktualizacje",
                           lambda: self.check_updates(manual=True))
            menu.addSeparator()
            menu.addAction(f"O programie Banane {VERSION}",
                           lambda: QMessageBox.information(
                               self, "Banane",
                               "Banane 🍌 przeglądarka z Trybem AI Bananek.\n"
                               "© ToNieBanan"))
            menu.exec(self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft()))

        def set_engine(self, key):
            self.settings["engine"] = key
            save_settings(self.settings)

        def toggle_theme(self):
            self.settings["theme"] = ("dark" if self.settings["theme"] == "light"
                                      else "light")
            save_settings(self.settings)
            self.apply_theme()

        def run_wizard(self):
            FirstRunWizard(self.settings, self).exec()
            save_settings(self.settings)
            self.apply_theme()
            self.refresh_bookmarks()

        def apply_theme(self):
            if self.settings["theme"] == "dark":
                self.setStyleSheet(
                    "QMainWindow,QWidget{background:#202124;color:#e8eaed;}"
                    "QLineEdit{background:#303134;color:#e8eaed;border-color:#5f6368;}"
                    "QTabWidget::pane{border:none;}"
                    "QTabBar::tab{background:#303134;color:#e8eaed;padding:7px 14px;}"
                    "QTabBar::tab:selected{background:#3c4043;}")
            else:
                self.setStyleSheet(
                    "QMainWindow,QWidget{background:#ffffff;color:#202124;}"
                    "QTabWidget::pane{border:none;}"
                    "QTabBar::tab{background:#f1f3f4;padding:7px 14px;}"
                    "QTabBar::tab:selected{background:#ffffff;"
                    "border-bottom:3px solid #f5b301;}")


def main():
    if not HAS_QT:
        print("Banane potrzebuje PySide6: pip install PySide6")
        return 1
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
