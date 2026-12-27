"""Production-oriented email verification, password recovery and login throttling."""
from __future__ import annotations
import hashlib, hmac, os, re, secrets, smtplib, sqlite3
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request, Header
from pydantic import BaseModel, Field, field_validator

router = APIRouter(prefix="/api/auth", tags=["authentication"])
DB_PATH = Path(os.getenv("LUCKY_DB_PATH", str(Path(__file__).resolve().parent / "lucky.db")))
TOKEN_TTL_HOURS = 24
PASSWORD_ITERATIONS = 310_000

def now_utc():
    return datetime.now(timezone.utc)

def connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db

def initialize_auth_schema(db_path=None):
    global DB_PATH
    if db_path is not None:
        DB_PATH = Path(db_path)
    db = connect()
    try:
        columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
        if "email" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN email TEXT")
        if "email_verified" not in columns:
            db.execute("ALTER TABLE users ADD COLUMN email_verified INTEGER NOT NULL DEFAULT 0")
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_users_email ON users(email) WHERE email IS NOT NULL AND email <> ''")
        db.executescript("""
        CREATE TABLE IF NOT EXISTS email_verification_tokens(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires_at TEXT NOT NULL,consumed_at TEXT);
        CREATE INDEX IF NOT EXISTS ix_email_verification_user ON email_verification_tokens(user_id);
        CREATE TABLE IF NOT EXISTS password_reset_tokens(token_hash TEXT PRIMARY KEY,user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,expires_at TEXT NOT NULL,consumed_at TEXT);
        CREATE INDEX IF NOT EXISTS ix_password_reset_user ON password_reset_tokens(user_id);
        CREATE TABLE IF NOT EXISTS auth_login_attempts(identity TEXT PRIMARY KEY,failures INTEGER NOT NULL DEFAULT 0,window_started TEXT NOT NULL,locked_until TEXT);
        """)
        db.commit()
    finally:
        db.close()

def digest(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def hash_password(password):
    salt = secrets.token_bytes(16)
    value = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS)
    return f"{salt.hex()}\u0024{PASSWORD_ITERATIONS}\u0024{value.hex()}"

def verify_password(password, stored):
    try:
        parts = stored.split("$")
        if len(parts) == 3:
            salt_hex, rounds, expected = parts
            iterations = int(rounds)
        elif len(parts) == 2:
            salt_hex, expected = parts
            iterations = 180_000
        else:
            return False
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), iterations).hex()
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False

def public_url(path, token):
    base = os.getenv("APP_PUBLIC_URL", "").rstrip("/")
    if not base:
        raise HTTPException(503, "APP_PUBLIC_URL doit être configurée pour les liens de compte.")
    return f"{base}{path}?token={token}"

def send_transactional_email(to_address, subject, body):
    host, username, password, sender = (os.getenv(k) for k in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "MAIL_FROM"))
    if not all((host, username, password, sender)):
        raise HTTPException(503, "Le service d’e-mail transactionnel n’est pas configuré.")
    message = EmailMessage()
    message["Subject"], message["From"], message["To"] = subject, sender, to_address
    message.set_content(body)
    port = int(os.getenv("SMTP_PORT", "587"))
    timeout = float(os.getenv("SMTP_TIMEOUT_SECONDS", "15"))
    try:
        if os.getenv("SMTP_USE_SSL", "false").lower() == "true":
            with smtplib.SMTP_SSL(host, port, timeout=timeout) as server:
                server.login(username, password)
                server.send_message(message)
        else:
            with smtplib.SMTP(host, port, timeout=timeout) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(username, password)
                server.send_message(message)
    except (OSError, smtplib.SMTPException) as exc:
        raise HTTPException(503, "Impossible de joindre le service d’e-mail. Réessayez plus tard.") from exc

class RegisterPayload(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str = Field(min_length=12, max_length=128)
    email: str | None = Field(default=None, max_length=320)
    @field_validator("email")
    @classmethod
    def validate_email(cls, value):
        if value is None or not value.strip():
            return None
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Adresse e-mail invalide.")
        return value

class LoginPayload(BaseModel):
    username: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=128)
