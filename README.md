# PUSTAK 📚

**PUSTAK** is a hyper-local book rental and delivery platform that connects readers with nearby local libraries.

---

## 🗂️ Project Structure

```text
PUSTAK/
├── backend/                  # Python + FastAPI REST API
│   ├── app/
│   │   ├── api/              # API router and versioned endpoints
│   │   ├── core/             # Configuration, security, settings
│   │   ├── db/               # Database connection and session
│   │   ├── models/           # SQLAlchemy database models
│   │   ├── schemas/          # Pydantic request & response schemas
│   │   ├── services/         # Business logic
│   │   ├── uploads/          # Local media storage
│   │   └── main.py           # Application entrypoint & routes
│   ├── tests/                # Automated tests (pytest)
│   ├── requirements.txt      # Python dependencies
│   └── .env.example          # Environment variables template
│
├── frontend/                 # React + Vite + TypeScript web app
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── pages/            # View pages (Reader, Library, Delivery, Admin)
│   │   ├── services/         # API client & HTTP calls
│   │   ├── hooks/            # Custom React hooks
│   │   ├── types/            # TypeScript interfaces
│   │   ├── App.tsx           # Root UI component
│   │   └── main.tsx          # Frontend entrypoint
│   └── package.json          # Node dependencies & scripts
│
└── .gitignore                # Git exclusions (credentials, node_modules, venv)
```

---

## 🚀 Getting Started (Windows)

### 1. Backend Setup (FastAPI)
Open a terminal in the project root:
```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API runs at: `http://127.0.0.1:8000`  
Interactive Swagger Documentation: `http://127.0.0.1:8000/docs`

To enable the admin library review screen, set `BOOTSTRAP_ADMIN_EMAIL` and `BOOTSTRAP_ADMIN_PASSWORD` in `backend/.env` before the first backend start. The account is created only if that email is not already registered. New library registrations remain pending until an admin approves them.

New rental handover codes are derived from `SECRET_KEY` and the rental ID. Keep the key stable while rentals are in progress, since changing it invalidates their codes. Older rentals continue to use their existing stored codes.

Login attempts are limited across both sign-in endpoints. Five failed attempts for an email and client address, or thirty failures from one address, trigger a 15-minute lockout. When deploying behind a reverse proxy, configure trusted proxy addresses so the application receives the real client address.

Users can change their password from Profile. Changing it invalidates existing sessions on all devices. This update also requires users with tokens issued before the update to sign in again. New passwords are limited to 72 UTF-8 bytes for bcrypt compatibility.

Profile editing supports name, phone, address and coordinates. Users can enter coordinates or grant browser location access. Changing an address without supplying coordinates clears the previous coordinates. Existing rental delivery addresses remain unchanged.

The Notifications screen shows rental progress to readers and alerts library owners about new requests and returned books awaiting inspection. The unread badge refreshes every 30 seconds while signed in. Notifications are stored in the database and can be marked read individually or together. Email and push delivery are not enabled.

Password recovery requires SMTP settings in `backend/.env`. Set `FRONTEND_BASE_URL` to the public HTTPS website address and configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM` and, when required, `SMTP_USERNAME` and `SMTP_PASSWORD`. Use `SMTP_USE_SSL=True` for implicit TLS or leave it false for STARTTLS. Reset links expire after 30 minutes and can be used once. Without SMTP configured, recovery returns an unavailable message. Email delivery is attempted in the background and failures are logged without reset links.

Library owners can edit listing details from their dashboard. Name and location changes return approved listings to admin review. Location changes are blocked while rentals remain open. Suspended listings stay suspended after owner edits. Admin reviews require the latest listing version and reject stale decisions.

Email verification uses the same SMTP configuration as password recovery. Set `REQUIRE_VERIFIED_EMAIL=True` to require verification at registration and sign-in. Links expire after 24 hours. Before enabling enforcement, configure SMTP and have existing users, including administrators, request and complete verification from Profile or the sign-in screen. Existing unverified sessions will lose access when enforcement is enabled. The default is off for local development.

### 2. Frontend Setup (React + Vite)
Open a separate terminal:
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs at: `http://localhost:5173`

