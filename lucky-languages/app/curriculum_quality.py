"""Human-reviewed curriculum authoring and publication gate."""
from __future__ import annotations
import re, sqlite3
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from .main import DB_PATH, db_session, require_roles

router = APIRouter(prefix="/api/admin/curriculum", tags=["curriculum review"])

def initialize_curriculum_quality(db_path: str | Path | None = None):
    path = Path(db_path or DB_PATH)
    db = sqlite3.connect(path, timeout=20)
    try:
        db.row_factory = sqlite3.Row
        course_columns = {r["name"] for r in db.execute("PRAGMA table_info(courses)")}
        for name, ddl in {
            "review_status": "TEXT NOT NULL DEFAULT 'review_required'",
            "reviewer_id": "INTEGER",
            "reviewed_at": "TEXT",
            "review_notes": "TEXT",
            "content_version": "INTEGER NOT NULL DEFAULT 1",
        }.items():
            if name not in course_columns:
                db.execute(f"ALTER TABLE courses ADD COLUMN {name} {ddl}")
        lesson_columns = {r["name"] for r in db.execute("PRAGMA table_info(lessons)")}
        for name, ddl in {
            "review_status": "TEXT NOT NULL DEFAULT 'review_required'",
            "content_version": "INTEGER NOT NULL DEFAULT 1",
            "reviewed_at": "TEXT",
        }.items():
            if name not in lesson_columns:
                db.execute(f"ALTER TABLE lessons ADD COLUMN {name} {ddl}")
        db.execute("CREATE INDEX IF NOT EXISTS ix_courses_review_status ON courses(review_status,published)")
        db.execute("CREATE INDEX IF NOT EXISTS ix_lessons_review_status ON lessons(review_status,course_id)")
        db.commit()
    finally:
        db.close()

class CourseDraft(BaseModel):
    language_code: str = Field(min_length=2, max_length=12, pattern=r"^[a-zA-Z0-9-]+$")
    title: str = Field(min_length=5, max_length=180)
    level: str = Field(pattern=r"^(PRE-A1|A1|A2|B1|B2|C1|C2)$")
    description: str = Field(min_length=40, max_length=3000)

class LessonDraft(BaseModel):
    title: str = Field(min_length=8, max_length=180)
    body: str = Field(min_length=120, max_length=12000)
    exercise: str = Field(min_length=15, max_length=2000)
    answer: str = Field(min_length=1, max_length=2000)
    position: int = Field(ge=1, le=10000)

class ReviewDecision(BaseModel):
    decision: str = Field(pattern=r"^(approve|reject)$")
    notes: str = Field(min_length=30, max_length=3000)

@router.post("/courses", status_code=201)
def create_course(payload: CourseDraft, user=Depends(require_roles("admin"))):
    with db_session() as db:
        cur = db.execute(
            "INSERT INTO courses(language_code,title,level,description,published,review_status,content_version) VALUES(?,?,?,?,0,'draft',1)",
            (payload.language_code.lower(), payload.title.strip(), payload.level, payload.description.strip()),
        )
        course_id = cur.lastrowid
        db.execute(
            "INSERT INTO audit_log(actor_id,action,detail) VALUES(?,?,?)",
            (user["id"], "curriculum_course_created", f"course_id={course_id};language={payload.language_code};level={payload.level}"),
        )
    return {"id": course_id, "review_status": "draft", "published": False}

@router.post("/courses/{course_id}/lessons", status_code=201)
def add_lesson(course_id: int, payload: LessonDraft, user=Depends(require_roles("admin"))):
    with db_session() as db:
        course = db.execute("SELECT id,review_status FROM courses WHERE id=?", (course_id,)).fetchone()
        if not course:
            raise HTTPException(404, "Parcours introuvable.")
        if course["review_status"] == "approved":
            raise HTTPException(409, "Un parcours publié doit être dépublié et soumis à une nouvelle version avant modification.")
        try:
            cur = db.execute(
                "INSERT INTO lessons(course_id,title,body,exercise,answer,position,review_status,content_version) VALUES(?,?,?,?,?,?, 'draft',1)",
                (course_id, payload.title.strip(), payload.body.strip(), payload.exercise.strip(), payload.answer.strip(), payload.position),
            )
        except sqlite3.IntegrityError as exc:
            raise HTTPException(409, "Une leçon occupe déjà cette position.") from exc
        db.execute("UPDATE courses SET review_status='draft',published=0 WHERE id=?", (course_id,))
        db.execute(
            "INSERT INTO audit_log(actor_id,action,detail) VALUES(?,?,?)",
            (user["id"], "curriculum_lesson_created", f"course_id={course_id};lesson_id={cur.lastrowid}"),
        )
    return {"id": cur.lastrowid, "course_id": course_id, "review_status": "draft"}

@router.get("/queue")
def review_queue(user=Depends(require_roles("admin"))):
    with db_session() as db:
        rows = db.execute(
            "SELECT c.id,c.language_code,c.title,c.level,c.description,c.review_status,c.content_version,COUNT(l.id) AS lesson_count "
            "FROM courses c LEFT JOIN lessons l ON l.course_id=c.id "
            "WHERE c.review_status <> 'approved' GROUP BY c.id ORDER BY c.id DESC"
        ).fetchall()
    return {"items": [dict(r) for r in rows]}

@router.post("/courses/{course_id}/review")
def review_course(course_id: int, payload: ReviewDecision, user=Depends(require_roles("admin"))):
    with db_session() as db:
        course = db.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()
        if not course:
            raise HTTPException(404, "Parcours introuvable.")
        lessons = db.execute(
            "SELECT title,body,exercise,answer FROM lessons WHERE course_id=? ORDER BY position,id", (course_id,)
        ).fetchall()
        if payload.decision == "approve":
            if len(lessons) < 5:
                raise HTTPException(422, "Un parcours doit contenir au moins cinq leçons avant la revue.")
            titles = [re.sub(r"\s+", " ", r["title"]).strip().casefold() for r in lessons]
            exercises = [re.sub(r"\s+", " ", r["exercise"]).strip().casefold() for r in lessons]
            bodies = [re.sub(r"\s+", " ", r["body"]).strip().casefold() for r in lessons]
            if len(set(titles)) < 5 or len(set(exercises)) < 5 or len(set(bodies)) < 5:
                raise HTTPException(422, "Contenu trop répétitif : diversifiez les titres, explications et exercices.")
            if any(len(r["body"].strip()) < 120 or len(r["exercise"].strip()) < 15 or not r["answer"].strip() for r in lessons):
                raise HTTPException(422, "Chaque leçon doit contenir une explication, un exercice et un corrigé.")
            status, published = "approved", 1
            db.execute("UPDATE lessons SET review_status='approved',reviewed_at=CURRENT_TIMESTAMP WHERE course_id=?", (course_id,))
        else:
            status, published = "rejected", 0
            db.execute("UPDATE lessons SET review_status='rejected' WHERE course_id=?", (course_id,))
        db.execute(
            "UPDATE courses SET review_status=?,published=?,reviewer_id=?,reviewed_at=CURRENT_TIMESTAMP,review_notes=?,content_version=content_version+1 WHERE id=?",
            (status, published, user["id"], payload.notes.strip(), course_id),
        )
        db.execute(
            "INSERT INTO audit_log(actor_id,action,detail) VALUES(?,?,?)",
            (user["id"], "curriculum_course_reviewed", f"course_id={course_id};decision={status};lesson_count={len(lessons)}"),
        )
    return {"course_id": course_id, "review_status": status, "published": bool(published), "reviewed_by": user["id"]}
