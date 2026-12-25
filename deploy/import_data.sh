#!/bin/bash
# Nahradi databazi a fotky daty z archivu (vytvoreneho na PythonAnywhere):
#   sudo bash /srv/blesak/app/deploy/import_data.sh ~/blesak-data.tar.gz
set -euo pipefail

archive="$(realpath "${1:?Zadej cestu k archivu}")"
data=/srv/blesak/data
as_blesak() { sudo -u blesak -H "$@"; }

# Archiv se nejdriv rozbali a zkontroluje vedle, stara data zatim zustavaji
new="$(mktemp -d /srv/blesak/import.XXXXXX)"
tar -xzf "$archive" -C "$new" --no-same-owner --no-same-permissions
python3 - "$new/db.sqlite3" <<'PY'
import sqlite3, sys
db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "Databaze v archivu je poskozena"
for table in ("auth_user", "rental_bike", "rental_part", "rental_equipment", "rental_loan"):
    print(f"  {table}: {db.execute(f'SELECT count(*) FROM {table}').fetchone()[0]}")
PY
[ -d "$new/media" ] || { echo "V archivu chybi slozka media"; exit 1; }

systemctl stop blesak
old="/srv/blesak/data-stara-$(date +%Y%m%d-%H%M%S)"
mv "$data" "$old"
chmod 700 "$old"
install -d -o blesak -g blesak -m 711 "$data"
mv "$new/db.sqlite3" "$new/media" "$data/"
rmdir "$new" || echo "V archivu bylo neco navic, zustalo to v $new"
chown -R blesak:blesak "$data"
find "$data/media" -type d -exec chmod 755 {} +
find "$data/media" -type f -exec chmod 644 {} +
chmod 600 "$data/db.sqlite3"

cd /srv/blesak/app
as_blesak /srv/blesak/venv/bin/python manage.py migrate --noinput
systemctl start blesak
echo "Hotovo. Puvodni data jsou v $old"
