"""Schemat på skrivbordet. Starta: pyw widget.py   Högerklicka på lappen för meny."""
import ctypes
import sys
import tkinter as tk
import winreg
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from datetime import date, datetime, timedelta
from pathlib import Path

import kalender

POSITION_FIL = Path(__file__).with_name("position.txt")
VECKA_FIL = Path(__file__).with_name("veckovy.txt")  # finns filen är veckovyn på
DAGNAMN = ["Måndag", "Tisdag", "Onsdag", "Torsdag", "Fredag", "Lördag", "Söndag"]
BAKGRUND, TEXT, GRA = "#202124", "#F5F5F5", "#A8ABB0"
KVART = 15 * 60 * 1000  # millisekunder


# ---------- Lappen ----------

class Lapp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("Schema")
        self.root.overrideredirect(True)  # tar bort ram och titelrad
        self.innehall = tk.Frame(self.root, bg=BAKGRUND, padx=32, pady=24)
        self.innehall.pack(fill="both")

        # Det som binds på root gäller även allt som ligger inuti
        self.root.bind("<Button-1>", self.borja_dra)
        self.root.bind("<B1-Motion>", self.dra)
        self.root.bind("<ButtonRelease-1>", self.slapp)
        self.root.bind("<Button-3>", self.visa_meny)

        self.meny = tk.Menu(self.root, tearoff=False)
        self.autostart = tk.BooleanVar(value=autostart_ar_pa())
        self.meny.add_command(label="Uppdatera nu", command=self.uppdatera)
        self.vecka = tk.BooleanVar(value=VECKA_FIL.exists())
        self.meny.add_checkbutton(label="Visa hela veckan", variable=self.vecka,
                                  command=self.byt_vy)
        self.meny.add_checkbutton(label="Starta med Windows", variable=self.autostart,
                                  command=lambda: satt_autostart(self.autostart.get()))
        self.meny.add_command(label="Avsluta", command=self.root.destroy)

        self.kalender = None  # senast hämtade kalendern
        self.status = "Hämtar schemat…"
        self.trad = ThreadPoolExecutor(max_workers=1)
        self.timer = None
        self.rita()
        self.root.update()  # fönstret måste finnas innan Windows kan flytta det bakåt
        lagg_pa_skrivbordet(self.root)
        self.uppdatera()

    def rita(self):
        """Tömmer lappen och skriver händelserna på nytt: två dagar, eller sju i veckovyn."""
        for gammal in self.innehall.winfo_children():
            gammal.destroy()
        if self.kalender:
            vecka, antal = self.vecka.get(), 0
            for i in range(7 if vecka else 2):
                dag = date.today() + timedelta(days=i)
                handelser = kalender.handelser_for(self.kalender, dag)
                antal += len(handelser)
                if i > 1 and not handelser:
                    continue  # tomma dagar längre fram tar bara plats
                rubrik = ["Idag", "Imorgon"][i] if i < 2 else (
                    f"{DAGNAMN[dag.weekday()]} {dag.day}/{dag.month}")
                self.skriv(rubrik, 13, font="Segoe UI Semibold", luft=(20 if i else 0, 4))
                if not handelser:
                    self.skriv("Inget inplanerat", 10, GRA)
                for tid, titel, sal in handelser:
                    # Titeln först: den skapar raden, sedan läggs tiden till vänster om den
                    rad = self.skriv(titel, 10, luft=(6, 0), kolumn=1)
                    self.skriv(tid, 10, GRA, luft=(6, 0), kolumn=0, rad=rad)
                    if sal and vecka:  # bredvid titeln, så att veckan får plats på höjden
                        self.skriv(sal, 9, GRA, luft=(6, 0), kolumn=2, rad=rad)
                    elif sal:
                        self.skriv(sal, 9, GRA, kolumn=1)
            if vecka and not antal:
                self.skriv("Inget de närmaste sju dagarna", 10, GRA, luft=(20, 0))
        if self.status:
            self.skriv(self.status, 9, GRA, luft=(12 if self.kalender else 0, 0))
        self.aterstall_position()  # lappen kan ha vuxit utanför skärmen

    def byt_vy(self):
        if self.vecka.get():
            VECKA_FIL.touch()
        else:
            VECKA_FIL.unlink(missing_ok=True)
        self.rita()

    def skriv(self, text, storlek, farg=TEXT, font="Segoe UI", luft=(0, 0), kolumn=None,
              rad=None):
        """Skriver på en ny rad över hela bredden, eller i kolumn 0 (tid), 1 (titel) eller 2."""
        if rad is None:
            rad = self.innehall.grid_size()[1]  # antal rader hittills = nästa lediga rad
        etikett = tk.Label(self.innehall, text=text, font=(font, storlek), fg=farg, bg=BAKGRUND,
                           justify="left", wraplength=self.root.winfo_fpixels("60m"))
        etikett.grid(row=rad, column=kolumn or 0, columnspan=3 if kolumn is None else 1,
                     sticky="nw", padx=(20, 0) if kolumn else 0, pady=luft)
        return rad

    def borja_dra(self, klick):
        # Hur långt in på lappen man tog tag
        self.grepp = klick.x_root - self.root.winfo_x(), klick.y_root - self.root.winfo_y()

    def dra(self, mus):
        self.root.geometry(f"+{mus.x_root - self.grepp[0]}+{mus.y_root - self.grepp[1]}")

    def slapp(self, _):
        POSITION_FIL.write_text(f"{self.root.winfo_x()} {self.root.winfo_y()}")
        self.root.lower()

    def aterstall_position(self):
        try:
            x, y = map(int, POSITION_FIL.read_text().split())
        except (OSError, ValueError):  # första starten, eller trasig fil
            x, y = 60, 60
        # Håll lappen inom skärmarna, till exempel om en extern skärm kopplats ur
        r = self.root
        r.update_idletasks()
        vx, vy = r.winfo_vrootx(), r.winfo_vrooty()
        x = max(vx, min(x, vx + r.winfo_vrootwidth() - r.winfo_reqwidth()))
        y = max(vy, min(y, vy + r.winfo_vrootheight() - r.winfo_reqheight()))
        r.geometry(f"+{x}+{y}")

    def visa_meny(self, klick):
        self.meny.tk_popup(klick.x_root, klick.y_root)
        self.root.lower()

    # ---------- Uppdatering ----------

    def uppdatera(self):
        """Hämtar i en egen tråd, så att lappen inte fryser när nätet är segt."""
        if self.timer:
            self.root.after_cancel(self.timer)
        self.timer = self.root.after(KVART, self.uppdatera)
        self.vanta_pa(self.trad.submit(kalender.hamta_kalender))

    def vanta_pa(self, hamtning):
        if not hamtning.done():
            self.root.after(200, self.vanta_pa, hamtning)
            return
        if hamtning.exception():  # behåll det gamla schemat och säg till
            self.status = f"Kunde inte uppdatera {datetime.now():%H:%M}. Kolla nätet och .env."
        else:
            self.kalender, self.status = hamtning.result(), ""
        self.rita()


