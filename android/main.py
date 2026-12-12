"""Banane APK - przegladarka na telefon z Trybem AI Bananek i aktualizacjami.

Strony otwiera prawdziwy Android WebView (pyjnius). Na komputerze (testy)
strony otwieraja sie w domyslnej przegladarce, a reszta UI dziala tak samo.
Aktualizacje: sprawdza GitHub Releases repo ToNieBanan/Banane; jak jest
nowsza wersja z plikiem Banane.apk, pokazuje pasek "Dostepna aktualizacja"
i pobiera APK przez DownloadManager (powiadomienie -> instalacja).
"""
import ast
import datetime
import html
import json
import os
import random
import re
import threading
import urllib.parse
import urllib.request
import webbrowser

from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

VERSION = "1.0"
UPDATE_API_URL = "https://api.github.com/repos/ToNieBanan/Banane/releases/latest"
RELEASES_URL = "https://github.com/ToNieBanan/Banane/releases"
IS_ANDROID = False
try:
    from android.runnable import run_on_ui_thread  # noqa
    IS_ANDROID = True
except Exception:
    def run_on_ui_thread(fn):
        return fn

ENGINES = {
    "search": "https://www.google.com/search?q={q}",
    "images": "https://www.google.com/search?tbm=isch&q={q}",
    "shopping": "https://www.google.com/search?tbm=shop&q={q}",
}
YELLOW = (1, 0.85, 0.1, 1)
DARK = (0.15, 0.12, 0.02, 1)


# --------------------------------------------------------------- logika

def looks_like_url(text):
    text = text.strip()
    if not text or " " in text:
        return False
    if re.match(r"^https?://", text):
        return True
    return bool(re.match(r"^[\w-]+(\.[\w-]+)+([/?#:].*)?$", text))


def normalize_input(text, kind="search"):
    """Tekst z paska -> (url, zapytanie_lub_None)."""
    text = (text or "").strip()
    if not text:
        return "", None
    if looks_like_url(text):
        return (text if "://" in text else "https://" + text), None
    return ENGINES[kind].format(q=urllib.parse.quote_plus(text)), text


def parse_version(text):
    m = re.search(r"(\d+(?:\.\d+)*)", str(text or ""))
    return tuple(int(p) for p in m.group(1).split(".")) if m else ()


def is_newer_version(latest, current=VERSION):
    new, old = parse_version(latest), parse_version(current)
    if not new:
        return False
    size = max(len(new), len(old))
    return new + (0,) * (size - len(new)) > old + (0,) * (size - len(old))


def pick_apk_asset(assets):
    for asset in assets or []:
        if (asset.get("name", "").lower().endswith(".apk")
                and asset.get("browser_download_url")):
            return asset
    return None


def parse_release(data):
    if not isinstance(data, dict):
        return None
    tag = data.get("tag_name") or data.get("name") or ""
    version = ".".join(str(p) for p in parse_version(tag))
    if not version:
        return None
    asset = pick_apk_asset(data.get("assets"))
    return {"version": version, "tag": tag,
            "page_url": data.get("html_url") or RELEASES_URL,
            "asset_name": asset.get("name") if asset else "",
            "download_url": asset.get("browser_download_url") if asset else ""}


