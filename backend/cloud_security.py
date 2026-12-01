import os, hashlib, secrets, hmac
from cryptography.fernet import Fernet
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import String, ForeignKey, select, delete
from sqlalchemy.orm import Mapped,mapped_column,Session
from main import Base, current, db, throttle, Login, audit
from mfa import MFA, Confirm, check, verify
router=APIRouter()
def cipher():
    key=os.getenv("MFA_ENCRYPTION_KEY")
    if not key: raise HTTPException(503,"MFA encryption key not configured")
    return Fernet(key.encode())
def encrypt_secret(secret):return "enc:"+cipher().encrypt(secret.encode()).decode()
def decrypt_secret(value):
    if value.startswith("enc:"):return cipher().decrypt(value[4:].encode()).decode()
    return value # legacy enrollment; migrate offline
class Recovery(Base):
    __tablename__="recovery_v9"
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[str]=mapped_column(ForeignKey("users.id"),index=True)
def hash_code(value):return hashlib.sha256(value.encode()).hexdigest()
def consume_recovery(s,user_id,value):
    result=s.execute(delete(Recovery).where(Recovery.user_id==user_id,Recovery.digest==hash_code(value)))
    return result.rowcount==1
@router.post("/mfa/recovery")
def recovery(b:Confirm,u=Depends(current),s:Session=Depends(db)):
    check(u,b)
    m=s.scalar(select(MFA).where(MFA.user_id==u.id).with_for_update())
    if not m or not m.enabled or not verify(m,b.otp):raise HTTPException(401,"Invalid code")
    s.execute(delete(Recovery).where(Recovery.user_id==u.id))
    codes=[secrets.token_urlsafe(24) for _ in range(8)]
    s.add_all([Recovery(user_id=u.id,digest=hash_code(c)) for c in codes])
    audit(s,u,"mfa.recovery",u.id);s.commit()
    return {"codes":codes}
def distributed_limit(key):
    import redis
    client=redis.Redis.from_url(os.environ["RATE_LIMIT_URL"],socket_timeout=2)
    name="dental:limit:"+hashlib.sha256(repr(key).encode()).hexdigest()
    try:
        n=client.eval("local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],60) end; return n",1,name)
    except redis.RedisError:raise HTTPException(503,"Rate limiter unavailable")
    if n>10:raise HTTPException(429,"Try later")
