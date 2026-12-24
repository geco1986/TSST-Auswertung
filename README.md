# Auswertung TSST

Webbasierte Auswertungs-Software für den **Turn-, Spiel- und Stafettentag (TSST)**
des ZTV-WTU – ein Nachbau der früheren MS-Access-Lösung „DEBRA" als
Flask-/SQLite-Webapp. Drei Anlässe, oben rechts umschaltbar und für die Eingabe klar
getrennt: **TSST** (Turner/Turnerinnen), **JTSST** (Jugend, Gruppen) und **JET**
(Jugend-Einzelturntag). Für den TSST: Erfassung, Wertung
nach den Wettkampfbestimmungen, Stafetten mit Vor-/Finalläufen, Ranglisten,
Listen und Notenblätter – im Netzwerk von mehreren PCs gleichzeitig nutzbar.

> Sprache der Oberfläche: **Deutsch**. Beim Login wird eine **Rolle**
> (Eingeber/Chef/Superuser) und eine **Kennung/Station** gewählt – nur der Superuser hat ein Passwort.

## Funktionen (Überblick)
- **Erfassung**: Schnellerfassung über alle Startnummern, Raster je Disziplin,
  DNS/DNF je Mitglied, Plausibilitäts-Warnung (min/max je Disziplin).
- **Wertung**: Durchschnitt (5 Turner / 4 Turnerinnen), Auszeichnung nach Prozent
  oder „bis Rang X", Vermerke (Disq/a.K./…), automatische a.K. bei DNS/DNF.
- **Stafetten**: 4×100 m mit Vorlauf + A/B-Final (Männer) bzw. Final (Frauen),
  Übergabefehler-Zuschläge, Selektion, **Bahnen-/Serieneinteilung** nach der
  Vorjahresliste; Serienplan im Querformat (ein Plan pro A4-Seite).
- **Ranglisten**: sortierbar am Bildschirm, Export immer nach Rang; Status je
  Rangliste (Alles eingegeben / Eingabe kontrolliert / Gedruckt / Fertig WKL);
  **manuelle Korrektur** von Rang/Total/Status.
- **Vier-Augen-Kontrolle**: Kontrollblatt je Erfasser-Kennung + lokales Backup.
- **Listen/Statistik**: Startlisten (nach Verein/Disziplin/Startnummer),
  Anmeldestatistik (inkl. Auszeichnungen bei 30/33/40 %), Notenblätter,
  Kranzliste, Top-Leistungen, Änderungs-Log.
- **Einsatzplan (Vormittag)**: Generator mit Anlagen/Zeit je Turner – ohne
  Vereins-Parallelität.
- **Import**: DEBRA-Text-Backup, Anmeldungen aus Excel (mit Prüfschritt),
  Vorjahres-Rangliste.
- **JET**: Erfassung je Kategorie/Riege/Posten/Startnummer, Noten über die pflegbare
  Wertungstabelle (WKB Kap. 5), Streichresultat und „falsche Disziplin“ nach WKB, Import aus
  DEBRA-Backup, Anmelde-Excel oder Startliste-PDF (`python -m debra.jet import [Ordner]`).
- **Betrieb**: SQLite im WAL-Modus (Mehrplatz), Rollen, automatische DB-Migration.

## Schnellstart (lokal, ohne Docker)
```bash
pip install -r requirements.txt
python serve.py           # Produktionsserver (waitress) auf Port 5000
# oder für die Entwicklung:  python app.py
```
Dann im Browser: <http://localhost:5000> – Rolle wählen.

## Docker
```bash
docker compose up -d --build
```
- Erreichbar unter `http://<host>:5000`.
- Die Datenbank liegt im Volume **`debra-data`** unter `/data/debra.sqlite3` und
  bleibt über Neustarts/Updates erhalten.
- **Wichtig:** in `docker-compose.yml` `DEBRA_SECRET` auf einen eigenen
  Zufallswert setzen.

Nur mit Docker (ohne Compose):
```bash
docker build -t auswertung-tsst .
docker run -d --name auswertung-tsst -p 5000:5000 \
  -v auswertung-tsst-data:/data \
  -e DEBRA_SECRET=ein-langer-zufallswert \
  auswertung-tsst
```

## Raspberry Pi (ohne Docker)
Läuft als Dienst `tsst-auswertung` auf Port **5000** (`pi/start.sh`, Unit `pi/tsst-auswertung.service`),
mit venv in `.venv/`, Datenbank `data/debra.sqlite3` und Session-Secret `data/secret.txt`.
```bash
sudo apt install poppler-utils
sudo cp pi/tsst-auswertung.service /etc/systemd/system/
sudo systemctl daemon-reload && sudo systemctl enable --now tsst-auswertung
journalctl -fu tsst-auswertung    # Log
```

## TrueNAS SCALE
Fertiges Image: **`ghcr.io/geco1986/tsst-auswertung:latest`** – ausführliche
Schritt-für-Schritt-Anleitung in **[TRUENAS.md](TRUENAS.md)**, passende Vorlage
in **`docker-compose.truenas.yml`**.

Kurz: Dataset (z. B. `pool/apps/tsst-auswertung`) anlegen → Apps → *Custom App* →
*Install via YAML* → Inhalt von `docker-compose.truenas.yml` einfügen (Volume-Pfad
und `DEBRA_SECRET` anpassen) → installieren → `http://<TrueNAS-IP>:5000`.
Das GHCR-Paket muss dafür **öffentlich** sein (siehe TRUENAS.md).

