import os, secrets, hashlib, hmac
from collections import deque
from threading import Lock
from time import monotonic
attempts={}
lock=Lock()
def throttle(key):
    if os.getenv("RATE_LIMIT_URL"):
        from cloud_security import distributed_limit
        return distributed_limit(key)
    with lock:
        t=monotonic()
        for k in list(attempts):
            if attempts[k][-1] < t-60: del attempts[k]
        if key not in attempts and len(attempts)>=10000: raise HTTPException(429,"Try later")
        q=attempts.setdefault(key,deque())
        while q and q[0]<t-60: q.popleft()
        if len(q)>=10: raise HTTPException(429,"Try later")
        q.append(t)
from datetime import datetime, timezone, timedelta, date
from contextlib import asynccontextmanager
from uuid import uuid4
from fastapi import FastAPI, Depends, HTTPException, Response, Request
from pydantic import BaseModel, Field, EmailStr
from sqlalchemy import create_engine, String, select, DateTime, Date, Boolean, ForeignKey, UniqueConstraint, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session
from sqlalchemy.exc import IntegrityError

def uid(): return str(uuid4())
def now(): return datetime.now(timezone.utc)
def digest(t): return hashlib.sha256(t.encode()).hexdigest()
def password_hash(p, salt=None):
    salt = salt or secrets.token_hex(16)
    return salt + ":" + hashlib.scrypt(p.encode(), salt=bytes.fromhex(salt), n=32768, r=8, p=1, maxmem=64*1024*1024).hex()
REVOKED_CREDENTIAL = "revoked"

class Base(DeclarativeBase): pass
class Clinic(Base):
    __tablename__="clinics"
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    name: Mapped[str]=mapped_column(String(120))
class User(Base):
    __tablename__="users"
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id: Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    email: Mapped[str]=mapped_column(String(254),unique=True)
    password: Mapped[str]=mapped_column(String(200))
    role: Mapped[str]=mapped_column(String(20))
class Login(Base):
    __tablename__="logins"
    token: Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id: Mapped[str]=mapped_column(ForeignKey("users.id"))
    expires: Mapped[datetime]=mapped_column(DateTime(timezone=True))
class Patient(Base):
    __tablename__="patient_v2"
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id: Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    display_name: Mapped[str]=mapped_column(String(100))
    dob: Mapped[date|None]=mapped_column(Date,nullable=True)
    email: Mapped[str|None]=mapped_column(String(254),nullable=True)
    phone: Mapped[str|None]=mapped_column(String(40),nullable=True)
    archived: Mapped[bool]=mapped_column(Boolean,default=False)
class Audit(Base):
    __tablename__="audit_v2"
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id: Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    actor: Mapped[str]=mapped_column(String(36))
    action: Mapped[str]=mapped_column(String(40))
    target: Mapped[str]=mapped_column(String(36))
    created_at: Mapped[datetime]=mapped_column(DateTime(timezone=True),default=now)
