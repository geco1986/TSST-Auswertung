"""Datensicherung der SQLite-Datenbank.

Die Datenbank läuft im WAL-Modus: frisch gespeicherte Änderungen stehen zuerst in der Datei
``…sqlite3-wal`` neben der Datenbank. Eine einfache Dateikopie der Hauptdatei kann deshalb die
neuesten Eingaben verlieren. Hier wird immer über die SQLite-Sicherungsfunktion kopiert, die
den vollständigen, gültigen Stand liefert.

Automatische Sicherung (serve.py): alle ``DEBRA_SICHERUNG_MINUTEN`` Minuten (Vorgabe 15,
0 = aus) nach ``sicherungen/`` neben der Datenbank – nur wenn sich seit der letzten Sicherung
etwas geändert hat. Es bleiben die neuesten ``DEBRA_SICHERUNG_BEHALTEN`` (Vorgabe 200) Dateien.

Kopie an einen zweiten Ort: Ist ``DEBRA_SICHERUNG_BEFEHL`` gesetzt, wird dieses Programm nach
jeder neuen Sicherung (und einmal nach dem Start) mit dem Sicherungsordner als Argument
aufgerufen. Schlägt es fehl, wird es beim nächsten Durchlauf wiederholt.
"""

import glob
import hashlib
import os
import sqlite3
import subprocess
import tempfile
import threading
import time
from datetime import datetime

from .db import DB_PATH

PRAEFIX = "auto-"
EXTERN_ZEITLIMIT = 600                                    # Sekunden

# Stand der Kopie an den zweiten Ort (offen = es gibt noch nicht kopierte Sicherungen)
_extern = {"offen": True, "ok": None, "zeit": None, "fehler": ""}


def intervall_minuten():
    try:
        return max(0, int(os.environ.get("DEBRA_SICHERUNG_MINUTEN", "15")))
    except ValueError:
        return 15


def ordner():
    return os.path.join(os.path.dirname(os.path.abspath(DB_PATH)), "sicherungen")


def kopie_schreiben(ziel, quelle=None):
    """Konsistente Kopie der Datenbank nach `ziel` (inkl. noch nicht übertragener WAL-Inhalte)."""
    src = sqlite3.connect(quelle or DB_PATH, timeout=15)
    try:
        dst = sqlite3.connect(ziel)
        try:
            src.backup(dst)
            dst.execute("PRAGMA journal_mode=DELETE")     # eigenständige Datei ohne -wal
        finally:
            dst.close()
    finally:
        src.close()
    return ziel


def als_bytes():
    """Vollständige Sicherung als Bytes (für den Download im Browser)."""
    fd, pfad = tempfile.mkstemp(suffix=".sqlite3")
    os.close(fd)
    try:
        kopie_schreiben(pfad)
        with open(pfad, "rb") as f:
            return f.read()
    finally:
        try:
            os.remove(pfad)
        except OSError:
            pass


def _pruefsumme(pfad):
    h = hashlib.sha256()
    with open(pfad, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def automatisch_sichern(behalten=None):
    """Legt eine Sicherung an, wenn sich der Inhalt geändert hat. Liefert den Pfad oder None."""
    if not os.path.exists(DB_PATH):
        return None
    behalten = behalten or int(os.environ.get("DEBRA_SICHERUNG_BEHALTEN", "200") or 200)
    os.makedirs(ordner(), exist_ok=True)
    # schneller Vorab-Test: Datenbank- und WAL-Datei seit der letzten Sicherung unverändert?
    stempel = "|".join(f"{os.stat(p).st_mtime_ns}:{os.stat(p).st_size}" if os.path.exists(p) else "-"
                       for p in (DB_PATH, DB_PATH + "-wal"))
    merker = os.path.join(ordner(), ".letzter-stand")
    try:
        with open(merker, encoding="utf-8") as f:
            if f.read().strip() == stempel:
                return None
    except OSError:
        pass
    with open(merker, "w", encoding="utf-8") as f:
        f.write(stempel)
    vorhandene = sorted(glob.glob(os.path.join(ordner(), PRAEFIX + "*.sqlite3")))
    neu = os.path.join(ordner(), f"{PRAEFIX}{datetime.now():%Y%m%d-%H%M%S}.sqlite3")
    tmp = neu + ".tmp"
    kopie_schreiben(tmp)
    if vorhandene and _pruefsumme(vorhandene[-1]) == _pruefsumme(tmp):
        os.remove(tmp)                                   # nichts geändert
        return None
    os.replace(tmp, neu)
    for alt in vorhandene[:max(0, len(vorhandene) + 1 - behalten)]:
        try:
            os.remove(alt)
        except OSError:
            pass
    return neu


def extern_status():
    """Stand der externen Kopie (ok None = noch nicht gelaufen) oder None, wenn nicht eingerichtet."""
    return dict(_extern) if os.environ.get("DEBRA_SICHERUNG_BEFEHL") else None


def extern_kopieren():
    """Ruft DEBRA_SICHERUNG_BEFEHL auf. Liefert True bei Erfolg."""
    fehler = ""
    try:
        r = subprocess.run([os.environ["DEBRA_SICHERUNG_BEFEHL"], ordner()], capture_output=True,
                           text=True, errors="replace", timeout=EXTERN_ZEITLIMIT)
        if r.returncode:
            zeilen = (r.stderr or r.stdout).strip().splitlines()
            fehler = zeilen[-1] if zeilen else f"Rückgabewert {r.returncode}"
    except subprocess.TimeoutExpired:
        fehler = f"nach {EXTERN_ZEITLIMIT} Sekunden abgebrochen"
    except OSError as e:
        fehler = str(e)
    _extern.update(ok=not fehler, offen=bool(fehler), fehler=fehler,
                   zeit=datetime.now().strftime("%d.%m.%Y %H:%M"))
    return not fehler


def durchlauf():
    """Sichert bei Änderungen und kopiert noch offene Sicherungen an den zweiten Ort."""
    try:
        if automatisch_sichern():
            _extern["offen"] = True
    finally:
        if os.environ.get("DEBRA_SICHERUNG_BEFEHL") and _extern["offen"] and not extern_kopieren():
            print(f"Externe Sicherung fehlgeschlagen: {_extern['fehler']}", flush=True)


def starten():
    """Startet die automatische Sicherung im Hintergrund (einmal pro Prozess)."""
    minuten = intervall_minuten()
    if not minuten:
        return None

    def schleife():
        while True:
            try:
                durchlauf()
            except Exception as e:                      # Sicherung darf den Betrieb nie stoppen
                print(f"Automatische Sicherung fehlgeschlagen: {e}", flush=True)
            time.sleep(minuten * 60)

    t = threading.Thread(target=schleife, name="sicherung", daemon=True)
    t.start()
    return t
