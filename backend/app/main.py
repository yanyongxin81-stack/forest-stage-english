from __future__ import annotations

import csv, io, json, os, re, shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from openpyxl import load_workbook
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text, UniqueConstraint, create_engine, func
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship, sessionmaker

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT))
UPLOADS = Path(os.getenv("UPLOAD_DIR", DATA_DIR / "uploads"))
UPLOADS.mkdir(exist_ok=True)
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DATA_DIR / 'forest_stage.db'}")
SECRET = os.getenv("SECRET_KEY", "dev-only-change-me")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

class Base(DeclarativeBase): pass
class User(Base):
    __tablename__="users"; id:Mapped[int]=mapped_column(primary_key=True); username:Mapped[str]=mapped_column(String(50),unique=True); password_hash:Mapped[str]; role:Mapped[str]=mapped_column(default="student"); story_progress:Mapped[int]=mapped_column(default=1); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Vocabulary(Base):
    __tablename__="vocabulary"; __table_args__=(UniqueConstraint("word","unit"),); id:Mapped[int]=mapped_column(primary_key=True); word:Mapped[str]=mapped_column(String(80)); phonetic:Mapped[str]=mapped_column(default=""); part_of_speech:Mapped[str]=mapped_column(default=""); meaning_zh:Mapped[str]; example:Mapped[str]=mapped_column(Text,default=""); translation:Mapped[str]=mapped_column(Text,default=""); unit:Mapped[str]=mapped_column(default="Unit 1"); difficulty:Mapped[int]=mapped_column(default=2); tags:Mapped[str]=mapped_column(default="")
class StoryNode(Base):
    __tablename__="story_nodes"; id:Mapped[int]=mapped_column(primary_key=True); sequence:Mapped[int]=mapped_column(unique=True); speaker:Mapped[str]; text_en:Mapped[str]=mapped_column(Text); text_zh:Mapped[str]=mapped_column(Text); voice_id:Mapped[str]=mapped_column(default="narrator"); speech_rate:Mapped[float]=mapped_column(Float,default=1); audio_url:Mapped[Optional[str]]=mapped_column(nullable=True); auto_play:Mapped[bool]=mapped_column(Boolean,default=False)
class StoryChoice(Base):
    __tablename__="story_choices"; id:Mapped[int]=mapped_column(primary_key=True); node_id:Mapped[int]=mapped_column(ForeignKey("story_nodes.id")); text:Mapped[str]; next_node_id:Mapped[int]
class Exercise(Base):
    __tablename__="exercises"; id:Mapped[int]=mapped_column(primary_key=True); type:Mapped[str]; prompt:Mapped[str]=mapped_column(Text); options:Mapped[str]=mapped_column(Text,default="[]"); answer:Mapped[str]; explanation:Mapped[str]=mapped_column(Text); vocabulary_id:Mapped[int]=mapped_column(ForeignKey("vocabulary.id"))
class LearningRecord(Base):
    __tablename__="learning_records"; id:Mapped[int]=mapped_column(primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey("users.id")); vocabulary_id:Mapped[int]=mapped_column(ForeignKey("vocabulary.id")); exercise_id:Mapped[int]=mapped_column(ForeignKey("exercises.id")); answer:Mapped[str]; correct:Mapped[bool]; attempted_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class WrongWord(Base):
    __tablename__="wrong_words"; __table_args__=(UniqueConstraint("user_id","vocabulary_id"),); id:Mapped[int]=mapped_column(primary_key=True); user_id:Mapped[int]=mapped_column(ForeignKey("users.id")); vocabulary_id:Mapped[int]=mapped_column(ForeignKey("vocabulary.id")); error_count:Mapped[int]=mapped_column(default=1); mastered:Mapped[bool]=mapped_column(Boolean,default=False); last_error_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()
def token(u:User): return jwt.encode({"sub":str(u.id),"exp":datetime.now(timezone.utc)+timedelta(days=7)},SECRET,algorithm="HS256")
def current(t:str=Depends(oauth2),s:Session=Depends(db)):
    try: uid=int(jwt.decode(t,SECRET,algorithms=["HS256"])["sub"])
    except (JWTError,KeyError,ValueError): raise HTTPException(401,"登录已失效")
    u=s.get(User,uid)
    if not u: raise HTTPException(401,"用户不存在")
    return u
def teacher(u:User=Depends(current)):
    if u.role!="teacher": raise HTTPException(403,"仅教师可操作")
    return u
def vd(v): return {c.name:getattr(v,c.name) for c in v.__table__.columns}

app=FastAPI(title="Forest Stage API")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_origin_regex=r"http://192\.168\.\d+\.\d+(:\d+)?",allow_credentials=True,allow_methods=["*"],allow_headers=["*"])

