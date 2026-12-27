# Academy API

FastAPI service foundation for Lucky Languages Academy.

## Requirements
- Python 3.12+
- PostgreSQL 15+
- SMTP credentials for verification and recovery email delivery

## Configuration
Copy `.env.example` to `.env` locally and provide real values. Never commit secrets.
Required settings: `DATABASE_URL`, `JWT_SECRET`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `MAIL_FROM`, and `PUBLIC_APP_URL`.

## Run
```bash
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API health endpoint does not require a database. Auth endpoints require a reachable PostgreSQL database and configured email delivery. They must return a configuration/service error when dependencies are missing; they must never simulate a successful email.