class ForgotPasswordPayload(BaseModel):
    email: str = Field(min_length=5, max_length=320)
class ResetPasswordPayload(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=12, max_length=128)

def issue_session(db, user_id):
    token = secrets.token_urlsafe(40)
    db.execute("INSERT INTO sessions(token_hash,user_id) VALUES(?,?)", (digest(token), user_id))
    return token

def identity(request, username):
    remote = request.client.host if request.client else "unknown"
    return hashlib.sha256(f"{remote}|{username.strip().lower()}".encode()).hexdigest()

def check_lock(db, key):
    row = db.execute("SELECT locked_until FROM auth_login_attempts WHERE identity=?", (key,)).fetchone()
    if row and row["locked_until"] and datetime.fromisoformat(row["locked_until"]) > now_utc():
        raise HTTPException(429, "Trop de tentatives. Réessayez dans quelques minutes.")

def record_failure(db, key):
    now = now_utc()
    row = db.execute("SELECT failures,window_started FROM auth_login_attempts WHERE identity=?", (key,)).fetchone()
    if not row or now - datetime.fromisoformat(row["window_started"]) > timedelta(minutes=15):
        failures, started = 1, now.isoformat()
    else:
        failures, started = int(row["failures"]) + 1, row["window_started"]
    locked = (now + timedelta(minutes=15)).isoformat() if failures >= 5 else None
    db.execute("INSERT INTO auth_login_attempts(identity,failures,window_started,locked_until) VALUES(?,?,?,?) ON CONFLICT(identity) DO UPDATE SET failures=excluded.failures,window_started=excluded.window_started,locked_until=excluded.locked_until", (key, failures, started, locked))

@router.post("/register", status_code=201)
def register(payload: RegisterPayload):
    email = payload.email
    if os.getenv("REQUIRE_EMAIL_VERIFICATION", "false").lower() == "true" and not email:
        raise HTTPException(422, "Une adresse e-mail est obligatoire pour créer un compte.")
    if email and not all(os.getenv(k) for k in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "MAIL_FROM", "APP_PUBLIC_URL")):
        raise HTTPException(503, "Configurez le service e-mail et APP_PUBLIC_URL avant l’inscription par e-mail.")
    db = connect()
    try:
        if email and db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
            raise HTTPException(409, "Cette adresse e-mail est déjà associée à un compte.")
        try:
            cur = db.execute("INSERT INTO users(full_name,username,password_hash,role,email,email_verified) VALUES(?,?,?,'student',?,?)", (payload.full_name.strip(), payload.username.lower(), hash_password(payload.password), email, 0 if email else 1))
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "Nom d’utilisateur déjà utilisé.") from exc
        user_id = cur.lastrowid
        if email:
            raw = secrets.token_urlsafe(40)
            db.execute("INSERT INTO email_verification_tokens(token_hash,user_id,expires_at) VALUES(?,?,?)", (digest(raw), user_id, (now_utc() + timedelta(hours=TOKEN_TTL_HOURS)).isoformat()))
            send_transactional_email(email, "Vérifiez votre adresse e-mail — Vanelle Academy", "Bienvenue sur Vanelle Academy. Vérifiez votre adresse : " + public_url("/api/auth/verify-email", raw) + "\nCe lien expire dans 24 heures.")
            db.commit()
            return {"message": "Compte créé. Consultez votre boîte e-mail pour vérifier votre adresse avant de vous connecter.", "verification_required": True}
        token = issue_session(db, user_id)
        db.commit()
        return {"access_token": token, "token_type": "bearer", "expires_in": 604800, "user": {"id": user_id, "full_name": payload.full_name.strip(), "username": payload.username.lower(), "role": "student", "email_verified": True}}
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()

