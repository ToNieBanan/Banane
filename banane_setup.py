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


class SetupApp:
    def __init__(self, root):
        self.root = root
        root.title("Instalator Banane 🍌")
        root.geometry("620x480")
        root.resizable(False, False)
        self.folder = tk.StringVar(value=default_folder())
        self.accepted = tk.BooleanVar(value=False)
        self.desktop = tk.BooleanVar(value=True)
        self.start_menu = tk.BooleanVar(value=True)
        self.step = 0
        self.frames = [self.page_welcome(), self.page_terms(),
                       self.page_folder(), self.page_install(), self.page_done()]
        nav = tk.Frame(root)
        nav.pack(side="bottom", fill="x", padx=16, pady=12)
        self.back_btn = ttk.Button(nav, text="Wstecz", command=lambda: self.go(-1))
        self.back_btn.pack(side="left")
        self.next_btn = ttk.Button(nav, text="Dalej", command=lambda: self.go(1))
        self.next_btn.pack(side="right")
        self.show()

    def _page(self, title):
        frame = tk.Frame(self.root)
        tk.Label(frame, text=title, font=("Segoe UI", 16, "bold"),
                 fg="#b8860b").pack(anchor="w", padx=20, pady=(18, 8))
        return frame

    def page_welcome(self):
        f = self._page("🍌 Witaj w instalatorze Banane!")
        tk.Label(f, text="Banane to przeglądarka internetowa jak Google,\n"
                         "z grafiką, produktami i Trybem AI Bananek ✨\n\n"
                         "Instalator pobierze Banane.exe i doda skrót na pulpit.",
                 font=("Segoe UI", 11), justify="left").pack(anchor="w", padx=20)
        return f

    def page_terms(self):
        f = self._page("Warunki korzystania")
        text = tk.Text(f, height=14, wrap="word", font=("Segoe UI", 10))
        text.insert("1.0", TERMS)
        text.config(state="disabled")
        text.pack(fill="both", expand=True, padx=20)
        ttk.Checkbutton(f, text="Akceptuję warunki korzystania",
                        variable=self.accepted,
                        command=self.refresh_next).pack(anchor="w", padx=20, pady=8)
        return f

    def page_folder(self):
        f = self._page("Folder instalacji")
        tk.Label(f, text="Gdzie zainstalować Banane?",
                 font=("Segoe UI", 11)).pack(anchor="w", padx=20)
        row = tk.Frame(f)
        row.pack(fill="x", padx=20, pady=8)
        ttk.Entry(row, textvariable=self.folder).pack(side="left", fill="x", expand=True)
        ttk.Button(row, text="Wybierz…", command=self.pick_folder).pack(side="left", padx=6)
        ttk.Checkbutton(f, text="Skrót na pulpicie",
                        variable=self.desktop).pack(anchor="w", padx=20)
        ttk.Checkbutton(f, text="Skrót w menu Start",
                        variable=self.start_menu).pack(anchor="w", padx=20)
        return f

    def page_install(self):
        f = self._page("Instalowanie…")
        self.status = tk.Label(f, text="Przygotowanie…", font=("Segoe UI", 11))
        self.status.pack(anchor="w", padx=20)
        self.bar = ttk.Progressbar(f, length=540, maximum=100)
        self.bar.pack(padx=20, pady=12)
        self.percent = tk.Label(f, text="")
        self.percent.pack()
        return f

    def page_done(self):
        f = self._page("🎉 Gotowe!")
        tk.Label(f, text="Banane została zainstalowana.\n"
                         "Skrót znajdziesz na pulpicie 🍌",
                 font=("Segoe UI", 11), justify="left").pack(anchor="w", padx=20)
        ttk.Button(f, text="Uruchom Banane", command=self.launch).pack(
            anchor="w", padx=20, pady=14)
        return f

    def pick_folder(self):
        chosen = filedialog.askdirectory(initialdir=self.folder.get())
        if chosen:
            self.folder.set(os.path.join(chosen, "Banane")
                            if os.path.basename(chosen) != "Banane" else chosen)

    def show(self):
        for i, frame in enumerate(self.frames):
            if i == self.step:
                frame.pack(fill="both", expand=True)
            else:
                frame.pack_forget()
        self.back_btn.config(state="normal" if self.step > 0 else "disabled")
        labels = ["Dalej", "Dalej", "Instaluj", "Instalowanie…", "Zakończ"]
        self.next_btn.config(text=labels[self.step])
        self.refresh_next()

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
        self.show()
        if self.step == 3:
            threading.Thread(target=self.install, daemon=True).start()

    def install(self):
        folder = self.folder.get()
        dest = os.path.join(folder, EXE_NAME)
        try:
            os.makedirs(folder, exist_ok=True)
            self._status(f"Pobieranie {EXE_NAME}…")

            def progress(done, total):
                if total:
                    pct = done * 100 // total
                    self.root.after(0, lambda: (
                        self.bar.config(value=pct),
                        self.percent.config(
                            text=f"{pct}%  ({done // 1048576} / {total // 1048576} MB)")))

            download(EXE_URL, dest, progress)
            if self.desktop.get():
                self._status("Tworzenie skrótu na pulpicie…")
                desktop_shortcut(dest)
            if self.start_menu.get():
                start_menu_shortcut(dest)
            self.installed_exe = dest
            self.root.after(0, lambda: (setattr(self, "step", 4), self.show()))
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