## Local demo catalog

The optional demo adds 16 fictional books with original illustrated covers, four approved Delhi-area libraries, inventory and local reader, owner and courier accounts. Demo records are clearly labeled and should not be used as real listings.

From the backend directory with the Python environment activated, run `python generate_demo_covers.py` to regenerate the included artwork if needed. Run `python seed_demo.py` to preview the plan and `python seed_demo.py --apply` to add it to the existing local SQLite development database. The command backs up the database to the ignored `backend/backups` directory first. It refuses remote databases and production settings. It prints a random password only for newly created demo accounts. Reruns preserve existing accounts and records.

## Automated checks

From `backend`, run `python -m pytest -q`. The test setup always uses a temporary SQLite database, even if `DATABASE_URL` points to your local database. From `frontend`, run `npm ci` and `npm run build`. GitHub Actions runs both checks on pushes to `main` and pull requests.

For browser checks, activate the backend Python environment and install the frontend dependencies with `npm ci`. From `frontend`, run `npx playwright install chromium` and `npm run test:e2e`. The test starts a separate API on port 8765 and a production preview on port 5174 using a temporary database. Ports must be free. To use an installed Edge browser on Windows, set `$env:PLAYWRIGHT_BROWSER_CHANNEL='msedge'` before running the test. CI runs the same journey with Chromium.

## Container deployment

The container setup runs the website, API and PostgreSQL together. Docker with Compose is required. From the project root, copy `compose.env.example` to `compose.env`. Generate separate random hexadecimal values for `PUSTAK_DB_PASSWORD` and `PUSTAK_SECRET_KEY` using `python -c "import secrets; print(secrets.token_hex(32))"` twice. The database password must be URL-safe because it is included in the connection URL. Keep `compose.env` private.

Run `docker compose --env-file compose.env up --build -d`. Open `http://127.0.0.1:8080`. Check service status with `docker compose --env-file compose.env ps` and logs with `docker compose --env-file compose.env logs`. Stop services with `docker compose --env-file compose.env down`. The named database volume persists across stops.

The web port is bound to localhost. For public hosting, place a TLS reverse proxy in front of it and set `PUSTAK_FRONTEND_URL` to the public HTTPS address. Set `PUSTAK_TRUSTED_INGRESS_CIDR` to the actual trusted proxy address or narrow network as seen by the web container. The proxy must supply the real client address in `X-Forwarded-For`. Never trust arbitrary client networks. Configure SMTP and email verification as needed. Arrange database backups and monitoring before launch. Payments and refunds remain simulated. The container setup alone does not provide payment processing or public TLS.

GitHub Actions also builds and starts the containers for a readiness check. The API documentation is disabled in the container configuration.

## Razorpay sandbox checkout

The default checkout remains simulated. To try the sandbox, set `PAYMENT_MODE=razorpay_test`, `RAZORPAY_TEST_KEY_ID`, `RAZORPAY_TEST_KEY_SECRET` and `RAZORPAY_TEST_WEBHOOK_SECRET` in the backend environment. Only `rzp_test_` key IDs are accepted. Configure automatic capture and a `payment.captured` webhook pointing to `/api/v1/payments/razorpay-test-webhook` on a publicly reachable HTTPS deployment. Use the same webhook secret in the provider dashboard and backend. Never commit credentials.

The server verifies the checkout signature and fetches captured payment details before creating a rental. Captured payments that cannot be fulfilled and test refunds after cancellation or inspection appear in the admin review screen. Refunds must be processed manually in the Razorpay test dashboard and are not reconciled automatically. Live payments are unsupported. Provider integration was tested with mocks; a real sandbox transaction still requires test credentials and a reachable webhook.

Provider references include the [standard checkout integration](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps) and [webhook validation guidance](https://razorpay.com/docs/webhooks).
