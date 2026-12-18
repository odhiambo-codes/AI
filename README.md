# NEXORA AI

A zero-cost-first, local-development starter for an all-in-one AI workspace.

## Included in this build

- React + Vite frontend with a premium dark blue/purple interface
- Django REST Framework backend
- Registration, login, logout and current-user endpoints
- Chat conversations and message history
- Daily message quotas based on subscription plans
- Plan listing and current subscription display
- Django admin for users, plans, subscriptions, usage and conversations
- Optional local AI responses through Ollama
- SQLite by default for the easiest first run; PostgreSQL configuration is supported
- No paid API keys required for local development

## Important scope note

This is the first runnable foundation, not a finished commercial platform. Google OAuth, real payment processing, document parsing, web research, advanced coding tools, production deployment hardening, automated tests and database migrations beyond Django's generated migrations are intentionally left for later phases. Payment upgrades are not simulated as successful purchases in this build. The administrator can assign plans from Django admin.

## Requirements

- Windows 10/11
- Python 3.11 or newer (use a Python version supported by your installed Django)
- Node.js LTS and npm
- Git
- Optional: PostgreSQL
- Optional: Ollama for local AI

## 1. Backend setup (Windows PowerShell)

Open PowerShell in the project folder:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py migrate
python manage.py seed_plans
python manage.py createsuperuser
python manage.py runserver
```

Backend: http://127.0.0.1:8000  
Django admin: http://127.0.0.1:8000/admin/

If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```
Then activate the environment again.

## 2. Frontend setup

Open a second PowerShell window:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Frontend: http://localhost:5173

## 3. Optional local AI with Ollama

Install Ollama from https://ollama.com, then in a terminal:

```powershell
ollama pull qwen2.5:1.5b
ollama serve
```

The backend `.env` defaults to:
```env
AI_PROVIDER=ollama
OLLAMA_URL=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:1.5b
```

If Ollama is not installed or running, set `AI_PROVIDER=demo` in `backend/.env`. Demo mode returns a clearly labelled development response and does not call an AI model.

Note: local model speed depends on your computer. An 8 GB RAM machine may need a small quantized model and patience. The first model download requires internet and disk space.

## 4. PostgreSQL (optional)

SQLite is the default so the project runs without database installation. To use PostgreSQL, create a database and update `backend/.env`:

```env
DB_ENGINE=postgres
DB_NAME=nexora
DB_USER=postgres
DB_PASSWORD=your_local_postgres_password
DB_HOST=127.0.0.1
DB_PORT=5432
```

Then install the PostgreSQL driver:
```powershell
pip install "psycopg[binary]>=3.2"
```

Run migrations again:
```powershell
python manage.py migrate
```

Never commit real passwords or secret keys to GitHub.

## 5. GitHub

Create an empty GitHub repository, then from the project root:

```powershell
git init
git add .
git commit -m "Initial NEXORA AI foundation"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

The `.gitignore` excludes virtual environments, local databases, environment files, node modules and build outputs.

## 6. Admin and plans

1. Open http://127.0.0.1:8000/admin/
2. Sign in using the superuser created with `createsuperuser`.
3. Manage users, subscription plans, subscriptions, daily usage and conversations.
4. New users receive the Free plan automatically.
5. Usage limits are enforced by the backend, not just the browser.

The initial plans and daily quotas are starter defaults and can be edited in Django admin. Message counts are a simple first-stage quota; later we should add token-based limits, model-specific costs, rate limiting and billing reconciliation.

## Security notes before public launch

- Set `DEBUG=False` and a strong unique `SECRET_KEY`.
- Configure `ALLOWED_HOSTS` and CORS for the real domain.
- Use HTTPS.
- Add email verification and password reset.
- Add Google OAuth only after creating a Google Cloud OAuth client.
- Review privacy policy, data retention and user consent.
- Do not expose the Django admin to ordinary users.
- Do not run Ollama publicly without a secure backend boundary.
