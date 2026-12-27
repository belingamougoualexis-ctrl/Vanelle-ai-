import os, tempfile
import pytest
DB_FILE=tempfile.NamedTemporaryFile(suffix=".sqlite3",delete=False); DB_FILE.close()
os.environ["LUCKY_DB_PATH"]=DB_FILE.name
from fastapi.testclient import TestClient
from app.main import app, db_session, password_hash

@pytest.fixture()
def client():
 with TestClient(app) as c:
  with db_session() as db:
   db.execute("DELETE FROM audit_log"); db.execute("DELETE FROM email_verification_tokens"); db.execute("DELETE FROM password_reset_tokens"); db.execute("DELETE FROM auth_login_attempts"); db.execute("DELETE FROM messages"); db.execute("DELETE FROM submissions")
   db.execute("DELETE FROM assignments"); db.execute("DELETE FROM schedule"); db.execute("DELETE FROM announcements")
   db.execute("DELETE FROM resources"); db.execute("DELETE FROM lesson_progress"); db.execute("DELETE FROM difficulties"); db.execute("DELETE FROM learning_scenes"); db.execute("DELETE FROM lessons"); db.execute("DELETE FROM courses")
   db.execute("DELETE FROM exam_answers"); db.execute("DELETE FROM enrollments"); db.execute("DELETE FROM classes"); db.execute("DELETE FROM exam_attempts")
   db.execute("DELETE FROM grades"); db.execute("DELETE FROM sessions"); db.execute("DELETE FROM users")
  yield c

def register(client,username="student1",role=None):
 r=client.post("/api/auth/register",json={"full_name":"Student Example","username":username,"password":"correct-horse-battery"})
 assert r.status_code==201
 data=r.json()
 if role:
  with db_session() as db: db.execute("UPDATE users SET role=? WHERE id=?",(role,data["user"]["id"]))
 return data
def auth(token): return {"Authorization":f"Bearer {token}"}

def create_reviewed_course(client, admin_token, language_code="fr"):
    headers = auth(admin_token)
    created = client.post("/api/admin/curriculum/courses", headers=headers, json={
        "language_code": language_code,
        "title": f"Parcours {language_code} — fondamentaux",
        "level": "A1",
        "description": "Parcours progressif avec objectifs, explications, pratique contextualisée et corrections.",
    })
    assert created.status_code == 201, created.text
    course_id = created.json()["id"]
    for index in range(5):
        lesson = client.post(f"/api/admin/curriculum/courses/{course_id}/lessons", headers=headers, json={
            "title": f"Leçon {index + 1} — compétence {index + 1}",
            "body": (f"Objectif pédagogique {index + 1}. " + f"Cette explication contextualisée développe une compétence précise, présente une règle, compare plusieurs usages et propose une situation de communication différente. " * 2),
            "exercise": f"Exercice distinct {index + 1} : formule une réponse adaptée à la situation numéro {index + 1}.",
            "answer": f"Réponse de référence {index + 1}",
            "position": index + 1,
        })
        assert lesson.status_code == 201, lesson.text
    reviewed = client.post(f"/api/admin/curriculum/courses/{course_id}/review", headers=headers, json={
        "decision": "approve",
        "notes": "Relecture humaine effectuée : objectifs, cohérence, exercices et corrigés vérifiés.",
    })
    assert reviewed.status_code == 200, reviewed.text
    return course_id

def test_health_and_catalogue(client):
 assert client.get("/health").json()["status"]=="ok"
 catalogue=client.get("/api/languages").json()["items"]
 assert any(x["code"]=="fr" for x in catalogue)
 assert len(catalogue)>=200

def test_weighted_bulletin_and_private_access(client):
 s=register(client)
 with db_session() as db:
  db.execute("INSERT INTO grades(student_id,subject,assessment,score,coefficient) VALUES(?,?,?,?,?)",(s["user"]["id"],"Mathématiques","Devoir 1",16,2))
  db.execute("INSERT INTO grades(student_id,subject,assessment,score,coefficient) VALUES(?,?,?,?,?)",(s["user"]["id"],"Français","Devoir 1",12,1))
 result=client.get("/api/bulletin",headers=auth(s["access_token"]))
 assert result.status_code==200 and result.json()["average"]==pytest.approx(14.67)
 other=register(client,"student2")
 assert client.get(f"/api/bulletin?student_id={s['user']['id']}",headers=auth(other["access_token"])).status_code==403