@router.post("/login")
def login(payload: LoginPayload, request: Request):
    db = connect()
    key = identity(request, payload.username)
    try:
        check_lock(db, key)
        row = db.execute("SELECT * FROM users WHERE username=?", (payload.username.lower(),)).fetchone()
        if not row or not verify_password(payload.password, row["password_hash"]):
            record_failure(db, key)
            db.commit()
            raise HTTPException(401, "Identifiants incorrects.")
        if row["email"] and not row["email_verified"]:
            raise HTTPException(403, "Vérifiez votre adresse e-mail avant de vous connecter.")
        db.execute("DELETE FROM auth_login_attempts WHERE identity=?", (key,))
        if len(row["password_hash"].split("$")) == 2:
            db.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(payload.password), row["id"]))
        token = issue_session(db, row["id"])
        db.commit()
        return {"access_token": token, "token_type": "bearer", "expires_in": 604800, "user": {"id": row["id"], "full_name": row["full_name"], "username": row["username"], "role": row["role"], "email_verified": bool(row["email_verified"])}}
    finally:
        db.close()

@router.get("/verify-email")
def verify_email(token: str):
    db = connect()
    try:
        row = db.execute("SELECT * FROM email_verification_tokens WHERE token_hash=?", (digest(token),)).fetchone()
        if not row or row["consumed_at"] or datetime.fromisoformat(row["expires_at"]) <= now_utc():
            raise HTTPException(400, "Lien de vérification invalide ou expiré.")
        db.execute("UPDATE users SET email_verified=1 WHERE id=?", (row["user_id"],))
        db.execute("DELETE FROM email_verification_tokens WHERE user_id=?", (row["user_id"],))
        db.commit()
        return {"verified": True, "message": "Adresse vérifiée. Vous pouvez maintenant vous connecter."}
    finally:
        db.close()

@router.post("/password/forgot", status_code=202)
def forgot_password(payload: ForgotPasswordPayload):
    if not all(os.getenv(k) for k in ("SMTP_HOST", "SMTP_USERNAME", "SMTP_PASSWORD", "MAIL_FROM", "APP_PUBLIC_URL")):
        raise HTTPException(503, "Le service de récupération par e-mail n’est pas configuré.")
    db = connect()
    try:
        row = db.execute("SELECT id,email,email_verified FROM users WHERE email=?", (payload.email.strip().lower(),)).fetchone()
        if row and row["email_verified"]:
            raw = secrets.token_urlsafe(40)
            db.execute("INSERT INTO password_reset_tokens(token_hash,user_id,expires_at) VALUES(?,?,?)", (digest(raw), row["id"], (now_utc() + timedelta(hours=1)).isoformat()))
            send_transactional_email(row["email"], "Réinitialisation du mot de passe — Vanelle Academy", "Utilisez ce lien valable une heure : " + public_url("/", raw))
        db.commit()
        return {"message": "Si cette adresse correspond à un compte vérifié, un e-mail de réinitialisation a été envoyé."}
    finally:
        db.close()

@router.post("/password/reset")
def reset_password(payload: ResetPasswordPayload):
    db = connect()
    try:
        row = db.execute("SELECT * FROM password_reset_tokens WHERE token_hash=?", (digest(payload.token),)).fetchone()
        if not row or row["consumed_at"] or datetime.fromisoformat(row["expires_at"]) <= now_utc():
            raise HTTPException(400, "Lien de réinitialisation invalide ou expiré.")
        db.execute("UPDATE users SET password_hash=? WHERE id=?", (hash_password(payload.new_password), row["user_id"]))
        db.execute("DELETE FROM sessions WHERE user_id=?", (row["user_id"],))
        db.execute("DELETE FROM password_reset_tokens WHERE user_id=?", (row["user_id"],))
        db.commit()
        return {"reset": True, "message": "Mot de passe modifié. Reconnectez-vous."}
    finally:
        db.close()

@router.post("/logout")
def logout(authorization: str | None = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Authentification requise.")
    db = connect()
    try:
        db.execute("DELETE FROM sessions WHERE token_hash=?", (digest(authorization[7:].strip()),))
        db.commit()
        return {"ok": True}
    finally:
        db.close()
