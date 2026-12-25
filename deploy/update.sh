#!/bin/bash
# Nasazeni nove verze z GitHubu:
#   sudo bash /srv/blesak/app/deploy/update.sh
set -euo pipefail

cd /srv/blesak/app
as_blesak() { sudo -u blesak -H "$@"; }

git pull --ff-only
/srv/blesak/venv/bin/pip install --quiet --no-cache-dir -r requirements.txt
# Kopie databaze pred zmenou
as_blesak python3 deploy/backup_db.py /srv/blesak/data/pred-aktualizaci.sqlite3
as_blesak /srv/blesak/venv/bin/python manage.py migrate --noinput
/srv/blesak/venv/bin/python manage.py collectstatic --noinput
systemctl restart blesak
echo "Hotovo, bezi verze: $(git log -1 --oneline)"
