import os
os.environ["DATABASE_URL"]="sqlite:///./test.db"
from fastapi.testclient import TestClient
from app.main import app
from app.seed import run
run(); c=TestClient(app)
def auth(user="student",password="student123"):
 return {"Authorization":"Bearer "+c.post("/api/auth/login",json={"username":user,"password":password}).json()["access_token"]}
def test_health_and_seed():
 assert c.get("/api/health").status_code==200
 assert len(c.get("/api/vocabulary",headers=auth()).json())==19
 assert len(c.get("/api/exercises",headers=auth()).json())>=20
def test_answer_and_wrong_word():
 h=auth();ex=c.get("/api/exercises",headers=h).json()[0]
 assert not c.post(f"/api/exercises/{ex['id']}/answer",json={"answer":"wrong"},headers=h).json()["correct"]
 assert len(c.get("/api/wrong-words",headers=h).json())>=1
def test_teacher_guard():
 assert c.get("/api/admin/reports",headers=auth()).status_code==403
 assert c.get("/api/admin/reports",headers=auth("teacher","teacher123")).status_code==200
