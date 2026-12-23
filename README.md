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

### 2. Frontend Setup (React + Vite)
Open a separate terminal:
```powershell
cd frontend
npm install
npm run dev
```
Frontend runs at: `http://localhost:5173`