def test_student_cannot_write_grades(client):
 s=register(client)
 r=client.post("/api/grades",headers=auth(s["access_token"]),json={"student_id":s["user"]["id"],"subject":"Anglais","assessment":"Test","score":20,"coefficient":1})
 assert r.status_code==403

def test_exit_cancels_exam_and_second_exit_fails(client):
 s=register(client)
 started=client.post("/api/exams/start",headers=auth(s["access_token"]),json={"language_code":"en"})
 assert started.status_code==201
 attempt=started.json()["attempt_id"]
 exited=client.post(f"/api/exams/{attempt}/exit",headers=auth(s["access_token"]))
 assert exited.status_code==200 and exited.json()["status"]=="cancelled"
 assert exited.json()["restart_required"] is True
 assert client.post(f"/api/exams/{attempt}/exit",headers=auth(s["access_token"])).status_code==409

def test_login_and_bad_password(client):
 s=register(client)
 assert client.post("/api/auth/login",json={"username":"student1","password":"correct-horse-battery"}).status_code==200
 assert client.post("/api/auth/login",json={"username":"student1","password":"wrong-password"}).status_code==401
 assert client.get("/api/me",headers=auth(s["access_token"])).status_code==200

def test_email_verification_password_recovery_and_session_revocation(client, monkeypatch):
    import os
    import re
    from app import auth_hardening

    os.environ.update({
        "SMTP_HOST":"smtp.example.test",
        "SMTP_USERNAME":"mailer",
        "SMTP_PASSWORD":"test-secret",
        "MAIL_FROM":"academy@example.test",
        "APP_PUBLIC_URL":"https://academy.example.test",
    })
    sent = []
    monkeypatch.setattr(auth_hardening, "send_transactional_email", lambda to, subject, body: sent.append((to, subject, body)))
    created = client.post("/api/auth/register", json={
        "full_name":"Email Learner",
        "username":"email_learner",
        "email":"learner@example.test",
        "password":"correct-horse-battery",
    })
    assert created.status_code == 201
    assert created.json()["verification_required"] is True
    assert "access_token" not in created.json()
    assert client.post("/api/auth/login", json={"username":"email_learner","password":"correct-horse-battery"}).status_code == 403
    verify_token = re.search(r"token=([A-Za-z0-9_-]+)", sent[-1][2]).group(1)
    verified = client.get("/api/auth/verify-email", params={"token":verify_token})
    assert verified.status_code == 200 and verified.json()["verified"] is True
    login = client.post("/api/auth/login", json={"username":"email_learner","password":"correct-horse-battery"})
    assert login.status_code == 200
    old_token = login.json()["access_token"]
    forgot = client.post("/api/auth/password/forgot", json={"email":"learner@example.test"})
    assert forgot.status_code == 202
    reset_token = re.search(r"token=([A-Za-z0-9_-]+)", sent[-1][2]).group(1)
    reset = client.post("/api/auth/password/reset", json={"token":reset_token,"new_password":"a-new-secure-password"})
    assert reset.status_code == 200
    assert client.get("/api/me", headers=auth(old_token)).status_code == 401
    assert client.post("/api/auth/login", json={"username":"email_learner","password":"a-new-secure-password"}).status_code == 200


def test_login_attempts_are_rate_limited(client):
    register(client, "throttle_account")
    for _ in range(5):
        response = client.post("/api/auth/login", json={"username":"throttle_account","password":"wrong-password"})
        assert response.status_code == 401
    locked = client.post("/api/auth/login", json={"username":"throttle_account","password":"correct-horse-battery"})
    assert locked.status_code == 429


