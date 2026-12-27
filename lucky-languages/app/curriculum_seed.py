"""Idempotent seed for the academy CEFR curriculum and its immersive learning scenes.

All generated records remain private drafts until an academy administrator completes review.
"""
from __future__ import annotations
import json
import os
import sqlite3
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATA_FILE = BASE / "curriculum_seed.json"
EXPANSION_FILE = BASE / "curriculum_cefr_expansion.json"
SCENE_META = {
    "classroom": {"name": "La salle de classe", "setting": "Classroom", "mission": "Meet a classmate and find the learning materials.", "features": ["teacher", "desk", "board", "books"]},
    "cafe": {"name": "Le café", "setting": "Café", "mission": "Order a drink and a meal politely.", "features": ["counter", "tables", "menu", "cups"]},
    "market": {"name": "Le marché", "setting": "Market", "mission": "Buy produce, ask quantities and confirm the total.", "features": ["stalls", "fruit", "scales", "basket"]},
    "city": {"name": "La ville", "setting": "City street", "mission": "Ask for and follow simple directions.", "features": ["street", "crossing", "signs", "buildings"]},
    "hotel": {"name": "L'hôtel", "setting": "Hotel reception", "mission": "Check in and confirm a room reservation.", "features": ["reception", "lobby", "key", "luggage"]},
    "station": {"name": "La gare", "setting": "Railway station", "mission": "Explain a problem and ask staff for assistance.", "features": ["platform", "clock", "signs", "information desk"]},
}

def seed_curriculum(db_path: str | Path | None = None) -> dict:
    path = Path(db_path or os.getenv("LUCKY_DB_PATH", BASE / "lucky.db"))
    records = json.loads(DATA_FILE.read_text(encoding="utf-8")) + json.loads(EXPANSION_FILE.read_text(encoding="utf-8"))
    db = sqlite3.connect(path, timeout=30)
    db.row_factory = sqlite3.Row
    created_courses = created_lessons = 0
    try:
        db.execute("""
          CREATE TABLE IF NOT EXISTS learning_scenes(
            id INTEGER PRIMARY KEY,
            course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE CASCADE,
            lesson_id INTEGER NOT NULL REFERENCES lessons(id) ON DELETE CASCADE,
            scene_key TEXT NOT NULL,
            scene_name TEXT NOT NULL,
            mission TEXT NOT NULL,
            UNIQUE(lesson_id)
          )
        """)
        for course in records:
            existing = db.execute(
                "SELECT id FROM courses WHERE language_code=? AND title=?",
                (course["language_code"], course["title"]),
            ).fetchone()
            if existing:
                course_id = existing["id"]
            else:
                cur = db.execute(
                    """INSERT INTO courses(language_code,title,level,description,published,review_status,content_version)
                       VALUES(?,?,?,?,0,'draft',1)""",
                    (course["language_code"], course["title"], course["level"], course["description"]),
                )
                course_id = cur.lastrowid
                created_courses += 1
            for position, lesson in enumerate(course["lessons"], 1):
                title, body, exercise, answer, scene_key = lesson
                found = db.execute(
                    "SELECT id FROM lessons WHERE course_id=? AND position=?",
                    (course_id, position),
                ).fetchone()
                if found:
                    lesson_id = found["id"]
                else:
                    cur = db.execute(
                        """INSERT INTO lessons(course_id,title,body,exercise,answer,position,review_status,content_version)
                           VALUES(?,?,?,?,?,?, 'draft',1)""",
                        (course_id, title, body, exercise, answer, position),
                    )
                    lesson_id = cur.lastrowid
                    created_lessons += 1
                scene = SCENE_META[scene_key]
                db.execute(
                    """INSERT OR IGNORE INTO learning_scenes(course_id,lesson_id,scene_key,scene_name,mission)
                       VALUES(?,?,?,?,?)""",
                    (course_id, lesson_id, scene_key, scene["name"], scene["mission"]),
                )
            # Never silently publish authored content. An educator must verify it.
            db.execute("UPDATE courses SET published=0,review_status='draft' WHERE id=? AND review_status<>'approved'", (course_id,))
        db.commit()
        return {"courses_created": created_courses, "lessons_created": created_lessons, "courses_in_catalogue": len(records), "lessons_in_catalogue": sum(len(x["lessons"]) for x in records), "publication": "draft_pending_teacher_review"}
    finally:
        db.close()