engine=create_engine(os.environ["DATABASE_URL"])
@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    if engine.dialect.name=="postgresql":
        with engine.begin() as c:
            for table in ("patient_v2","audit_v2","profiles_v4","appointments_v4","workspace_v5","workspace_versions_v6","vision_runs_v6","mind_runs_v7","catalog_v8","plans_v8"):
                c.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
                c.execute(text(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY"))
                c.execute(text(f"DROP POLICY IF EXISTS tenant_policy ON {table}"))
                c.execute(text(f"CREATE POLICY tenant_policy ON {table} USING (tenant_id = current_setting('app.tenant', true)) WITH CHECK (tenant_id = current_setting('app.tenant', true))"))
    yield
app=FastAPI(title="DentalPilot synthetic-data prototype",lifespan=lifespan)
def db():
    with Session(engine,expire_on_commit=False) as s: yield s
def current(request:Request,s:Session=Depends(db)):
    token=request.cookies.get("dental_session","")
    login=s.get(Login,digest(token)) if token else None
    if not login or login.expires.replace(tzinfo=timezone.utc)<=now(): raise HTTPException(401,"Sign in required")
    u=s.get(User,login.user_id)
    if not u or u.password == REVOKED_CREDENTIAL: raise HTTPException(401)
    if engine.dialect.name=="postgresql":
        s.execute(text("SELECT set_config('app.tenant', :tenant, true)"),{"tenant":u.tenant_id})
    return u
def owner(u:User=Depends(current)):
    if u.role!="owner": raise HTTPException(403,"Owner required")
    return u
@app.middleware("http")
async def guard(request,call_next):
    if request.method not in ("GET","HEAD","OPTIONS") and request.url.path != "/cloud/webhook":
        if request.headers.get("origin")!=os.environ.get("APP_ORIGIN","http://localhost:3000") or request.headers.get("x-dental-request")!="1":
            return Response(status_code=403)
    response=await call_next(request)
    response.headers["Cache-Control"]="no-store"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="no-referrer"
    response.headers["X-Frame-Options"]="DENY"
    response.headers["Permissions-Policy"]="camera=(), microphone=(), geolocation=()"
    return response
class Credentials(BaseModel):
    email: EmailStr
    password: str=Field(min_length=12,max_length=128)
class LoginInput(Credentials):
    otp: str|None=Field(default=None,pattern=r"^[0-9]{6}$")
    recovery_code: str|None=Field(default=None,max_length=64)
class Registration(Credentials):
    clinic: str=Field(min_length=1,max_length=120)
class Staff(Credentials):
    role: str
class PatientInput(BaseModel):
    display_name: str=Field(min_length=1,max_length=100)
    dob: date|None=None
    email: EmailStr|None=None
    phone: str|None=Field(default=None,max_length=40)
class PatientOutput(PatientInput):
    id:str
    archived:bool
    model_config={"from_attributes":True}
def audit(s,u,action,target):
    s.add(Audit(id=uid(),tenant_id=u.tenant_id,actor=u.id,action=action,target=target))
def session(s,u,response):
    token=secrets.token_urlsafe(32)
    s.add(Login(token=digest(token),user_id=u.id,expires=now()+timedelta(hours=8)))
    s.commit()
    response.set_cookie("dental_session",token,httponly=True,secure=os.getenv("COOKIE_SECURE","true")=="true",samesite="strict",max_age=28800,path="/")
    return {"role":u.role}
@app.get("/health")
def health(): return {"status":"ok"}
@app.post("/register",status_code=201)
def register(b:Registration,response:Response,request:Request,s:Session=Depends(db)):
    throttle(("register",request.client.host if request.client else "unknown"))
    c=Clinic(id=uid(),name=b.clinic)
    s.add(c); s.flush()
    u=User(id=uid(),tenant_id=c.id,email=b.email.lower(),password=password_hash(b.password),role="owner")
    s.add(u)
    try: s.flush(); return session(s,u,response)
    except IntegrityError: s.rollback(); raise HTTPException(409,"Registration unavailable")
@app.post("/login")
def login(b:LoginInput,response:Response,request:Request,s:Session=Depends(db)):
    throttle(("login",b.email.lower()))
    throttle(("ip",request.client.host if request.client else "unknown"))
    u=s.scalar(select(User).where(User.email==b.email.lower()).with_for_update())
    stored=u.password if u and u.password != REVOKED_CREDENTIAL else "00000000000000000000000000000000:"+("0"*128)
    valid=hmac.compare_digest(stored,password_hash(b.password,stored.split(":")[0]))
    if not u or u.password == REVOKED_CREDENTIAL or not valid: raise HTTPException(401,"Invalid credentials")
    from mfa import MFA, verify
    m=s.scalar(select(MFA).where(MFA.user_id==u.id).with_for_update())
    if m and m.enabled and not (verify(m,b.otp) or (b.recovery_code and __import__("cloud_security").consume_recovery(s,u.id,b.recovery_code))): raise HTTPException(401,"Invalid credentials or code")
    return session(s,u,response)
@app.post("/logout")
def logout(request:Request,response:Response,s:Session=Depends(db)):
    l=s.get(Login,digest(request.cookies.get("dental_session","")))
    if l: s.delete(l); s.commit()
    response.delete_cookie("dental_session")
    return {"ok":True}
@app.get("/me")
def me(u:User=Depends(current),s:Session=Depends(db)):
    return {"email":u.email,"role":u.role,"clinic":s.get(Clinic,u.tenant_id).name}
class StaffAccount(BaseModel):
    id: str
    email: EmailStr
    role: str
    revoked: bool

@app.get("/staff", response_model=list[StaffAccount])
def list_staff(u: User = Depends(owner), s: Session = Depends(db)):
    # Existing installations recorded revocations in the audit table.
    previously_revoked = select(Audit.id).where(
        Audit.tenant_id == u.tenant_id,
        Audit.action == "staff.revoke",
        Audit.target == User.id,
    ).exists()
    rows = s.execute(
        select(User.id, User.email, User.role, previously_revoked.label("revoked"))
        .where(User.tenant_id == u.tenant_id, User.role != "owner")
        .order_by(User.email)
    )
    return [StaffAccount(**row._mapping) for row in rows]

@app.post("/staff",status_code=201)
def staff(b:Staff,u:User=Depends(owner),s:Session=Depends(db)):
    if b.role not in ("dentist","assistant","receptionist"): raise HTTPException(422,"Invalid role")
    v=User(id=uid(),tenant_id=u.tenant_id,email=b.email.lower(),password=password_hash(b.password),role=b.role)
    s.add(v); audit(s,u,"staff.create",v.id)
    try: s.commit()
    except IntegrityError: s.rollback(); raise HTTPException(409,"Account unavailable")
    return {"id":v.id}
def patient(s,u,id):
    p=s.scalar(select(Patient).where(Patient.id==id,Patient.tenant_id==u.tenant_id))
    if not p: raise HTTPException(404,"Patient not found")
    return p
@app.get("/patients",response_model=list[PatientOutput])
def patients(q:str="",archived:bool=False,u:User=Depends(current),s:Session=Depends(db)):
    rows=list(s.scalars(select(Patient).where(Patient.tenant_id==u.tenant_id,Patient.archived==archived,Patient.display_name.icontains(q,autoescape=True)).order_by(Patient.display_name).limit(200)))
    audit(s,u,"patient.list",u.tenant_id); s.commit(); return rows
@app.post("/patients",response_model=PatientOutput,status_code=201)
def create(b:PatientInput,u:User=Depends(current),s:Session=Depends(db)):
    p=Patient(id=uid(),tenant_id=u.tenant_id,archived=False,**b.model_dump())
    s.add(p); audit(s,u,"patient.create",p.id); s.commit(); return p
@app.get("/patients/{id}",response_model=PatientOutput)
def read(id:str,u:User=Depends(current),s:Session=Depends(db)):
    p=patient(s,u,id); audit(s,u,"patient.read",id); s.commit(); return p
@app.put("/patients/{id}",response_model=PatientOutput)
def update(id:str,b:PatientInput,u:User=Depends(current),s:Session=Depends(db)):
    p=patient(s,u,id)
    if p.archived: raise HTTPException(409,"Archived patient")
    for k,v in b.model_dump().items(): setattr(p,k,v)
    audit(s,u,"patient.update",id); s.commit(); return p
@app.post("/patients/{id}/archive")
@app.post("/patients/{id}/restore")
def archive(id:str,request:Request,u:User=Depends(owner),s:Session=Depends(db)):
    patient(s,u,id)
    p=s.scalar(select(Patient).where(Patient.id==id,Patient.tenant_id==u.tenant_id).with_for_update().execution_options(populate_existing=True)); p.archived=request.url.path.endswith("/archive")
    audit(s,u,"patient.archive" if p.archived else "patient.restore",id); s.commit(); return {"ok":True}
@app.get("/audit")
def logs(u:User=Depends(owner),s:Session=Depends(db)):
    return [{"action":a.action,"target":a.target,"actor":a.actor,"created_at":a.created_at} for a in s.scalars(select(Audit).where(Audit.tenant_id==u.tenant_id).order_by(Audit.created_at.desc()).limit(200))]

from office import router as office_router
app.include_router(office_router)
from ai_routes import router as research_router
app.include_router(research_router)

from workspace import router as workspace_router
app.include_router(workspace_router)

from vision import router as vision_router
app.include_router(vision_router)

from mind import router as mind_router
app.include_router(mind_router)

from treatment import router as treatment_router
from mfa import router as mfa_router
app.include_router(treatment_router)
app.include_router(mfa_router)

from cloud import router as cloud_router
from cloud_security import router as security_router
app.include_router(cloud_router)
app.include_router(security_router)

from release import router as release_router
app.include_router(release_router)
