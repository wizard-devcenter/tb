# Total Battle - Chests Counter

Aplicație web simplă pentru evidența cufărelor din Total Battle:

- **Public (`/`)**: statistici vizibile fără autentificare.
- **Admin (`/admin`)**: modificarea statisticilor cu user/parolă.

## 1) Rulare locală

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Aplicația pornește pe `http://localhost:8000`.

## 2) Credentiale implicite

- user: `admin`
- parolă: `admin123`

> Important: schimbă parola în producție prin variabile de mediu.

## 3) Configurare producție (Debian 12)

Setează variabilele:

- `SECRET_KEY` (obligatoriu să fie puternic)
- `ADMIN_USERNAME`
- `ADMIN_PASSWORD_HASH` (hash generat cu Werkzeug)

Exemplu generare hash:

```bash
python3 -c "from werkzeug.security import generate_password_hash; print(generate_password_hash('ParolaNoua!'))"
```

### Deploy recomandat: gunicorn + systemd + nginx

1. Instalează pachete:

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip nginx
```

2. Rulează aplicația cu gunicorn:

```bash
source .venv/bin/activate
pip install gunicorn
gunicorn -w 2 -b 127.0.0.1:8000 app:app
```

3. Creează serviciu systemd (`/etc/systemd/system/tb-chests.service`):

```ini
[Unit]
Description=Total Battle Chests Counter
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/opt/tb
Environment="SECRET_KEY=schimba_aceasta_valoare"
Environment="ADMIN_USERNAME=admin"
Environment="ADMIN_PASSWORD_HASH=paste_hash"
ExecStart=/opt/tb/.venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

4. Configurează nginx (`/etc/nginx/sites-available/tb-chests`):

```nginx
server {
  listen 80;
  server_name _;

  location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }
}
```

5. Activează serviciile:

```bash
sudo ln -s /etc/nginx/sites-available/tb-chests /etc/nginx/sites-enabled/tb-chests
sudo nginx -t
sudo systemctl daemon-reload
sudo systemctl enable --now tb-chests
sudo systemctl restart nginx
```

## 4) Teste

```bash
pytest
```