class Login(BaseModel): username:str; password:str
class VocabIn(BaseModel): word:str; phonetic:str=""; part_of_speech:str=""; meaning_zh:str; example:str=""; translation:str=""; unit:str="Unit 1"; difficulty:int=2; tags:str=""
class Answer(BaseModel): answer:str
class Progress(BaseModel): next_node_id:int
class VoiceIn(BaseModel): voice_id:str; speech_rate:float; auto_play:bool

@app.get("/api/health")
def health(): return {"ok":True}
@app.post("/api/auth/login")
def login(x:Login,s:Session=Depends(db)):
    u=s.query(User).filter_by(username=x.username).first()
    if not u or not pwd.verify(x.password,u.password_hash): raise HTTPException(401,"用户名或密码错误")
    return {"access_token":token(u),"token_type":"bearer","user":{"id":u.id,"username":u.username,"role":u.role}}
@app.get("/api/auth/me")
def me(u=Depends(current)): return {"id":u.id,"username":u.username,"role":u.role}
@app.get("/api/dashboard")
def dashboard(u=Depends(current),s:Session=Depends(db)):
    total=s.query(StoryNode).count(); learned=s.query(func.count(func.distinct(LearningRecord.vocabulary_id))).filter(LearningRecord.user_id==u.id,LearningRecord.correct==True).scalar() or 0; wrong=s.query(WrongWord).filter_by(user_id=u.id,mastered=False).count()
    return {"today_task":"继续调查消失的森林舞台","learned":learned,"review":wrong,"progress":round(min(u.story_progress,total)/max(total,1)*100),"current_node":u.story_progress}
@app.get("/api/vocabulary")
def vocab(q:str="",u=Depends(current),s:Session=Depends(db)):
    x=s.query(Vocabulary)
    if q:x=x.filter(Vocabulary.word.contains(q))
    return [vd(v) for v in x.order_by(Vocabulary.word).all()]
@app.post("/api/vocabulary")
def add_vocab(x:VocabIn,_=Depends(teacher),s:Session=Depends(db)):
    v=Vocabulary(**x.model_dump());s.add(v);s.commit();return vd(v)
@app.put("/api/vocabulary/{vid}")
def edit_vocab(vid:int,x:VocabIn,_=Depends(teacher),s:Session=Depends(db)):
    v=s.get(Vocabulary,vid)
    if not v:raise HTTPException(404)
    for k,val in x.model_dump().items():setattr(v,k,val)
    s.commit();return vd(v)
@app.delete("/api/vocabulary/{vid}")
def del_vocab(vid:int,_=Depends(teacher),s:Session=Depends(db)):
    v=s.get(Vocabulary,vid)
    if not v:raise HTTPException(404)
    if s.query(Exercise).filter_by(vocabulary_id=vid).first():raise HTTPException(409,"该词已有练习，不能删除")
    s.delete(v);s.commit();return {"ok":True}
@app.get("/api/story/{node_id}")
def story(node_id:int,u=Depends(current),s:Session=Depends(db)):
    n=s.query(StoryNode).filter_by(sequence=node_id).first()
    if not n:raise HTTPException(404,"剧情已结束")
    d=vd(n);d["choices"]=[vd(c) for c in s.query(StoryChoice).filter_by(node_id=n.id).all()];return d
@app.post("/api/story/progress")
def progress(x:Progress,u=Depends(current),s:Session=Depends(db)):
    u.story_progress=max(u.story_progress,x.next_node_id);s.commit();return {"current_node":u.story_progress}
@app.get("/api/exercises")
def exercises(u=Depends(current),s:Session=Depends(db)):
    return [{**vd(x),"options":json.loads(x.options)} for x in s.query(Exercise).all()]
@app.post("/api/exercises/{eid}/answer")
def answer(eid:int,x:Answer,u=Depends(current),s:Session=Depends(db)):
    e=s.get(Exercise,eid)
    if not e:raise HTTPException(404)
    ok=x.answer.strip().lower()==e.answer.strip().lower();s.add(LearningRecord(user_id=u.id,vocabulary_id=e.vocabulary_id,exercise_id=e.id,answer=x.answer,correct=ok))
    w=s.query(WrongWord).filter_by(user_id=u.id,vocabulary_id=e.vocabulary_id).first()
    if not ok:
        if w:w.error_count+=1;w.mastered=False;w.last_error_at=datetime.utcnow()
        else:s.add(WrongWord(user_id=u.id,vocabulary_id=e.vocabulary_id))
    elif w:w.mastered=True
    s.commit();return {"correct":ok,"answer":e.answer,"explanation":e.explanation}
@app.get("/api/wrong-words")
def wrong(u=Depends(current),s:Session=Depends(db)):
    rows=s.query(WrongWord,Vocabulary).join(Vocabulary).filter(WrongWord.user_id==u.id).order_by(WrongWord.last_error_at.desc()).all()
    return [{**vd(v),"error_count":w.error_count,"mastered":w.mastered} for w,v in rows]
