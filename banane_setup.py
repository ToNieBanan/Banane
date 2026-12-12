# -*- coding: utf-8 -*-
"""Banane Setup - instalator przegladarki Banane.

Ekran powitalny -> warunki korzystania (checkbox) -> folder instalacji
-> pobieranie Banane.exe z GitHub Releases z paskiem postepu
-> skrot na pulpicie (i w menu Start) -> Gotowe z przyciskiem uruchomienia.
Sam Banane.exe mozna tez pobrac osobno z Releases.
"""
import os
import subprocess
import sys
import threading
import urllib.request
import urllib.error

try:
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
except Exception:  # pragma: no cover
    tk = None

# Zawsze najnowsza wersja z GitHub Releases (v1.0, v2.0, ...)
RELEASE_BASE = "https://github.com/ToNieBanan/Banane/releases/latest/download"
EXE_NAME = "Banane.exe"
EXE_URL = RELEASE_BASE + "/" + EXE_NAME

def resource_path(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


TERMS = """WARUNKI KORZYSTANIA Z PROGRAMU BANANE

1. Banane to darmowa przeglądarka internetowa. Możesz ją pobierać,
   instalować i używać bez żadnych opłat.

2. Przeglądarka pokazuje strony internetowe i wyniki wyszukiwania
   (Google / Bing / DuckDuckGo). Za treść stron odpowiadają
   ich właściciele.

3. Tryb AI Bananek pomaga szukać informacji i streszcza wyniki.
   Odpowiedzi Bananka mogą zawierać błędy - ważne informacje
   zawsze sprawdzaj w źródłach.

4. Twoje zakładki, historia i ustawienia zapisują się tylko
   na Twoim komputerze.

5. Program jest udostępniany "tak jak jest", bez żadnych gwarancji.
   Używasz go na własną odpowiedzialność.

6. © ToNieBanan. Wszelkie prawa zastrzeżone. Bez zgody autora
   NIE WOLNO: kopiować ani rozpowszechniać kodu i programu,
   dekompilować ani rozpakowywać pliku .exe ani udostępniać
   zmienionych wersji. Pobieranie i używanie programu jest dozwolone.

7. Instalator pobiera plik Banane.exe z GitHub Releases
   (github.com/ToNieBanan/Banane) i zapisuje go w wybranym
   przez Ciebie folderze oraz tworzy skrót na pulpicie.

Klikając "Akceptuję warunki korzystania" zgadzasz się
z powyższymi warunkami."""


def default_folder():
    if sys.platform.startswith("win"):
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        return os.path.join(base, "Banane")
    return os.path.join(os.path.expanduser("~"), "Banane")


def make_shortcut(target, shortcut_path):
    """Tworzy skrot .lnk na Windows (PowerShell / WScript.Shell)."""
    if not sys.platform.startswith("win"):
        return False
    script = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
        "$s.TargetPath='{target}';"
        "$s.WorkingDirectory='{workdir}';"
        "$s.IconLocation='{target},0';"
        "$s.Description='Banane - przeglądarka z Trybem AI Bananek';"
        "$s.Save()"
    ).format(lnk=shortcut_path.replace("'", "''"),
             target=target.replace("'", "''"),
             workdir=os.path.dirname(target).replace("'", "''"))
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script],
                       check=True, capture_output=True, timeout=30,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return os.path.exists(shortcut_path)
    except Exception:
        return False


def desktop_shortcut(target):
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    if sys.platform.startswith("win"):
        desktop = os.path.join(os.environ.get("USERPROFILE", "~"), "Desktop")
    os.makedirs(desktop, exist_ok=True)
    return make_shortcut(target, os.path.join(desktop, "Banane.lnk"))


def start_menu_shortcut(target):
    if not sys.platform.startswith("win"):
        return False
    folder = os.path.join(os.environ.get("APPDATA", ""),
                          "Microsoft", "Windows", "Start Menu", "Programs")
    os.makedirs(folder, exist_ok=True)
    return make_shortcut(target, os.path.join(folder, "Banane.lnk"))


