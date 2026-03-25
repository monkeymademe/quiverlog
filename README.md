# QuiverLog

Archery logbook for the range: **Flask**, **SQLite**, mobile-first scoring, per-session goals, and optional pass photos.

## Requirements

- Python **3.11+** (3.13 works)
- pip

## Quick start (local)

```bash
git clone <your-repo-url> quiverlog
cd quiverlog
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
export FLASK_ENV=development
export QUIVERLOG_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(32))')"
python3 -m flask --app quiverlog:create_app run --host 127.0.0.1 --port 5000
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000), register an account, then create a shooting session.

See [`.env.example`](.env.example) for environment variables you can set in production.

## Data layout

| Path | Purpose |
|------|---------|
| `instance/quiverlog.sqlite` | SQLite DB (created on first run; not in git) |
| `uploads/passes/` | Pass photo files (not in git) |

## Raspberry Pi

Same setup; bind to all interfaces if you want LAN access:

```bash
export FLASK_ENV=development
export QUIVERLOG_SECRET_KEY="change-this-to-a-long-random-string"
python3 -m flask --app quiverlog:create_app run --host 0.0.0.0 --port 5000
```

Then open `http://<device-ip>:5000`.

## Production

- Set `FLASK_ENV=production` and a strong `QUIVERLOG_SECRET_KEY` (never commit real secrets).
- Run behind **TLS** (nginx, Caddy, etc.) and set `SESSION_COOKIE_SECURE` appropriately (`config.py` reads `SESSION_COOKIE_SECURE` in production).
- Use **gunicorn** (see below) or another WSGI server.

## Gunicorn

```bash
source .venv/bin/activate
cd /path/to/quiverlog
gunicorn -w 2 -b 127.0.0.1:8000 wsgi:app
```

[`wsgi.py`](wsgi.py) exposes `app` from `create_app()`.

## systemd (example)

`/etc/systemd/system/quiverlog.service`:

```ini
[Unit]
Description=QuiverLog gunicorn
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/path/to/quiverlog
Environment=FLASK_ENV=production
Environment=QUIVERLOG_SECRET_KEY=replace-with-secret
ExecStart=/path/to/quiverlog/.venv/bin/gunicorn -w 2 -b 127.0.0.1:8000 wsgi:app
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

Then: `sudo systemctl daemon-reload && sudo systemctl enable --now quiverlog.service`

## nginx (reverse proxy)

```nginx
server {
    listen 80;
    server_name quiverlog.example.com;
    client_max_body_size 6M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Add HTTPS (Let’s Encrypt or your own cert) and ensure `X-Forwarded-Proto` reflects HTTPS so secure cookies behave as expected.

## GitHub

After cloning, copy `.env.example` to `.env` (if you add `python-dotenv`) or export variables as above. Do **not** commit `instance/`, `uploads/`, `.env`, or `.venv`.

```bash
git init   # if not already a repo
git add .
git status
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/<you>/quiverlog.git
git push -u origin main
```