@app.get("/api/summary")
def summary(u=Depends(current),s:Session=Depends(db)):
    rs=s.query(LearningRecord).filter_by(user_id=u.id).all(); correct=sum(r.correct for r in rs)
    return {"attempts":len(rs),"correct":correct,"accuracy":round(correct/max(len(rs),1)*100),"wrong_words":s.query(WrongWord).filter_by(user_id=u.id,mastered=False).count()}
@app.get("/api/admin/reports")
def reports(_=Depends(teacher),s:Session=Depends(db)):
    out=[]
    for u in s.query(User).filter_by(role="student"):
        rs=s.query(LearningRecord).filter_by(user_id=u.id).all();out.append({"username":u.username,"progress":u.story_progress,"attempts":len(rs),"accuracy":round(sum(r.correct for r in rs)/max(len(rs),1)*100),"wrong":s.query(WrongWord).filter_by(user_id=u.id,mastered=False).count()})
    return out
@app.get("/api/admin/story")
def admin_story(_=Depends(teacher),s:Session=Depends(db)):return [vd(n) for n in s.query(StoryNode).order_by(StoryNode.sequence)]
@app.put("/api/admin/story/{nid}/voice")
def voice(nid:int,x:VoiceIn,_=Depends(teacher),s:Session=Depends(db)):
    n=s.get(StoryNode,nid)
    if not n:raise HTTPException(404)
    n.voice_id=x.voice_id;n.speech_rate=max(.5,min(2,x.speech_rate));n.auto_play=x.auto_play;s.commit();return vd(n)
@app.post("/api/admin/story/{nid}/audio")
def upload_audio(nid:int,file:UploadFile=File(...),_=Depends(teacher),s:Session=Depends(db)):
    n=s.get(StoryNode,nid);ext=Path(file.filename or "").suffix.lower()
    if not n:raise HTTPException(404)
    if ext not in {".mp3",".wav"}:raise HTTPException(400,"仅支持 mp3/wav")
    data=file.file.read(10*1024*1024+1)
    if len(data)>10*1024*1024:raise HTTPException(413,"文件不能超过 10MB")
    name=f"story_{nid}_{int(datetime.now().timestamp())}{ext}";(UPLOADS/name).write_bytes(data);n.audio_url=f"/api/audio/{name}";s.commit();return vd(n)
@app.get("/api/audio/{name}")
def audio(name:str):
    p=UPLOADS/Path(name).name
    if not p.exists():raise HTTPException(404)
    return FileResponse(p)
@app.post("/api/tts/synthesize")
def tts(_=Depends(current)):raise HTTPException(501,"未配置云端 TTS；当前默认使用浏览器 Web Speech API")
@app.post("/api/admin/vocabulary/import")
def import_vocab(file:UploadFile=File(...),_=Depends(teacher),s:Session=Depends(db)):
    ext=Path(file.filename or "").suffix.lower();raw=file.file.read();rows=[]
    if ext==".csv": rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    elif ext==".xlsx":
        ws=load_workbook(io.BytesIO(raw),read_only=True).active; vals=list(ws.values); headers=[str(x or "") for x in vals[0]];rows=[dict(zip(headers,r)) for r in vals[1:]]
    else:raise HTTPException(400,"仅支持 CSV/XLSX")
    required={"word","phonetic","part_of_speech","meaning_zh","example","translation","unit","difficulty","tags"};errors=[];created=updated=0
    for i,r in enumerate(rows,2):
        if not required.issubset(r):raise HTTPException(400,"导入字段不完整")
        try:
            word=str(r["word"] or "").strip();unit=str(r["unit"] or "Unit 1").strip()
            if not word or not r["meaning_zh"]:raise ValueError("word 和 meaning_zh 必填")
            v=s.query(Vocabulary).filter_by(word=word,unit=unit).first();data={k:(int(r[k]) if k=="difficulty" else str(r[k] or "").strip()) for k in required};data["unit"]=unit
            if v:
                for k,val in data.items():setattr(v,k,val)
                updated+=1
            else:s.add(Vocabulary(**data));created+=1
        except Exception as e:errors.append({"row":i,"error":str(e)})
    s.commit();return {"created":created,"updated":updated,"errors":errors}

@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    # A new Render free instance has an empty ephemeral filesystem.
    # Seed it automatically so the public demo always remains usable.
    from .seed import run
    run()

# Production: serve the Vite build from the same origin as the API.
FRONTEND_DIST = ROOT.parent / "frontend" / "dist"
if FRONTEND_DIST.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        requested = FRONTEND_DIST / path
        if path and requested.is_file() and FRONTEND_DIST in requested.resolve().parents:
            return FileResponse(requested)
        return FileResponse(FRONTEND_DIST / "index.html")
