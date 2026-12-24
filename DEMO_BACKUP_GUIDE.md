# Demo Backup & Startup Guide (PY-HC-005 / DAS-HC-005)

Reference guide for starting the Telemedicine platform on Windows, understanding ports/origins, and switching to the MySQL/HTTP fallback during a live demo—without storing any passwords, API keys, or secrets in scripts or source control.

---

## 1. Real-Time Chat Architecture (No Separate Socket.IO Server Required)

This project implements real-time In-Call Chat using **Django Channels (`4.3.2`) + Daphne (`4.2.3`) WebSockets** rather than a separate Node.js or Python Socket.IO server:

- `daphne` is placed first in `INSTALLED_APPS` (`telemedicine/settings.py`), so the standard `python manage.py runserver` command runs the **ASGI server** serving **both HTTP and WebSockets on the same port (`8000`)**.
- **WebSocket endpoint:** `ws://127.0.0.1:8000/ws/appointments/<id>/chat/` (or `wss://` behind HTTPS).
- **Channel layer:** Uses `InMemoryChannelLayer` by default for single-process local development (no Redis or extra background daemon needed). Only set `REDIS_URL` in `.env` if scaling to multiple worker processes in production.
- **No separate Socket.IO process is needed.**

> **Reference note (only if you ever add a separate Socket.IO server later):**
> A standalone Socket.IO server would require a second terminal on its own port (for example, `3001` or `5000`), leaving Django on `8000`:
> - **Terminal 1 (Django):** `python manage.py runserver 127.0.0.1:8000`
> - **Terminal 2 (example Socket.IO server, not present in this repo):** start it on a separate port (e.g., `3001` or `5000`) and configure CORS (`cors_allowed_origins`) to explicitly allow `http://127.0.0.1:8000` and `http://localhost:8000` (with credentials enabled if sharing auth).
>
> Because this repository already uses Django Channels/Daphne on port `8000`, you do **not** run a second chat server for normal startup.

---

## 2. Environment Setup (No Hardcoded Secrets)

Copy `.env.example` to `.env` and enter your local values inside `.env` (`.gitignore` excludes `.env` from git):

**PowerShell:**
```powershell
cd D:\telemedicine
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
notepad .env
```

**Command Prompt (cmd.exe):**
```cmd
cd /d D:\telemedicine
if not exist .env copy .env.example .env
notepad .env
```

Fill in these local values inside `.env` (never paste real values into scripts, docs, or git commits):
- `DJANGO_SECRET_KEY` — long random string for local/production signing
- `DJANGO_DEBUG` — `True` for local demo, `False` for production
- `DJANGO_ALLOWED_HOSTS` — `127.0.0.1,localhost`
- `DB_NAME` — `telemedicine_db`
- `DB_USER` — your MySQL username (e.g., `root`)
- `DB_PASSWORD` — your local MySQL password (kept only in `.env`)
- `DB_HOST` — `localhost`
- `DB_PORT` — `3306`
- Optional Jitsi backup: `JITSI_FALLBACK_DOMAIN` (e.g., an alternate Jitsi host) or `JITSI_FALLBACK_URL`

Alternatively, pass `DB_PASSWORD` for a single PowerShell session without writing it to disk:
```powershell
$securePwd = Read-Host "MySQL password" -AsSecureString
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", $securePwd).Password
```

---

## 3. Starting the App on Windows

### Option A — Recommended (Single Terminal, HTTP + WebSocket on Port 8000)

**PowerShell:**
```powershell
cd D:\telemedicine
.\venv\Scripts\Activate.ps1
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

**Command Prompt (cmd.exe):**
```cmd
cd /d D:\telemedicine
.\venv\Scripts\activate.bat
python manage.py check
python manage.py runserver 127.0.0.1:8000
```

### Option B — Run Daphne Explicitly (No Django Auto-Reloader)

Useful during a live demo if you want a dedicated ASGI command:

**PowerShell:**
```powershell
cd D:\telemedicine
.\venv\Scripts\Activate.ps1
daphne -b 127.0.0.1 -p 8000 telemedicine.asgi:application
```

**Command Prompt (cmd.exe):**
```cmd
cd /d D:\telemedicine
.\venv\Scripts\activate.bat
daphne -b 127.0.0.1 -p 8000 telemedicine.asgi:application
```

### Option C — Two-Terminal Demo Workflow (App Server + Separate Verification / DB Check)

Because Channels + Daphne serve both HTTP and WebSockets in one process, a two-terminal layout is typically:
- **Terminal 1 (Web + WebSocket Server on port `8000`):** run Option A or Option B above.
- **Terminal 2 (Checks / logs / optional MySQL check):**
  ```powershell
  cd D:\telemedicine
  .\venv\Scripts\Activate.ps1
  python manage.py check
  ```

---

## 4. Ports, Origins & CORS Notes

| Service | Default Host / Port | Notes |
| --- | --- | --- |
| Django + Daphne (HTTP + WebSocket) | `127.0.0.1:8000` | Single port serves HTML pages, HTTP chat fallback, and `ws://.../ws/appointments/<id>/chat/`. |
| MySQL | `localhost:3306` | Persists appointments and `consultations_message` rows. |
| Jitsi (`meet.jit.si`) | External HTTPS | Embedded in iframe with `allow="camera; microphone; display-capture; autoplay; clipboard-write; fullscreen"` and no restrictive `sandbox`. |

