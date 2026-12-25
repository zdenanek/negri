#!/bin/bash
# Prida blesaka do nocnich zaloh serveru (restic). Spousti se jednou:
#   sudo bash /srv/blesak/app/deploy/add_backup.sh
set -euo pipefail

script="${1:-/usr/local/sbin/moodle-backup.sh}"
if grep -q blesak "$script"; then
    echo "Blesak uz v zalohach je."
    exit 0
fi

new="$(mktemp)"
python3 - "$script" "$new" <<'PY'
import sys
from pathlib import Path

text = Path(sys.argv[1]).read_text()

def insert(before, after):
    global text
    if text.count(before) != 1:
        sys.exit("Zalohovaci skript vypada jinak, nez se cekalo. Nic se nezmenilo.")
    text = text.replace(before, after)

dump = 'mv "$DBDIR/classfund.dump.tmp" "$DBDIR/classfund.dump"\n'
insert(dump, dump + '''python3 /srv/blesak/app/deploy/backup_db.py "$DBDIR/blesak.sqlite3.tmp"
mv "$DBDIR/blesak.sqlite3.tmp" "$DBDIR/blesak.sqlite3"
''')
last = "/etc/nginx/sites-available/classfund /etc/classfund.env\n"
insert(last, last.rstrip() + ''' \\
  "$DBDIR/blesak.sqlite3" /srv/blesak/data/media /srv/blesak/app/.env /etc/nginx/sites-available/blesak
''')
Path(sys.argv[2]).write_text(text)
PY
bash -n "$new"

cp -p "$script" "$script.pred-blesakem"
# cat zachova vlastnika i prava puvodniho skriptu
cat "$new" > "$script"
rm "$new"
echo "Hotovo. Puvodni skript je v $script.pred-blesakem"