def test_admin_role_management_and_teacher_grade_entry(client):
 student=register(client,"student_for_teacher")
 teacher=register(client,"teacher_account")
 with db_session() as db:
  db.execute("INSERT INTO users(full_name,username,password_hash,role) VALUES(?,?,?,'admin')",
             ("Admin Example","admin1",password_hash("admin-password-123456")))
 admin_login=client.post("/api/auth/login",json={"username":"admin1","password":"admin-password-123456"})
 assert admin_login.status_code==200
 admin_headers=auth(admin_login.json()["access_token"])
 promoted=client.post(f"/api/admin/users/{teacher['user']['id']}/role",headers=admin_headers,json={"role":"teacher"})
 assert promoted.status_code==200
 teacher_login=client.post("/api/auth/login",json={"username":"teacher_account","password":"correct-horse-battery"})
 assert teacher_login.status_code==200
 teacher_headers=auth(teacher_login.json()["access_token"])
 grade=client.post("/api/grades",headers=teacher_headers,json={
  "student_id":student["user"]["id"],"subject":"Français","assessment":"Évaluation 1","score":15,"coefficient":2
 })
 assert grade.status_code==201
 bulletin=client.get(f"/api/bulletin?student_id={student['user']['id']}",headers=teacher_headers)
 assert bulletin.status_code==200 and bulletin.json()["average"]==15

def test_courses_progress_and_difficulty_memory(client):
    admin = register(client, "curriculum_admin", role="admin")
    student = register(client, "curriculum_student")
    course_id = create_reviewed_course(client, admin["access_token"])
    detail = client.get(f"/api/courses/{course_id}")
    assert detail.status_code == 200 and len(detail.json()["lessons"]) == 5
    lesson = detail.json()["lessons"][0]
    progress = client.post(f"/api/lessons/{lesson['id']}/progress", headers=auth(student["access_token"]), json={"status":"completed","score":90})
    assert progress.status_code == 200
    difficulty = client.post("/api/difficulties", headers=auth(student["access_token"]), json={"lesson_id":lesson["id"],"topic":"verbes","question":"Je ne comprends pas la règle"})
    assert difficulty.status_code == 201 and "étape" in difficulty.json()["explanation"]
    mine = client.get("/api/progress", headers=auth(student["access_token"]))
    assert len(mine.json()["lessons"]) == 1 and len(mine.json()["difficulties"]) == 1

def test_class_assignment_submission_and_scoped_messages(client):
 teacher=register(client,"teacher_user")
 student=register(client,"student_user")
 with db_session() as db:
  db.execute("UPDATE users SET role='teacher' WHERE id=?",(teacher["user"]["id"],))
 teacher_login=client.post("/api/auth/login",json={"username":"teacher_user","password":"correct-horse-battery"})
 th=auth(teacher_login.json()["access_token"]); sh=auth(student["access_token"])
 created=client.post("/api/classes",headers=th,json={"name":"Groupe A","language_code":"fr","level":"A1"})
 assert created.status_code==201
 cls=created.json()
 joined=client.post("/api/classes/join",headers=sh,json={"join_code":cls["join_code"]})
 assert joined.status_code==200
 assignment=client.post(f"/api/classes/{cls['id']}/assignments",headers=th,json={"title":"Devoir 1","instructions":"Écris trois phrases."})
 assert assignment.status_code==201
 assert client.get(f"/api/classes/{cls['id']}/assignments",headers=sh).status_code==200
 submitted=client.post(f"/api/assignments/{assignment.json()['id']}/submit",headers=sh,json={"answer":"Je suis élève. J'apprends. Je progresse."})
 assert submitted.status_code==201
 assert len(client.get(f"/api/classes/{cls['id']}/submissions",headers=th).json()["items"])==1
 sent=client.post("/api/messages",headers=sh,json={"class_id":cls["id"],"body":"Bonjour à tous"})
 assert sent.status_code==201
 assert len(client.get(f"/api/messages?class_id={cls['id']}",headers=th).json()["items"])==1

def test_pdf_bulletin_and_role_protected_admin(client):
 student=register(client)
 pdf=client.get("/api/bulletin.pdf",headers=auth(student["access_token"]))
 assert pdf.status_code==200 and pdf.headers["content-type"]=="application/pdf"
 assert pdf.content.startswith(b"%PDF")
 assert client.get("/api/admin/overview",headers=auth(student["access_token"])).status_code==403

