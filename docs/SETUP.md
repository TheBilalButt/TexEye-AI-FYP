# Installation and setup

## 1. Requirements

| Tool | Version | Used for |
|---|---|---|
| Python | 3.12 (3.11+ works) | back-end, seed, tests, AI scripts |
| PostgreSQL | 16 | database |
| Node.js | 20 LTS or 22 | web app, mobile app, shared package |
| Android phone | Android 8+ with a camera | Floor Operator app |
| Android Studio **or** an Expo account (EAS) | current | building the APK |

All machines must be on the same local network (mill Wi-Fi in production). No cloud service is used.

## 2. Database

```bash
sudo -u postgres psql -c "CREATE USER texeye WITH PASSWORD 'choose-a-password';"
sudo -u postgres psql -c "CREATE DATABASE texeye OWNER texeye;"
# for the integration tests against PostgreSQL (optional):
sudo -u postgres psql -c "CREATE DATABASE texeye_test OWNER texeye;"
```

## 3. Back-end

```bash
cd backend
python3.12 -m venv .venv
. .venv/bin/activate                 # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
```

Edit `.env`:

| Variable | Meaning |
|---|---|
| `TEXEYE_DATABASE_URL` | `postgresql+psycopg://texeye:<password>@localhost:5432/texeye` |
| `TEXEYE_SEED_ADMIN_PASSWORD` | first Administrator password (used once by the seed; then change it in the app) |
| `TEXEYE_SESSION_IDLE_MINUTES` | idle time-out (NFR-SEC-04, To Be Confirmed; default 30) |
| `TEXEYE_PASSWORD_MIN_LENGTH` | password rule (UC-29, To Be Confirmed; default 8) |
| `TEXEYE_COOKIE_SECURE` | `true` when served over HTTPS (production) |
| `TEXEYE_CORS_ORIGINS` | only needed if the web app is served from another origin |
| `TEXEYE_QUALITY_VALUES_CONFIRMED` | keep `false` until the mill confirms defect types and rule values |

```bash
alembic upgrade head                 # creates the tables
python -m seed.seed                  # roles + permissions, Administrator, 2 machines, demo defect types, rules v1
# optional demo accounts for each role (password from TEXEYE_SEED_DEMO_PASSWORD):
python -m seed.seed --demo-accounts
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

* Interactive API documentation: `http://<server-ip>:8000/docs`
* Health check: `http://<server-ip>:8000/api/health`
* The seed never creates rolls, inspections or results.

## 4. Web application

From the repository root (npm workspaces install `shared`, `web` and `mobile` together):

```bash
npm install
npm run web          # Vite dev server on http://localhost:5173, proxies /api to :8000
```

To use another API address in development: `TEXEYE_API_URL=http://192.168.1.10:8000 npm run web`.

Production build: `npm run build -w web` → serve `web/dist/` and the API **from the same origin**
(for example Nginx: `/` → `web/dist`, `/api` → `http://127.0.0.1:8000`) with HTTPS, and set
`TEXEYE_COOKIE_SECURE=true`. The session cookie is `HttpOnly` and `SameSite=Strict`.

## 5. Android app (Floor Operator)

1. Find the server's address on the local network (e.g. `192.168.1.10`).
2. Either set it in `mobile/app.json` → `expo.extra.apiUrl`, or set it later in the app with
   **Server** on the sign-in screen.
3. Run on a phone connected by USB (Android Studio + SDK installed):

   ```bash
   cd mobile
   npx expo run:android
   ```

   Expo Go cannot be used for the release build because of the camera and secure-store plugins;
   `expo run:android` makes a development build.
4. Build an installable APK without Android Studio (needs a free Expo account):

   ```bash
   npm install -g eas-cli
   cd mobile && eas login && npm run build:apk      # profile "preview" in eas.json → .apk
   ```

`usesCleartextTraffic` is enabled so the app can reach `http://` on the local network during
development. For production put the API behind HTTPS (NFR-SEC-03) and remove that setting.

## 6. Running the tests

```bash
cd backend && . .venv/bin/activate
pytest tests/unit                    # pure business rules, no database
pytest tests/integration             # real API + SQLite temp database
TEXEYE_TEST_DATABASE_URL=postgresql+psycopg://texeye:<pw>@localhost:5432/texeye_test pytest tests/integration
npm run typecheck                    # web and mobile TypeScript (from the repository root)
```

See `docs/TESTING.md` for the full test record.

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| Phone shows "Cannot reach the TexEye AI server" | Phone and server on the same Wi-Fi; server started with `--host 0.0.0.0`; firewall allows port 8000; correct address under **Server**. |
| Web sign-in works but every action says "Request rejected" | The web app must be served from the same origin as `/api` (use the Vite proxy or a reverse proxy). |
| "Set TEXEYE_SEED_ADMIN_PASSWORD" | Add it to `backend/.env`, then run the seed again. |
| Operator cannot sign in on the web | By design: Floor Operators use the mobile app (UC-07). |
