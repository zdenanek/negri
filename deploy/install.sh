#!/bin/bash
# Prvni instalace na vlastni server. Spousti se jednou:
#   sudo bash /srv/blesak/app/deploy/install.sh blesak.negri.cz
set -euo pipefail

domain="${1:?Zadej adresu webu, napr. blesak.negri.cz}"
app=/srv/blesak/app
data=/srv/blesak/data
as_blesak() { sudo -u blesak -H "$@"; }

# Kod patri rootovi a web ho nemuze menit, zapisuje jen do slozky data
echo "== 1. Uzivatel, pod kterym web bezi"
id blesak >/dev/null 2>&1 || adduser --system --group --home /srv/blesak --no-create-home blesak
chown -R root:root "$app"
# 711: nginx se dostane k fotkam, ale nikdo cizi si slozku nevypise
install -d -o blesak -g blesak -m 711 "$data"
install -d -o blesak -g blesak -m 755 "$data/media"

echo "== 2. Nastaveni v .env (existujici zustane)"
if [ ! -f "$app/.env" ]; then
    install -m 600 /dev/null "$app/.env"
    cat > "$app/.env" <<ENV
SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')
DEBUG=False
ALLOWED_HOSTS=$domain
BEHIND_PROXY=True
DATA_DIR=$data
DEFAULT_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')
ENV
fi
chown root:blesak "$app/.env"
chmod 640 "$app/.env"

echo "== 3. Knihovny, databaze a styly"
cd "$app"
[ -d /srv/blesak/venv ] || python3 -m venv /srv/blesak/venv
/srv/blesak/venv/bin/pip install --quiet --no-cache-dir -r requirements.txt
as_blesak /srv/blesak/venv/bin/python manage.py migrate --noinput
/srv/blesak/venv/bin/python manage.py collectstatic --noinput
chmod 600 "$data/db.sqlite3"

echo "== 4. Sluzba"
install -m 644 deploy/blesak.service /etc/systemd/system/blesak.service
systemctl daemon-reload
systemctl enable blesak
systemctl restart blesak

echo "== 5. nginx (existujici nastaveni zustane)"
if [ ! -f /etc/nginx/sites-available/blesak ]; then
    sed "s/DOMENA/$domain/" deploy/nginx.conf > /etc/nginx/sites-available/blesak
fi
ln -sfn /etc/nginx/sites-available/blesak /etc/nginx/sites-enabled/blesak
nginx -t
systemctl reload nginx

echo "Hotovo. Web bezi na http://$domain, HTTPS zapne certbot."