**Origin / host matching rules:**
- WebSocket connections are guarded by `AllowedHostsOriginValidator` (`telemedicine/asgi.py`), which checks the request `Origin` against `DJANGO_ALLOWED_HOSTS`.
- Open **both** demo browser windows (`patient1` and `Dr. elcot`) using the **exact same host**—either both on `http://127.0.0.1:8000` or both on `http://localhost:8000`.
- Because HTTP and WebSocket share the same origin (`127.0.0.1:8000`), **no separate CORS headers or proxy rules are required** locally.
- If demoing from a second device on the same LAN, add the host machine's LAN IP to `DJANGO_ALLOWED_HOSTS` in `.env` (and to `DJANGO_CSRF_TRUSTED_ORIGINS` with `http://<lan-ip>:8000` if needed).
- Avoid running with `DJANGO_DEBUG=False` unless `DJANGO_SECRET_KEY` is explicitly set in `.env` (startup raises `ImproperlyConfigured` otherwise).

---

## 5. Switching to the DB/HTTP Fallback During a Live Demo

If WebSocket real-time sync ever fails during a demo (firewall, proxy stripping upgrades, browser issue, or missing Channels/Daphne packages), the app keeps working with **full MySQL persistence and automatic 3-second syncing**—no manual page reload required.

### Automatic Fallback (No Restart Needed)
1. Watch the **In-Call Chat** status badge on `/appointments/<id>/video/`:
   - **Green `Live`:** WebSocket connected and broadcasting instantly.
   - **Amber `HTTP Fallback`:** WebSocket unavailable/disconnected; client automatically switches to HTTP/DB mode and retries WebSocket reconnection in the background (2s → 4s → 8s → max 15s).
2. In `HTTP Fallback` mode:
   - Sending calls `POST /appointments/<id>/video/chat/` (validates CSRF, role, and appointment scoping; saves to MySQL).
   - Receiving polls `GET /appointments/<id>/video/chat/?after_id=<last_id>` every 3 seconds.
   - Messages are deduplicated by DB message ID (`seenMessageIds`), so switching back and forth between `Live` and `HTTP Fallback` will not show duplicates.
   - If the peer is still connected via WebSocket, HTTP `POST` also best-effort broadcasts to them immediately.

### Forced DB/HTTP Fallback (Restart Without ASGI)
To deliberately demo or run purely on classic WSGI + MySQL polling:

1. In the server terminal, stop the server with `Ctrl+C`.
2. Restart with `--noasgi`:

**PowerShell:**
```powershell
cd D:\telemedicine
.\venv\Scripts\Activate.ps1
python manage.py runserver --noasgi 127.0.0.1:8000
```

**Command Prompt (cmd.exe):**
```cmd
cd /d D:\telemedicine
.\venv\Scripts\activate.bat
python manage.py runserver --noasgi 127.0.0.1:8000
```

3. Refresh both browser windows on `/appointments/<id>/video/`:
   - The chat badge displays **Amber `HTTP Fallback`**.
   - Messages sent by `patient1` still persist to MySQL and appear for `Dr. elcot` (and vice versa) within ~3 seconds without manual reload.
   - If `channels` / `daphne` are not installed on a backup machine, `telemedicine/settings.py` and `telemedicine/asgi.py` automatically fall back to HTTP/DB mode.

### Quick Recovery to WebSocket Mode
Stop `--noasgi` with `Ctrl+C` and start Option A (`python manage.py runserver 127.0.0.1:8000`) again. Refresh both windows and confirm the badge turns **Green `Live`**.

---

## 6. Quick Backup If Jitsi Requests Moderator Login

On `/appointments/<id>/video/`:
1. **Open in New Tab:** Opens the direct room URL in a browser tab so the host can sign in to start the room if `meet.jit.si` prompts for moderator login.
2. **New Room Link:** Posts a fresh room link (`?room=<token>`) scoped to the same appointment into In-Call Chat and navigates to it so both participants can switch together.
3. **Fallback Jitsi server (optional):** Set `JITSI_FALLBACK_DOMAIN` in `.env` and restart the server to enable the **Use Fallback Server** toggle button next to the iframe.
4. **External backup link:** As a doctor or admin, open **Update Appointment** (`/appointments/<id>/update/`) and save an `https://` backup meeting URL in **Meeting link**; it appears under **Session Info** as **Open Fallback / External Meeting**.

---

## 7. Two-Window Live Demo Checklist (`patient1` & `Dr. elcot`)

- [ ] Browser Window 1 (normal): log in as `patient1` on `http://127.0.0.1:8000` and open `/appointments/<id>/video/`.
- [ ] Browser Window 2 (Incognito/InPrivate): log in as `Dr. elcot` on `http://127.0.0.1:8000` and open the same `/appointments/<id>/video/`.
- [ ] Confirm both windows show the **same** unique room name (`TelemedConsult-<id>-<10-hex>`), not a static `"Telemedicine Room 3"` string.
- [ ] Confirm the chat badge shows **Green `Live`** (or **Amber `HTTP Fallback`** if running with `--noasgi`).
- [ ] Send a message from `patient1` → verify it appears immediately for `Dr. elcot` without reloading.
- [ ] Reply from `Dr. elcot` → verify it appears immediately for `patient1` without reloading.
- [ ] Refresh both pages → confirm all messages remain visible (persisted in MySQL) and no duplicates appear.
- [ ] (Optional access test) Log in as a different patient/doctor → confirm `/appointments/<id>/video/` returns `404` and `/appointments/<id>/video/chat/` returns `403`.