# ---------- Bakom andra fönster, men kvar vid Win+D ----------

def lagg_pa_skrivbordet(root):
    """Gör skrivbordet ("Progman") till lappens ägare.

    Windows håller alltid ett ägt fönster ovanför sin ägare. När Win+D lyfter fram
    skrivbordet följer lappen därför med, trots att den annars ligger längst bak.
    """
    user32 = ctypes.windll.user32
    user32.FindWindowW.restype = wintypes.HWND
    user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
    AGARE, UTOKAD_STIL = -8, -20
    VERKTYG, AKTIVERAS_EJ = 0x80, 0x08000000  # inte i Alt+Tab, tar inte fokus vid klick

    fonster = int(root.wm_frame(), 16)
    user32.SetWindowLongPtrW(fonster, AGARE, user32.FindWindowW("Progman", None))
    user32.SetWindowLongPtrW(fonster, UTOKAD_STIL, VERKTYG | AKTIVERAS_EJ)
    HORN, RUNDADE = 33, 2  # Windows 11 ritar själv rundade hörn och skugga
    ctypes.windll.dwmapi.DwmSetWindowAttribute(
        wintypes.HWND(fonster), HORN, ctypes.byref(ctypes.c_int(RUNDADE)), 4)
    root.lower()  # längst bak


# ---------- Starta med Windows ----------

RUN_NYCKEL = r"Software\Microsoft\Windows\CurrentVersion\Run"


def autostart_ar_pa():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_NYCKEL) as nyckel:
            winreg.QueryValueEx(nyckel, "SchemaWidget")
        return True
    except FileNotFoundError:
        return False


def satt_autostart(pa):
    """Windows startar allt som står under den här registernyckeln vid inloggning."""
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_NYCKEL, 0, winreg.KEY_SET_VALUE) as nyckel:
        if pa:
            pythonw = Path(sys.executable).with_name("pythonw.exe")  # Python utan terminalfönster
            winreg.SetValueEx(nyckel, "SchemaWidget", 0, winreg.REG_SZ,
                              f'"{pythonw}" "{Path(__file__).resolve()}"')
        else:
            winreg.DeleteValue(nyckel, "SchemaWidget")


if __name__ == "__main__":
    ctypes.windll.shcore.SetProcessDpiAwareness(1)  # skarp text på högupplösta skärmar
    Lapp().root.mainloop()