def check_for_update(current=VERSION, timeout=10):
    """(aktualizacja_lub_None, blad_lub_None). Aktualizacja tylko, gdy
    wydanie jest nowsze i ma plik .apk do pobrania."""
    req = urllib.request.Request(UPDATE_API_URL, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"Banane/{VERSION} (Android)"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.load(resp)
    except Exception:
        return None, "Nie udało się sprawdzić aktualizacji. Sprawdź internet."
    release = parse_release(data)
    if release and release["download_url"] and \
            is_newer_version(release["version"], current):
        return release, None
    return None, None


# --------------------------------------------------------------- Bananek

JOKES = [
    "Dlaczego banan poszedł do lekarza? Bo źle się obierał! 🍌",
    "Co mówi banan do banana? Trzymaj się skórki, będzie ślisko! 😄",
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
            if isinstance(node, ast.Constant) and isinstance(
                    node.value, (int, float)):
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
    q = question.strip().lower()
    if not q:
        return "Napisz coś, a chętnie pomogę! 🍌"
    if re.search(r"\b(cześć|czesc|hej|witaj|siema)\b", q):
        return "Cześć! Jestem Bananek 🍌 Zapytaj mnie o cokolwiek."
    if "kim jesteś" in q or "kim jestes" in q:
        return ("Jestem Bananek, asystent AI w przeglądarce Banane 🍌 "
                "Pomagam szukać informacji i streszczam wyniki.")
    if "żart" in q or "zart" in q or "dowcip" in q:
        return random.choice(JOKES)
    if "godzina" in q or ("która" in q and "godzin" in q):
        return "Teraz jest " + datetime.datetime.now().strftime("%H:%M") + " 🕐"
    m = re.search(r"([0-9][0-9+\-*/(). x×:,]*[0-9)])\s*=?\s*\??$", q)
    if m and any(op in m.group(1) for op in "+-*/x×:"):
        result = safe_math(m.group(1))
        if result is not None:
            return f"{m.group(1).strip()} = {result} 🧮"
    if "dzięk" in q or "dziek" in q:
        return "Nie ma za co! 🍌"
    return None


def _fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36",
        "Accept-Language": "pl-PL,pl;q=0.9"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.read().decode("utf-8", "ignore")


def fetch_snippets(query, limit=5):
    clean = lambda s: html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
    try:
        page = _fetch("https://search.brave.com/search?q="
                      + urllib.parse.quote_plus(query))
        results = []
        for match in re.finditer(
                r'<div class="title search-snippet-title[^"]*" '
                r'title="([^"]*)">', page):
            after = page[match.end():match.end() + 1800]
            snippet = re.search(r'class="content [^"]*">(.*?)</div>',
                                after, re.S)
            text = clean(snippet.group(1)) if snippet else ""
            if text:
                results.append((html.unescape(match.group(1)).strip(), text))
            if len(results) >= limit:
                break
        if results:
            return results
    except Exception:
        pass
    try:
        page = _fetch("https://www.bing.com/search?q="
                      + urllib.parse.quote_plus(query) + "&setlang=pl")
        results = []
        for block in re.findall(r'<li class="b_algo".*?</li>', page, re.S):
            link = re.search(r'<h2[^>]*>\s*<a[^>]*>(.*?)</a>', block, re.S)
            snippet = re.search(r'<p[^>]*>(.*?)</p>', block, re.S)
            if link and snippet:
                results.append((clean(link.group(1)), clean(snippet.group(1))))
            if len(results) >= limit:
                break
        return results
    except Exception:
        return []


def bananek_answer(question):
    local = local_answer(question)
    if local:
        return local
    results = fetch_snippets(question)
    if not results:
        return ("Nie udało mi się znaleźć odpowiedzi w sieci 😕 "
                "Spróbuj inaczej albo zobacz zakładkę Wszystkie.")
    lines = [f"Poszukałem: „{question}” 🍌\n"]
    lines += [f"• {snippet}" for _title, snippet in results if snippet]
    lines.append("\nŹródła: " + ", ".join(t for t, _s in results))
    return "\n".join(lines)


# --------------------------------------------------------------- WebView

class AndroidWebView:
    """Prawdziwy android.webkit.WebView nakladany pod paskiem Banane."""

    def __init__(self, top_dp):
        self.top_dp = top_dp
        self.webview = None
        self.visible = False

    @run_on_ui_thread
    def _create(self):
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        WebView = autoclass("android.webkit.WebView")
        WebViewClient = autoclass("android.webkit.WebViewClient")
        FrameLayoutParams = autoclass(
            "android.widget.FrameLayout$LayoutParams")
        activity = PythonActivity.mActivity
        self.webview = WebView(activity)
        settings = self.webview.getSettings()
        settings.setJavaScriptEnabled(True)
        settings.setDomStorageEnabled(True)
        settings.setBuiltInZoomControls(True)
        settings.setDisplayZoomControls(False)
        self.webview.setWebViewClient(WebViewClient())
        density = activity.getResources().getDisplayMetrics().density
        params = FrameLayoutParams(-1, -1)  # MATCH_PARENT
        params.topMargin = int(self.top_dp * density)
        activity.addContentView(self.webview, params)
        self.webview.setVisibility(8)  # GONE

    def ensure(self):
        if IS_ANDROID and self.webview is None:
            self._create()

    @run_on_ui_thread
    def load(self, url):
        if self.webview is not None:
            self.webview.loadUrl(url)

    @run_on_ui_thread
    def show(self):
        if self.webview is not None:
            self.webview.setVisibility(0)  # VISIBLE
            self.visible = True

    @run_on_ui_thread
    def hide(self):
        if self.webview is not None:
            self.webview.setVisibility(8)
            self.visible = False

    @run_on_ui_thread
    def go_back(self):
        if self.webview is not None and self.webview.canGoBack():
            self.webview.goBack()
            return True
        return False

    @run_on_ui_thread
    def reload(self):
        if self.webview is not None:
            self.webview.reload()


def download_apk(url, filename="Banane.apk"):
    """Pobiera APK przez DownloadManager; po pobraniu powiadomienie
    otwiera instalator. Zwraca True, jesli pobieranie ruszylo."""
    if not IS_ANDROID:
        webbrowser.open(url)
        return True
    from jnius import autoclass
    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    Context = autoclass("android.content.Context")
    DownloadManager = autoclass("android.app.DownloadManager")
    Request = autoclass("android.app.DownloadManager$Request")
    Uri = autoclass("android.net.Uri")
    Environment = autoclass("android.os.Environment")
    activity = PythonActivity.mActivity
    manager = activity.getSystemService(Context.DOWNLOAD_SERVICE)
    request = Request(Uri.parse(url))
    request.setTitle("Aktualizacja Banane")
    request.setDescription("Pobieranie nowej wersji przeglądarki Banane")
    request.setNotificationVisibility(
        DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
    request.setDestinationInExternalPublicDir(
        Environment.DIRECTORY_DOWNLOADS, filename)
    request.setMimeType("application/vnd.android.package-archive")
    manager.enqueue(request)
    return True


# --------------------------------------------------------------- UI

def btn(text, **kw):
    return Button(text=text, background_color=YELLOW, color=DARK,
                  bold=True, **kw)


class BananeApp(App):
    title = "Banane"

    def build(self):
        self.query = ""
        self.current_url = ""
        self.update = None
        self.data = self._load_data()
        self.web = AndroidWebView(top_dp=118)

        root = BoxLayout(orientation="vertical")

        # pasek aktualizacji (ukryty, dopoki nie ma nowej wersji)
        self.update_bar = BoxLayout(size_hint_y=None, height=0, opacity=0)
        self.update_label = Label(text="", color=DARK, bold=True)
        upd_btn = btn("⬇ Pobierz", size_hint_x=None, width=dp(110))
        upd_btn.bind(on_release=lambda *_: self.download_update())
        later_btn = btn("Później", size_hint_x=None, width=dp(90))
        later_btn.bind(on_release=lambda *_: self.hide_update_bar())
        self.update_bar.add_widget(self.update_label)
        self.update_bar.add_widget(upd_btn)
        self.update_bar.add_widget(later_btn)
        root.add_widget(self.update_bar)

        # pasek adresu
        bar = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(4),
                        padding=dp(4))
        back = btn("◀", size_hint_x=None, width=dp(44))
        back.bind(on_release=lambda *_: self.go_back())
        home = btn("⌂", size_hint_x=None, width=dp(44))
        home.bind(on_release=lambda *_: self.show_screen("home"))
        self.address = TextInput(hint_text="Szukaj albo wpisz adres…",
                                 multiline=False, font_size=dp(16))
        self.address.bind(on_text_validate=lambda *_: self.navigate(
            self.address.text))
        go = btn("Szukaj", size_hint_x=None, width=dp(76))
        go.bind(on_release=lambda *_: self.navigate(self.address.text))
        star = btn("☆", size_hint_x=None, width=dp(44))
        star.bind(on_release=lambda *_: self.add_bookmark())
        for widget in (back, home, self.address, go, star):
            bar.add_widget(widget)
        root.add_widget(bar)

        # zakladki jak w Google
        tabs = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(4),
                         padding=dp(4))
        for label, kind in (("Wszystkie", "search"), ("Grafika", "images"),
                            ("Produkty", "shopping"),
                            ("✨ Tryb AI", "ai"), ("★ Zakładki", "marks")):
            tab = btn(label)
            tab.bind(on_release=lambda *_a, k=kind: self.show_kind(k))
            tabs.add_widget(tab)
        root.add_widget(tabs)

        self.screens = ScreenManager()
        self.screens.add_widget(self._home_screen())
        self.screens.add_widget(self._web_screen())
        self.screens.add_widget(self._ai_screen())
        self.screens.add_widget(self._marks_screen())
        root.add_widget(self.screens)

        Window.bind(on_keyboard=self._on_keyboard)
        Clock.schedule_once(lambda *_: self.check_updates(), 2)
        return root

    # ekrany -----------------------------------------------------------
    def _home_screen(self):
        screen = Screen(name="home")
        layout = BoxLayout(orientation="vertical", padding=dp(16),
                           spacing=dp(12))
        logo_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                 "logo-banane.png")
        if os.path.exists(logo_path):
            layout.add_widget(Image(source=logo_path, size_hint_y=0.45))
        else:
            layout.add_widget(Label(text="🍌 Banane", font_size=dp(44),
                                    bold=True, color=DARK))
        self.home_search = TextInput(
            hint_text="Szukaj w Banane…", multiline=False,
            font_size=dp(18), size_hint_y=None, height=dp(54))
        self.home_search.bind(on_text_validate=lambda *_: self.navigate(
            self.home_search.text))
        layout.add_widget(self.home_search)
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        search = btn("Szukaj")
        search.bind(on_release=lambda *_: self.navigate(
            self.home_search.text))
        ai = btn("✨ Tryb AI (Bananek)")
        ai.bind(on_release=lambda *_: self.ask_bananek(
            self.home_search.text))
        row.add_widget(search)
        row.add_widget(ai)
        layout.add_widget(row)
        layout.add_widget(Label(
            text="Wszystkie • Grafika • Produkty • ✨ Tryb AI Bananek",
            color=(0.4, 0.35, 0.1, 1)))
        screen.add_widget(layout)
        return screen

    def _web_screen(self):
        screen = Screen(name="web")
        self.web_label = Label(
            text="Ładowanie strony… 🍌", color=DARK)
        screen.add_widget(self.web_label)
        return screen

    def _ai_screen(self):
        screen = Screen(name="ai")
        layout = BoxLayout(orientation="vertical", padding=dp(8),
                           spacing=dp(8))
        layout.add_widget(Label(text="🍌 Bananek AI", bold=True,
                                color=DARK, size_hint_y=None, height=dp(36),
                                font_size=dp(20)))
        self.chat = Label(text="Bananek: Cześć! Jestem Bananek 🍌 "
                               "W czym mogę pomóc?",
                          color=DARK, valign="top", halign="left",
                          text_size=(Window.width - dp(32), None))
        self.chat.bind(texture_size=lambda *_: setattr(
            self.chat, "height", self.chat.texture_size[1]))
        scroll = ScrollView()
        scroll.add_widget(self.chat)
        layout.add_widget(scroll)
        row = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        self.ai_input = TextInput(hint_text="Zapytaj Bananka…",
                                  multiline=False, font_size=dp(16))
        self.ai_input.bind(on_text_validate=lambda *_: self.ask_bananek(
            self.ai_input.text))
        send = btn("Wyślij", size_hint_x=None, width=dp(90))
        send.bind(on_release=lambda *_: self.ask_bananek(self.ai_input.text))
        row.add_widget(self.ai_input)
        row.add_widget(send)
        layout.add_widget(row)
        screen.add_widget(layout)
        return screen

    def _marks_screen(self):
        screen = Screen(name="marks")
        layout = BoxLayout(orientation="vertical", padding=dp(8),
                           spacing=dp(8))
        self.marks_label = Label(text="", color=DARK, valign="top",
                                 halign="left",
                                 text_size=(Window.width - dp(32), None))
        layout.add_widget(self.marks_label)
        upd = btn("⬇ Sprawdź aktualizacje", size_hint_y=None, height=dp(52))
        upd.bind(on_release=lambda *_: self.check_updates(manual=True))
        layout.add_widget(upd)
        screen.add_widget(layout)
        return screen

    # nawigacja --------------------------------------------------------
    def show_screen(self, name):
        self.screens.current = name
        if name == "web":
            self.web.ensure()
            self.web.show()
        else:
            self.web.hide()
        if name == "marks":
            self._refresh_marks()

    def navigate(self, text, kind="search"):
        url, query = normalize_input(text, kind)
        if not url:
            return
        if query:
            self.query = query
        self.current_url = url
        self.address.text = query or url
        self._add_history(query or url)
        self.show_screen("web")
        if IS_ANDROID:
            self.web.load(url)
        else:
            self.web_label.text = f"Strona otworzyłaby się tu:\n{url}"
            webbrowser.open(url)

    def show_kind(self, kind):
        if kind == "ai":
            self.ask_bananek(self.query or self.address.text)
        elif kind == "marks":
            self.show_screen("marks")
        elif self.query:
            self.navigate(self.query, kind)
        else:
            self.show_screen("home")

    def go_back(self):
        if self.screens.current == "web" and IS_ANDROID:
            self.web.go_back()
        else:
            self.show_screen("home")

    def _on_keyboard(self, _window, key, *_args):
        if key in (27, 1001):  # Esc / przycisk wstecz Androida
            self.go_back()
            return True
        return False

    # Bananek ----------------------------------------------------------
    def ask_bananek(self, question):
        question = (question or "").strip()
        self.show_screen("ai")
        if not question:
            return
        self.query = question
        self.ai_input.text = ""
        self.chat.text += f"\n\nTy: {question}\n\nBananek: Myślę… 🍌"

        def work():
            answer = bananek_answer(question)
            Clock.schedule_once(lambda *_: self._bananek_done(answer))

        threading.Thread(target=work, daemon=True).start()

    def _bananek_done(self, answer):
        self.chat.text = self.chat.text.replace(
            "Bananek: Myślę… 🍌", f"Bananek: {answer}")

    # zakladki i historia ----------------------------------------------
    def _data_path(self):
        return os.path.join(self.user_data_dir, "banane-dane.json")

    def _load_data(self):
        try:
            with open(self._data_path(), encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"bookmarks": [], "history": [], "dismissed_update": ""}

    def _save_data(self):
        try:
            with open(self._data_path(), "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False)
        except Exception:
            pass

    def add_bookmark(self):
        if self.current_url and self.current_url not in \
                self.data["bookmarks"]:
            self.data["bookmarks"].append(self.current_url)
            self._save_data()

    def _add_history(self, entry):
        self.data["history"] = ([entry] + self.data["history"])[:50]
        self._save_data()

    def _refresh_marks(self):
        lines = ["★ Zakładki:"]
        lines += self.data["bookmarks"] or ["(brak — kliknij ☆ przy stronie)"]
        lines.append("\n🕐 Historia:")
        lines += self.data["history"][:15] or ["(brak)"]
        lines.append(f"\nBanane v{VERSION} 🍌")
        self.marks_label.text = "\n".join(lines)

    # aktualizacje -----------------------------------------------------
    def check_updates(self, manual=False):
        def work():
            update, error = check_for_update()
            Clock.schedule_once(
                lambda *_: self._update_checked(update, error, manual))

        threading.Thread(target=work, daemon=True).start()

    def _update_checked(self, update, error, manual):
        if update and update["version"] != \
                self.data.get("dismissed_update"):
            self.update = update
            self.update_label.text = (
                f"🍌 Dostępna aktualizacja: Banane v{update['version']} "
                f"(masz v{VERSION})")
            self.update_bar.height = dp(52)
            self.update_bar.opacity = 1
        elif manual:
            self.update_label.text = error or \
                f"Masz najnowszą wersję Banane v{VERSION} 🍌"
            self.update_bar.height = dp(52)
            self.update_bar.opacity = 1

    def hide_update_bar(self):
        if self.update:
            self.data["dismissed_update"] = self.update["version"]
            self._save_data()
        self.update_bar.height = 0
        self.update_bar.opacity = 0

    def download_update(self):
        if not self.update:
            self.hide_update_bar()
            return
        try:
            download_apk(self.update["download_url"],
                         self.update["asset_name"] or "Banane.apk")
            self.update_label.text = (
                "⬇ Pobieram aktualizację… Po pobraniu kliknij "
                "powiadomienie, żeby zainstalować 🍌")
        except Exception:
            self.update_label.text = \
                "Nie udało się pobrać. Sprawdź internet i spróbuj ponownie."


if __name__ == "__main__":
    BananeApp().run()