def test_real_exam_questions_answers_server_grading_and_exit(client):
 student=register(client,"exam_student")
 headers=auth(student["access_token"])
 start=client.post("/api/exams/start",headers=headers,json={"language_code":"fr"})
 assert start.status_code==201
 attempt=start.json()["attempt_id"]
 qs=client.get(f"/api/exams/{attempt}/questions",headers=headers)
 assert qs.status_code==200 and len(qs.json()["questions"])>0
 q=qs.json()["questions"][0]
 assert "correct_answer" not in q
 saved=client.post(f"/api/exams/{attempt}/answer",headers=headers,json={"question_id":q["id"],"answer":q["options"][0]})
 assert saved.status_code==200
 submitted=client.post(f"/api/exams/{attempt}/submit",headers=headers)
 assert submitted.status_code==200 and submitted.json()["status"]=="submitted"
 assert client.post(f"/api/exams/{attempt}/submit",headers=headers).status_code==409
 assert len(client.get("/api/bulletin",headers=headers).json()["grades"])==1


def test_unreviewed_course_is_not_public_until_human_approval(client):
    admin = register(client, "draft_admin", role="admin")
    headers = auth(admin["access_token"])
    created = client.post("/api/admin/curriculum/courses", headers=headers, json={
        "language_code":"fr","title":"Parcours en préparation","level":"A1",
        "description":"Un parcours de travail en cours de validation pédagogique.",
    })
    assert created.status_code == 201
    course_id = created.json()["id"]
    assert client.get("/api/courses").json()["items"] == []
    assert client.get(f"/api/courses/{course_id}").status_code == 404
    for index in range(5):
        response = client.post(f"/api/admin/curriculum/courses/{course_id}/lessons", headers=headers, json={
            "title":f"Leçon originale {index}",
            "body":f"Explication pédagogique {index}. " + ("Cette leçon présente une règle contextualisée, ses usages, des exemples contrastés et une activité de réemploi. " * 2),
            "exercise":f"Situation de pratique unique {index} : rédige une réponse complète.",
            "answer":f"Corrigé de référence {index}",
            "position":index+1,
        })
        assert response.status_code == 201
    approval = client.post(f"/api/admin/curriculum/courses/{course_id}/review", headers=headers, json={
        "decision":"approve","notes":"Relecture humaine effectuée et contenu linguistique vérifié avant publication.",
    })
    assert approval.status_code == 200 and approval.json()["published"] is True
    assert any(item["id"] == course_id for item in client.get("/api/courses").json()["items"])

def test_curriculum_review_rejects_repetitive_content(client):
    admin = register(client, "review_admin", role="admin")
    headers = auth(admin["access_token"])
    course = client.post("/api/admin/curriculum/courses", headers=headers, json={
        "language_code":"en","title":"Repetitive course draft","level":"A1",
        "description":"A draft intentionally used to validate the content review gate.",
    }).json()
    for index in range(5):
        client.post(f"/api/admin/curriculum/courses/{course['id']}/lessons", headers=headers, json={
            "title":f"Repeated title {index}",
            "body":"Same explanation for every lesson. " * 8,
            "exercise":"Repeat the same exercise for every lesson.",
            "answer":"Same answer",
            "position":index+1,
        })
    response = client.post(f"/api/admin/curriculum/courses/{course['id']}/review", headers=headers, json={
        "decision":"approve","notes":"Human review was attempted but repetition is unacceptable.",
    })
    assert response.status_code == 422
    assert response.json()["detail"].startswith("Contenu trop répétitif")

def test_curriculum_authoring_is_admin_only_and_catalogue_is_not_a_course_claim(client):
    student = register(client, "not_an_admin")
    response = client.post("/api/admin/curriculum/courses", headers=auth(student["access_token"]), json={
        "language_code":"fr","title":"Unauthorized draft","level":"A1",
        "description":"This must not be created by a student account.",
    })
    assert response.status_code == 403
    catalogue = client.get("/api/languages").json()["items"]
    assert len(catalogue) >= 200
    assert client.get("/api/courses").json()["items"] == []

def test_resource_download_supports_byte_ranges_for_resume(client):
 teacher = register(client, "teacher_download", role="teacher")
 payload = b"0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
 uploaded = client.post(
     "/api/resources?title=Lesson%20file&description=range%20test",
     headers=auth(teacher["access_token"]),
     files={"file": ("lesson.txt", payload, "text/plain")},
 )
 assert uploaded.status_code == 201, uploaded.text
 resource_id = uploaded.json()["id"]
 first = client.get(
     f"/api/resources/{resource_id}/download",
     headers={**auth(teacher["access_token"]), "Range": "bytes=0-9"},
 )
 assert first.status_code == 206, first.text
 assert first.content == payload[:10]
 assert first.headers.get("content-range") == f"bytes 0-9/{len(payload)}"
 resumed = client.get(
     f"/api/resources/{resource_id}/download",
     headers={**auth(teacher["access_token"]), "Range": "bytes=10-19"},
 )
 assert resumed.status_code == 206, resumed.text
 assert resumed.content == payload[10:20]
 assert resumed.headers.get("content-range") == f"bytes 10-19/{len(payload)}"
 assert client.get(f"/api/resources/{resource_id}/download", headers=auth(teacher["access_token"])).content == payload


