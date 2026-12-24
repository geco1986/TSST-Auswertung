#!/usr/bin/env bash
# Kopiert die automatischen Sicherungen verschlüsselt nach OneDrive (rclone crypt).
#   sicherung-extern.sh <sicherungsordner>     neue Sicherungen kopieren (Aufruf durch die App)
#   sicherung-extern.sh liste                  vorhandene Kopien zeigen
#   sicherung-extern.sh holen <datei> <ordner> Kopie entschlüsselt zurückholen
# Am Ziel wird nie gelöscht oder überschrieben. Schlüssel: data/sicherung-schluessel.txt
set -euo pipefail
SCHLUESSEL="${TSST_SCHLUESSEL:-$(dirname "$(readlink -f "$0")")/../data/sicherung-schluessel.txt}"
[ -s "$SCHLUESSEL" ] || { echo "Schlüssel fehlt: $SCHLUESSEL" >&2; exit 1; }

export RCLONE_CONFIG_TSSTSICHER_TYPE=crypt
export RCLONE_CONFIG_TSSTSICHER_REMOTE="${TSST_ZIEL:-onedrive:TSST-Sicherung}"
export RCLONE_CONFIG_TSSTSICHER_FILENAME_ENCRYPTION=off
RCLONE_CONFIG_TSSTSICHER_PASSWORD="$(tr -d '\r\n' < "$SCHLUESSEL" | rclone obscure -)"
export RCLONE_CONFIG_TSSTSICHER_PASSWORD

case "${1:-}" in
  liste) rclone lsl tsstsicher: ;;
  holen) rclone copy "tsstsicher:${2:?Datei angeben}" "${3:?Zielordner angeben}" ;;
  "") echo "Aufruf: $0 <sicherungsordner> | liste | holen <datei> <ordner>" >&2; exit 2 ;;
  *) [ -d "$1" ] || { echo "Ordner fehlt: $1" >&2; exit 1; }
     rclone copy "$1" tsstsicher: --include 'auto-*.sqlite3' --immutable --timeout 60s ;;
esac