## Intel NUC (eigenständiger Server)
Wettkampf-Server mit DHCP fürs Kabelnetz, Passwortschutz für den Zugriff von aussen und
DuckDNS/Tailscale: siehe **[NUC.md](NUC.md)**. Die Installationskarte erstellt
`nuc\sd-karte-erstellen.ps1`.

## Konfiguration (Umgebungsvariablen)
| Variable        | Default                | Bedeutung |
|-----------------|------------------------|-----------|
| `DEBRA_DB`      | `/data/debra.sqlite3`  | Pfad zur SQLite-Datenbank |
| `DEBRA_SECRET`  | zufällig (`secret.txt` neben der DB) | Session-Secret |
| `DEBRA_SEED`    | `1`                    | `1` = bei leerer DB Demo-Daten laden, `0` = leer |
| `HOST` / `PORT` | `0.0.0.0` / `5000`     | Bind-Adresse/Port |
| `DEBRA_SICHERUNG_MINUTEN` | `15`         | Automatische Sicherung nach `sicherungen/` neben der DB (nur bei Änderungen), `0` = aus |
| `DEBRA_SICHERUNG_BEHALTEN` | `200`       | So viele automatische Sicherungen bleiben erhalten |
| `DEBRA_SICHERUNG_BEFEHL` | –             | Programm, das nach jeder neuen Sicherung mit dem Sicherungsordner aufgerufen wird (Kopie an einen zweiten Ort) |

### Verschlüsselte Kopie auf OneDrive (`pi/sicherung-extern.sh`)
Aktiv, sobald `data/sicherung-schluessel.txt` existiert und rclone ein Remote `onedrive:` hat.
Benötigt ein aktuelles rclone unter `~/.local/share/tsst/bin/rclone` (die Debian-Version 1.60 lädt nur leere Dateien hoch). Die Kopien
liegen verschlüsselt unter `onedrive:TSST-Sicherung` und werden dort nie automatisch gelöscht. **Den Schlüssel
zusätzlich ausserhalb des Servers aufbewahren**, ohne ihn sind die Kopien nicht lesbar.
```bash
pi/sicherung-extern.sh liste                 # vorhandene Kopien
pi/sicherung-extern.sh holen <datei> <ordner>  # Kopie entschlüsselt zurückholen
```

## Rollen und Anmeldung
- **Eingeber**: Resultate und Teilnehmende erfassen. Optional mit gemeinsamer PIN.
- **Chef**: zusätzlich Ranglisten, Listen, Stafetten, Einstellungen des aktiven Anlasses – **mit Passwort**.
  Solange kein Chef-Passwort festgelegt ist, ist die Chef-Anmeldung gesperrt.
- **Superuser**: alle Anlässe, Importe, Wertungsformeln; legt unter *Einstellungen → Allgemein → Passwörter*
  das Chef-Passwort und die Eingeber-PIN fest.

Jede Person meldet sich mit eigener Kennung an: Eigene Eingaben kann man im Kontrollblatt nicht selbst quittieren.

## Tests
```bash
pip install pytest && python -m pytest tests
```
Die Tests verwenden eine eigene Datenbank mit Demo-Daten.

## Echte Daten laden
In der App unter **Einstellungen**:
- **Anmeldungen aus Excel (Ordner)**: TSST-Anmeldezahlen und JTSST-Gesamtübersicht
  gemeinsam aus `Inputs\Import` – mit Prüfschritt und automatischer DB-Sicherung.
- **Excel-Import** der Anmeldungen (Blätter TU/TI), mit Spaltenzuordnung + Prüfung.
- **DEBRA-Backup importieren** (Text-Export der Access-Software), anschliessend
  **WKB anwenden** und **Vorjahr importieren**.

Per Kommandozeile (im Container z. B. via `docker exec`):
```bash
python -m debra.import_backup /pfad/zum/Backup
python -m debra.wkb
python -m debra.vorjahr
python -m debra.excel_import Inputs/Import --ja   # Anmeldungen TSST + JTSST
```

## Rollen
- **Eingeber**: Teilnehmer/Resultate erfassen und mutieren, Kontrollblatt.
- **Chef**: zusätzlich Ranglisten, Korrektur, Stafetten-Selektion & Bahnen,
  Einsatzplan, Listen, Einstellungen, Stammdaten, Änderungs-Log.
  Bearbeitet nur den aktiv gesetzten Anlass.
- **Superuser** (Passwort, beim ersten Login festlegen): wählt den aktiven Anlass,
  verwaltet Wettkämpfe, führt alle Importe durch und pflegt die JET-Wertungsformeln.

## Projektstruktur
```
app.py            Flask-App (Routen)
serve.py          Produktions-Start (waitress) – Container-Entrypoint
debra/            Kernmodule: db, scoring, wkb, jtsst, jet, import_backup, excel_import, vorjahr, seed
templates/        Jinja2-Templates (inkl. Druckvorlagen)
static/style.css  Design
Dockerfile, docker-compose.yml, .github/workflows/docker-image.yml
```

## Lizenz
MIT – siehe [LICENSE](LICENSE).
