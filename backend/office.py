from datetime import datetime, timezone
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, AwareDatetime
from sqlalchemy import String, ForeignKey, JSON, select, DateTime
from sqlalchemy.orm import Mapped, mapped_column, Session
from main import Base, User, db, current, owner, patient, audit, uid, Login, REVOKED_CREDENTIAL
router=APIRouter()
class Profile(Base):
    __tablename__="profiles_v4"
    id: Mapped[str]=mapped_column(ForeignKey("patient_v2.id"),primary_key=True)
    tenant_id: Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    demographics: Mapped[dict]=mapped_column(JSON)
    clinical: Mapped[dict]=mapped_column(JSON)
class Appointment(Base):
    __tablename__="appointments_v4"
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id: Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    patient_id: Mapped[str]=mapped_column(ForeignKey("patient_v2.id"))
    starts: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    ends: Mapped[datetime]=mapped_column(DateTime(timezone=True))
    reason: Mapped[str]=mapped_column(String(200))
    status: Mapped[str]=mapped_column(String(20))
class Demographics(BaseModel):
    address: str=Field("",max_length=500)
    emergency_name: str=Field("",max_length=100)
    emergency_phone: str=Field("",max_length=40)
class Allergy(BaseModel):
    allergen: str=Field(min_length=1,max_length=100)
    reaction: str=Field("",max_length=300)
    severity: Literal["unknown","mild","moderate","severe"]="unknown"
class Medication(BaseModel):
    name: str=Field(min_length=1,max_length=100)
    dosage: str=Field("",max_length=100)
    frequency: str=Field("",max_length=100)
class Clinical(BaseModel):
    medical_history: str=Field("",max_length=10000)
    dental_history: str=Field("",max_length=10000)
    allergies: list[Allergy]=Field(default_factory=list,max_length=100)
    medications: list[Medication]=Field(default_factory=list,max_length=100)
class Booking(BaseModel):
    patient_id: str
    starts: AwareDatetime
    ends: AwareDatetime
    reason: Literal["Exam","Cleaning","Follow-up","Procedure","Other"]
    status: Literal["scheduled","cancelled","completed"]="scheduled"
def clinical_user(u=Depends(current)):
    if u.role not in ("owner","dentist","assistant"): raise HTTPException(403)
    return u
def editor(u=Depends(current)):
    if u.role not in ("owner","dentist"): raise HTTPException(403)
    return u
def profile(s,u,id,write=False):
    p=patient(s,u,id)
    if write and p.archived: raise HTTPException(409,"Archived patient")
    row=s.scalar(select(Profile).where(Profile.id==id,Profile.tenant_id==u.tenant_id))
    if not row and write:
        row=Profile(id=id,tenant_id=u.tenant_id,demographics={},clinical={}); s.add(row)
    return row
@router.get("/patients/{id}/profile")
def get_profile(id:str,u=Depends(current),s=Depends(db)):
    p=profile(s,u,id); audit(s,u,"profile.read",id); s.commit()
    return p.demographics if p else {}
@router.put("/patients/{id}/profile")
def put_profile(id:str,b:Demographics,u=Depends(current),s=Depends(db)):
    p=profile(s,u,id,True); p.demographics=b.model_dump(); audit(s,u,"profile.update",id); s.commit(); return p.demographics
@router.get("/patients/{id}/clinical")
def get_clinical(id:str,u=Depends(clinical_user),s=Depends(db)):
    p=profile(s,u,id); audit(s,u,"clinical.read",id); s.commit(); return p.clinical if p else {}
@router.put("/patients/{id}/clinical")
def put_clinical(id:str,b:Clinical,u=Depends(editor),s=Depends(db)):
    p=profile(s,u,id,True); p.clinical=b.model_dump(); audit(s,u,"clinical.update",id); s.commit(); return p.clinical
def booking_out(a):
    return {k:(getattr(a,k).replace(tzinfo=timezone.utc) if k in ("starts","ends") and getattr(a,k).tzinfo is None else getattr(a,k)) for k in ("id","patient_id","starts","ends","reason","status")}
@router.get("/appointments")
def appointments(start:AwareDatetime,end:AwareDatetime,u=Depends(current),s=Depends(db)):
    if end<=start or (end-start).days>93: raise HTTPException(422,"Invalid range")
    rows=list(s.scalars(select(Appointment).where(Appointment.tenant_id==u.tenant_id,Appointment.starts<end,Appointment.ends>start).order_by(Appointment.starts).limit(1000)))
    audit(s,u,"calendar.read",u.tenant_id); s.commit(); return [booking_out(a) for a in rows]
@router.post("/appointments",status_code=201)
@router.put("/appointments/{id}")
def save_booking(b:Booking,id:str|None=None,u=Depends(current),s=Depends(db)):
    p=patient(s,u,b.patient_id)
    if p.archived and b.status=="scheduled": raise HTTPException(409,"Archived patient")
    if b.ends<=b.starts: raise HTTPException(422,"Invalid time range")
    a=s.scalar(select(Appointment).where(Appointment.id==id,Appointment.tenant_id==u.tenant_id)) if id else None
    if id and not a: raise HTTPException(404)
    if not a: a=Appointment(id=uid(),tenant_id=u.tenant_id); s.add(a)
    for k,v in b.model_dump().items(): setattr(a,k,v.astimezone(timezone.utc) if k in ("starts","ends") else v)
    audit(s,u,"appointment.update" if id else "appointment.create",a.id); s.commit(); return booking_out(a)
@router.post("/staff/{id}/revoke")
def revoke(id: str, u=Depends(owner), s=Depends(db)):
    staff = s.scalar(
        select(User)
        .where(User.id == id, User.tenant_id == u.tenant_id, User.role != "owner")
        .with_for_update()
    )
    if not staff:
        raise HTTPException(404)
    if staff.password == REVOKED_CREDENTIAL:
        return {"ok": True}
    staff.password = REVOKED_CREDENTIAL
    for login in s.scalars(select(Login).where(Login.user_id == id)):
        s.delete(login)
    audit(s, u, "staff.revoke", id)
    s.commit()
    return {"ok": True}