def test_pwa_root_worker_and_vanelle_brand_icon_are_served(client):
 worker = client.get("/sw.js")
 assert worker.status_code == 200
 assert "serviceWorker" not in worker.text
 assert "fetch" in worker.text
 icon = client.get("/static/icon.svg")
 assert icon.status_code == 200
 assert "Vanelle Academy" in icon.text
 assert client.get("/health").json()["service"] == "vanelle-academy-api"



def test_complete_cefr_curriculum_seed_is_large_diverse_and_idempotent(client):
    from app.curriculum_seed import seed_curriculum
    from app.main import DB_PATH
    first = seed_curriculum(DB_PATH)
    second = seed_curriculum(DB_PATH)
    assert first["courses_created"] == 198
    assert first["lessons_created"] == 999
    assert second["courses_created"] == 0
    assert second["lessons_created"] == 0
    with db_session() as db:
        courses = db.execute("SELECT language_code,title,review_status,published FROM courses ORDER BY language_code").fetchall()
        lessons = db.execute("SELECT COUNT(*) AS n FROM lessons").fetchone()["n"]
        scenes = db.execute("SELECT COUNT(*) AS n FROM learning_scenes").fetchone()["n"]
        assert {row["language_code"] for row in courses} == {"en","es","fr"}
        assert all(row["review_status"] == "draft" and row["published"] == 0 for row in courses)
        assert lessons == 999
        assert scenes == 999
        assert db.execute("SELECT COUNT(DISTINCT exercise) AS n FROM lessons").fetchone()["n"] == 999
        assert {row["level"]: row["n"] for row in db.execute("SELECT level,COUNT(*) AS n FROM courses GROUP BY level")} == {"A1":33,"A2":33,"B1":33,"B2":33,"C1":33,"C2":33}
        course_sizes = db.execute("SELECT c.id,COUNT(l.id) AS lesson_count FROM courses c LEFT JOIN lessons l ON l.course_id=c.id GROUP BY c.id").fetchall()
        assert len(course_sizes) == 198
        assert min(row["lesson_count"] for row in course_sizes) >= 5
        assert db.execute("SELECT COUNT(*) FROM lessons WHERE LENGTH(TRIM(body)) < 120 OR LENGTH(TRIM(exercise)) < 15 OR LENGTH(TRIM(answer)) = 0").fetchone()[0] == 0
    assert len(client.get("/api/learning-scenes?language_code=fr&level=A1").json()["items"]) == 58
    assert len(client.get("/api/learning-scenes?language_code=fr&level=C2").json()["items"]) == 55


def test_immersive_world_missions_are_persisted_per_account(client):
    learner = register(client, "world_learner")
    headers = auth(learner["access_token"])
    assert client.get("/api/worlds/progress", headers=headers).json()["items"] == []
    saved = client.post("/api/worlds/cafe/progress", headers=headers, json={})
    assert saved.status_code == 200
    assert saved.json()["saved"] is True
    items = client.get("/api/worlds/progress", headers=headers).json()["items"]
    assert len(items) == 1 and items[0]["scene_key"] == "cafe"
    # Replaying a mission updates the same record rather than creating duplicates.
    assert client.post("/api/worlds/cafe/progress", headers=headers, json={}).status_code == 200
    with db_session() as db:
        assert db.execute("SELECT COUNT(*) FROM world_progress WHERE student_id=?", (learner["user"]["id"],)).fetchone()[0] == 1
    assert client.post("/api/worlds/not-a-world/progress", headers=headers, json={}).status_code == 404
    other = register(client, "world_learner_two")
    assert client.get("/api/worlds/progress", headers=auth(other["access_token"])).json()["items"] == []