def download(url, dest, progress=None):
    req = urllib.request.Request(url, headers={"User-Agent": "Banane-Setup/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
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



# --- wyglad ---
YELLOW = "#ffd23f"
YELLOW_DARK = "#f5b301"
YELLOW_LIGHT = "#fff3c4"
CREAM = "#fffaf0"
BROWN = "#5b3a00"
GREY = "#8a7a5a"
GREEN = "#2e9e4f"
STEP_NAMES = ["Powitanie", "Warunki", "Folder", "Instalacja", "Gotowe"]


class BigButton(tk.Canvas):
    """Duzy, zaokraglony przycisk."""
    def __init__(self, parent, text, command, primary=True, width=170, height=46):
        super().__init__(parent, width=width, height=height,
                         bg=CREAM, highlightthickness=0, cursor="hand2")
        self.command = command
        self.primary = primary
        self.enabled = True
        self._text = text
        self._bw, self._bh = width, height
        self.bind("<Button-1>", lambda e: self.enabled and self.command())
        self.bind("<Enter>", lambda e: self._draw(hover=True))
        self.bind("<Leave>", lambda e: self._draw())
        self._draw()

    def _draw(self, hover=False):
        self.delete("all")
        if not self.enabled:
            fill, fg = "#e8e0cc", "#b3a888"
        elif self.primary:
            fill, fg = (YELLOW_DARK if hover else YELLOW), BROWN
        else:
            fill, fg = ("#f3e9cf" if hover else "#ffffff"), BROWN
        r, w, h = self._bh // 2, self._bw, self._bh
        self.create_oval(0, 0, 2 * r, h, fill=fill, outline="")
        self.create_oval(w - 2 * r, 0, w, h, fill=fill, outline="")
        self.create_rectangle(r, 0, w - r, h, fill=fill, outline="")
        if not self.primary and self.enabled:
            self.create_oval(1, 1, 2 * r - 1, h - 1, outline=YELLOW_DARK, width=2)
            self.create_oval(w - 2 * r + 1, 1, w - 1, h - 1,
                             outline=YELLOW_DARK, width=2)
            self.create_line(r, 1, w - r, 1, fill=YELLOW_DARK, width=2)
            self.create_line(r, h - 1, w - r, h - 1, fill=YELLOW_DARK, width=2)
        self.create_text(w // 2, h // 2, text=self._text, fill=fg,
                         font=("Segoe UI", 12, "bold"))

    def config(self, **kw):
        if "text" in kw:
            self._text = kw.pop("text")
        if "state" in kw:
            self.enabled = kw.pop("state") == "normal"
            super().config(cursor="hand2" if self.enabled else "arrow")
        if kw:
            super().config(**kw)
        self._draw()


class SetupApp:
    def __init__(self, root):
        self.root = root
        root.title("Instalator Banane 🍌")
        root.geometry("780x540")
        root.resizable(False, False)
        root.configure(bg=CREAM)
        try:
            icon = tk.PhotoImage(file=resource_path("icon.png"))
            root.iconphoto(True, icon.subsample(8, 8))
            self._win_icon = icon
        except Exception:
            pass
        self.folder = tk.StringVar(value=default_folder())
        self.accepted = tk.BooleanVar(value=False)
        self.desktop = tk.BooleanVar(value=True)
        self.start_menu = tk.BooleanVar(value=True)
        self.step = 0
        self._images = []
        self._build_sidebar()
        self.content = tk.Frame(root, bg=CREAM)
        self.content.place(x=250, y=0, width=530, height=540)
        self.frames = [self.page_welcome(), self.page_terms(),
                       self.page_folder(), self.page_install(), self.page_done()]
        nav = tk.Frame(self.content, bg=CREAM)
        nav.place(x=0, y=470, width=530, height=70)
        self.back_btn = BigButton(nav, "← Wstecz", lambda: self.go(-1),
                                  primary=False, width=130)
        self.back_btn.place(x=24, y=10)
        self.next_btn = BigButton(nav, "Dalej →", lambda: self.go(1), width=180)
        self.next_btn.place(x=326, y=10)
        self.show(animate=False)

    # --- lewy panel z logo i krokami ---
    def _build_sidebar(self):
        side = tk.Canvas(self.root, width=250, height=540,
                         highlightthickness=0)
        side.place(x=0, y=0)
        # gradient zolty
        for i in range(540):
            t = i / 540
            r = int(255 - 10 * t); g = int(210 - 35 * t); b = int(63 - 40 * t)
            side.create_line(0, i, 250, i, fill=f"#{r:02x}{g:02x}{b:02x}")
        # ozdobne kola
        for (x, y, rad, col) in [(-40, 470, 90, "#ffdf6b"), (210, 40, 60, "#ffdf6b"),
                                 (225, 500, 45, "#f5b301"), (-20, 120, 35, "#ffe98a")]:
            side.create_oval(x - rad, y - rad, x + rad, y + rad, fill=col, outline="")
        try:
            logo = tk.PhotoImage(file=resource_path("logo-banane.png"))
            logo = logo.subsample(5, 5)  # ok. 220x172
            self._images.append(logo)
            side.create_image(125, 105, image=logo)
        except Exception:
            side.create_text(125, 95, text="🍌", font=("Segoe UI", 60))
            side.create_text(125, 160, text="Banane", fill=BROWN,
                             font=("Segoe UI", 30, "bold"))
        side.create_text(125, 212, text="przeglądarka z AI Bananek ✨",
                         fill=BROWN, font=("Segoe UI", 10, "bold"))
        self.step_items = []
        for i, name in enumerate(STEP_NAMES):
            y = 268 + i * 46
            dot = side.create_oval(38, y - 13, 64, y + 13, fill="#ffffff",
                                   outline="")
            num = side.create_text(51, y, text=str(i + 1), fill=BROWN,
                                   font=("Segoe UI", 11, "bold"))
            label = side.create_text(78, y, text=name, anchor="w", fill=BROWN,
                                     font=("Segoe UI", 12))
            self.step_items.append((dot, num, label))
        side.create_text(125, 518, text="© ToNieBanan", fill="#a67c00",
                         font=("Segoe UI", 9))
        self.side = side

    def _refresh_steps(self):
        for i, (dot, num, label) in enumerate(self.step_items):
            if i < self.step:
                self.side.itemconfig(dot, fill=GREEN)
                self.side.itemconfig(num, text="✓", fill="#ffffff")
                self.side.itemconfig(label, font=("Segoe UI", 12))
            elif i == self.step:
                self.side.itemconfig(dot, fill=BROWN)
                self.side.itemconfig(num, text=str(i + 1), fill=YELLOW)
                self.side.itemconfig(label, font=("Segoe UI", 13, "bold"))
            else:
                self.side.itemconfig(dot, fill="#ffffff")
                self.side.itemconfig(num, text=str(i + 1), fill=BROWN)
                self.side.itemconfig(label, font=("Segoe UI", 12))

    def _page(self, title, subtitle=""):
        frame = tk.Frame(self.content, bg=CREAM)
        tk.Label(frame, text=title, font=("Segoe UI", 22, "bold"),
                 fg=BROWN, bg=CREAM).place(x=28, y=26)
        if subtitle:
            tk.Label(frame, text=subtitle, font=("Segoe UI", 11),
                     fg=GREY, bg=CREAM, justify="left").place(x=28, y=66)
        return frame

    def _card(self, frame, x, y, w, h):
        card = tk.Canvas(frame, width=w, height=h, bg=CREAM,
                         highlightthickness=0)
        card.place(x=x, y=y)
        card.create_rectangle(2, 2, w - 2, h - 2, fill="#ffffff",
                              outline="#f0dfae", width=2)
        return card

    def page_welcome(self):
        f = self._page("Witaj w Banane! 🍌",
                       "Zainstaluj przeglądarkę w kilka kliknięć.")
        features = [("🌐", "Strony jak w Google", "karty, zakładki i historia"),
                    ("🖼️", "Grafika i Produkty", "zakładki jak w wyszukiwarce"),
                    ("✨", "Tryb AI Bananek", "odpowiada na Twoje pytania"),
                    ("🔄", "Aktualizacje same", "nowa wersja pobierze się sama")]
        for i, (emoji, title, desc) in enumerate(features):
            y = 118 + i * 82
            self._card(f, 28, y, 474, 68)
            tk.Label(f, text=emoji, font=("Segoe UI", 24), bg="#ffffff").place(x=46, y=y + 12)
            tk.Label(f, text=title, font=("Segoe UI", 13, "bold"),
                     fg=BROWN, bg="#ffffff").place(x=102, y=y + 10)
            tk.Label(f, text=desc, font=("Segoe UI", 10),
                     fg=GREY, bg="#ffffff").place(x=102, y=y + 36)
        return f

    def page_terms(self):
        f = self._page("Warunki korzystania 📜", "Przeczytaj i zaakceptuj, żeby iść dalej.")
        self._card(f, 28, 108, 474, 292)
        text = tk.Text(f, wrap="word", font=("Segoe UI", 10), bg="#ffffff",
                       fg="#333333", relief="flat", padx=12, pady=10)
        text.insert("1.0", TERMS)
        text.config(state="disabled")
        text.place(x=38, y=116, width=434, height=276)
        scroll = ttk.Scrollbar(f, command=text.yview)
        scroll.place(x=472, y=116, height=276)
        text.config(yscrollcommand=scroll.set)
        tk.Checkbutton(f, text="  Akceptuję warunki korzystania ✅",
                       variable=self.accepted, command=self.refresh_next,
                       font=("Segoe UI", 12, "bold"), fg=BROWN, bg=CREAM,
                       activebackground=CREAM, selectcolor=YELLOW_LIGHT,
                       cursor="hand2").place(x=28, y=416)
        return f

    def page_folder(self):
        f = self._page("Gdzie zainstalować? 📁",
                       "Wybierz folder i skróty. Resztę zrobi instalator.")
        self._card(f, 28, 118, 474, 108)
        tk.Label(f, text="Folder instalacji", font=("Segoe UI", 11, "bold"),
                 fg=BROWN, bg="#ffffff").place(x=48, y=132)
        entry = tk.Entry(f, textvariable=self.folder, font=("Segoe UI", 11),
                         relief="solid", bd=1, bg=YELLOW_LIGHT)
        entry.place(x=48, y=162, width=330, height=36)
        pick = BigButton(f, "Wybierz…", self.pick_folder, primary=False, width=110, height=38)
        pick.configure(bg="#ffffff")
        pick.place(x=388, y=160)
        self._card(f, 28, 246, 474, 128)
        tk.Label(f, text="Skróty", font=("Segoe UI", 11, "bold"),
                 fg=BROWN, bg="#ffffff").place(x=48, y=260)
        for i, (var, label) in enumerate([
                (self.desktop, "  🖥️  Skrót na pulpicie"),
                (self.start_menu, "  🪟  Skrót w menu Start")]):
            tk.Checkbutton(f, text=label, variable=var,
                           font=("Segoe UI", 12), fg=BROWN, bg="#ffffff",
                           activebackground="#ffffff", selectcolor=YELLOW_LIGHT,
                           cursor="hand2").place(x=48, y=292 + i * 38)
        tk.Label(f, text="Instalator pobierze najnowszą wersję Banane.exe\nz GitHub Releases.",
                 font=("Segoe UI", 10), fg=GREY, bg=CREAM,
                 justify="left").place(x=28, y=392)
        return f

    def page_install(self):
        f = self._page("Instalowanie… 🚀", "Nie zamykaj okna, to chwilę potrwa.")
        try:
            icon = tk.PhotoImage(file=resource_path("icon.png")).subsample(4, 4)
            self._images.append(icon)
            tk.Label(f, image=icon, bg=CREAM).place(x=201, y=112)
        except Exception:
            tk.Label(f, text="🍌", font=("Segoe UI", 64), bg=CREAM).place(x=225, y=112)
        self.status = tk.Label(f, text="Przygotowanie…", font=("Segoe UI", 12, "bold"),
                               fg=BROWN, bg=CREAM)
        self.status.place(x=28, y=262, width=474)
        self.status.config(anchor="center")
        # animowany pasek postepu
        self.bar_canvas = tk.Canvas(f, width=474, height=30, bg=CREAM,
                                    highlightthickness=0)
        self.bar_canvas.place(x=28, y=300)
        self._bar_pct = 0
        self._draw_bar(0)
        self.percent = tk.Label(f, text="", font=("Segoe UI", 13, "bold"),
                                fg=YELLOW_DARK, bg=CREAM)
        self.percent.place(x=28, y=342, width=474)
        self.percent.config(anchor="center")
        return f

    def _draw_bar(self, pct):
        c = self.bar_canvas
        c.delete("all")
        w, h, r = 474, 30, 15
        c.create_oval(0, 0, 2 * r, h, fill="#f0dfae", outline="")
        c.create_oval(w - 2 * r, 0, w, h, fill="#f0dfae", outline="")
        c.create_rectangle(r, 0, w - r, h, fill="#f0dfae", outline="")
        fill_w = max(0, int(w * pct / 100))
        if fill_w > 0:
            c.create_oval(0, 0, 2 * r, h, fill=YELLOW, outline="")
            c.create_rectangle(r, 0, max(r, fill_w - r), h, fill=YELLOW, outline="")
            if fill_w > w - r:
                c.create_oval(w - 2 * r, 0, w, h, fill=YELLOW, outline="")
            else:
                c.create_oval(fill_w - 2 * r, 0, fill_w, h, fill=YELLOW, outline="")
            # blysk
            c.create_rectangle(r, 4, max(r, fill_w - r), 11, fill="#ffe98a", outline="")

    def _animate_bar(self, target):
        current = self._bar_pct
        if current == target:
            return
        step = 1 if target > current else -1
        self._bar_pct = current + step
        self._draw_bar(self._bar_pct)
        self.root.after(12, lambda: self._animate_bar(target))

    def page_done(self):
        f = self._page("Gotowe! 🎉", "Banane jest zainstalowana i czeka na pulpicie.")
        self.confetti = tk.Canvas(f, width=530, height=340, bg=CREAM,
                                  highlightthickness=0)
        self.confetti.place(x=0, y=100)
        try:
            icon = tk.PhotoImage(file=resource_path("icon.png")).subsample(3, 3)
            self._images.append(icon)
            self.confetti.create_image(265, 105, image=icon)
        except Exception:
            self.confetti.create_text(265, 105, text="🍌", font=("Segoe UI", 80))
        self.confetti.create_text(
            265, 225, text="Skrót znajdziesz na pulpicie 🖥️\nMiłego przeglądania!",
            fill=BROWN, font=("Segoe UI", 13, "bold"), justify="center")
        launch = BigButton(f, "🚀 Uruchom Banane", self.launch, width=240, height=54)
        launch.place(x=145, y=400)
        return f

    def _run_confetti(self):
        import random
        colors = [YELLOW, YELLOW_DARK, GREEN, "#ff7b54", "#4dabf7", "#b197fc"]
        pieces = []
        for _ in range(70):
            x = random.randint(0, 530); y = random.randint(-320, 0)
            size = random.randint(5, 11)
            item = self.confetti.create_rectangle(
                x, y, x + size, y + size * 0.6,
                fill=random.choice(colors), outline="")
            pieces.append([item, random.uniform(2.2, 4.5), random.uniform(-1, 1)])
        def fall(n=0):
            if n > 110 or self.step != 4:
                return
            for item, speed, drift in pieces:
                self.confetti.move(item, drift, speed)
            self.root.after(30, lambda: fall(n + 1))
        fall()

    def pick_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.folder.get())
        if chosen:
            self.folder.set(os.path.join(chosen, "Banane")
                            if os.path.basename(chosen) != "Banane" else chosen)

    def show(self, animate=True, direction=1):
        for frame in self.frames:
            frame.place_forget()
        frame = self.frames[self.step]
        if animate:
            start_x = 60 * direction
            def slide(x=start_x):
                frame.place(x=x, y=0, width=530, height=470)
                if x != 0:
                    self.root.after(14, lambda: slide(int(x * 0.62)))
            slide()
        else:
            frame.place(x=0, y=0, width=530, height=470)
        self._refresh_steps()
        self.back_btn.config(state="normal" if 0 < self.step < 3 else "disabled")
        labels = ["Dalej →", "Dalej →", "🚀 Instaluj", "Instalowanie…", "Zakończ ✓"]
        self.next_btn.config(text=labels[self.step])
        self.refresh_next()
        if self.step == 4:
            self._run_confetti()

    def refresh_next(self):
        if self.step == 1 and not self.accepted.get():
            self.next_btn.config(state="disabled")
        elif self.step == 3:
            self.next_btn.config(state="disabled")
        else:
            self.next_btn.config(state="normal")

    def go(self, delta):
        if self.step == len(self.frames) - 1 and delta > 0:
            self.root.destroy()
            return
        self.step = max(0, min(len(self.frames) - 1, self.step + delta))
        self.show(direction=delta)
        if self.step == 3:
            self._bar_pct = 0
            self._draw_bar(0)
            self.percent.config(text="")
            threading.Thread(target=self.install, daemon=True).start()

    def install(self):
        folder = self.folder.get()
        dest = os.path.join(folder, EXE_NAME)
        try:
            os.makedirs(folder, exist_ok=True)
            self._status(f"⬇ Pobieranie {EXE_NAME}…")

            def progress(done, total):
                if total:
                    pct = done * 100 // total
                    self.root.after(0, lambda: (
                        self._animate_bar(pct),
                        self.percent.config(
                            text=f"{pct}%   •   {done // 1048576} / {total // 1048576} MB")))

            download(EXE_URL, dest, progress)
            self.root.after(0, lambda: self._animate_bar(100))
            if self.desktop.get():
                self._status("🖥️ Tworzenie skrótu na pulpicie…")
                desktop_shortcut(dest)
            if self.start_menu.get():
                self._status("🪟 Tworzenie skrótu w menu Start…")
                start_menu_shortcut(dest)
            self.installed_exe = dest
            self._status("✅ Gotowe!")
            self.root.after(600, lambda: (setattr(self, "step", 4), self.show()))
        except Exception as exc:
            self.root.after(0, lambda: messagebox.showerror(
                "Błąd instalacji",
                f"Nie udało się pobrać Banane.exe.\n{exc}\n\n"
                "Sprawdź internet i spróbuj ponownie."))
            self.root.after(0, lambda: (setattr(self, "step", 2), self.show()))

    def _status(self, text):
        self.root.after(0, lambda: self.status.config(text=text))

    def launch(self):
        exe = getattr(self, "installed_exe",
                      os.path.join(self.folder.get(), EXE_NAME))
        try:
            if sys.platform.startswith("win"):
                os.startfile(exe)  # noqa: S606
            else:
                subprocess.Popen([exe])
        except Exception as exc:
            messagebox.showerror("Banane", f"Nie udało się uruchomić: {exc}")


def main():
    if tk is None:
        print("Brak tkinter.")
        return 1
    root = tk.Tk()
    SetupApp(root)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
