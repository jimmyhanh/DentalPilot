import base64, secrets, hmac, hashlib, struct, time
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import String, Boolean, Integer, ForeignKey, delete, select
from sqlalchemy.orm import Mapped,mapped_column,Session
from main import Base, User, Login, current, db, password_hash, throttle, audit
router=APIRouter()
class MFA(Base):
    __tablename__="mfa_v8"
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"),primary_key=True)
    secret:Mapped[str]=mapped_column(String(255))
    enabled:Mapped[bool]=mapped_column(Boolean,default=False)
    last_step:Mapped[int]=mapped_column(Integer,default=-1)
def code(secret,step):
    raw=hmac.new(base64.b32decode(secret),struct.pack(">Q",step),hashlib.sha1).digest()
    offset=raw[-1]&15
    return str((struct.unpack(">I",raw[offset:offset+4])[0]&0x7fffffff)%1000000).zfill(6)
def verify(m,otp):
    t=int(time.time())//30
    for step in (t-1,t,t+1):
        if step>m.last_step and hmac.compare_digest(code(__import__("cloud_security").decrypt_secret(m.secret),step),otp or ""):
            m.last_step=step;return True
    return False
class Password(BaseModel):
    password:str=Field(min_length=12,max_length=128)
class Confirm(Password):
    otp:str=Field(pattern=r"^[0-9]{6}$")
def check(u,b):
    throttle(("mfa",u.id))
    if not hmac.compare_digest(u.password,password_hash(b.password,u.password.split(":")[0])): raise HTTPException(401)
@router.post("/mfa/setup")
def setup(b:Password,u=Depends(current),s:Session=Depends(db)):
    check(u,b)
    m=s.get(MFA,u.id)
    if m and m.enabled: raise HTTPException(409)
    secret=base64.b32encode(secrets.token_bytes(20)).decode()
    if not m: m=MFA(user_id=u.id,secret=__import__("cloud_security").encrypt_secret(secret),enabled=False,last_step=-1);s.add(m)
    else: m.secret=__import__("cloud_security").encrypt_secret(secret);m.last_step=-1
    s.commit();return {"secret":secret}
@router.post("/mfa/confirm")
def confirm(b:Confirm,u=Depends(current),s:Session=Depends(db)):
    check(u,b)
    m=s.scalar(select(MFA).where(MFA.user_id==u.id).with_for_update())
    if not m or m.enabled or not verify(m,b.otp): raise HTTPException(400,"Invalid code")
    m.enabled=True
    s.execute(delete(Login).where(Login.user_id==u.id))
    audit(s,u,"mfa.enable",u.id);s.commit();return {"ok":True}
