from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from sqlalchemy import String, ForeignKey, JSON, Integer, select, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, Session
from main import Base, User, Patient, current, owner, db, uid, audit, now
router=APIRouter()
class Catalog(Base):
    __tablename__="catalog_v8"
    __table_args__=(UniqueConstraint("tenant_id","code"),)
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id:Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    code:Mapped[str]=mapped_column(String(30))
    description:Mapped[str]=mapped_column(String(200))
    fee:Mapped[int]=mapped_column(Integer)
class Plan(Base):
    __tablename__="plans_v8"
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id:Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    patient_id:Mapped[str]=mapped_column(ForeignKey("patient_v2.id"))
    content:Mapped[dict]=mapped_column(JSON)
    status:Mapped[str]=mapped_column(String(20))
    revision:Mapped[int]=mapped_column(Integer,default=0)
class CatalogInput(BaseModel):
    code:str=Field(min_length=1,max_length=30)
    description:str=Field(min_length=1,max_length=200)
    fee:int=Field(ge=0,le=100000000)
class Item(BaseModel):
    catalog_id:str
    tooth:int|None=Field(default=None,ge=1,le=32)
    phase:Literal["urgent","disease_control","restorative","maintenance"]
    insurance:int=Field(default=0,ge=0)
class PlanInput(BaseModel):
    items:list[Item]=Field(min_length=1,max_length=100)
    education:str=Field(default="",max_length=10000)
    alternatives:str=Field(default="",max_length=10000)
class Decision(BaseModel):
    revision:int=Field(ge=0)
    status:Literal["reviewed","consented","declined"]
    note:str=Field(min_length=1,max_length=2000)
def clinician(u:User=Depends(current)):
    if u.role not in ("owner","dentist"): raise HTTPException(403)
    return u
def patient_lock(s,u,id):
    p=s.scalar(select(Patient).where(Patient.id==id,Patient.tenant_id==u.tenant_id).with_for_update())
    if not p: raise HTTPException(404)
    return p
def out(p): return {"id":p.id,"status":p.status,"revision":p.revision,**p.content}
@router.get("/treatment/catalog")
def catalog(u=Depends(clinician),s:Session=Depends(db)):
    return [{"id":c.id,"code":c.code,"description":c.description,"fee":c.fee} for c in s.scalars(select(Catalog).where(Catalog.tenant_id==u.tenant_id).limit(500))]
@router.put("/treatment/catalog")
def save_catalog(b:CatalogInput,u=Depends(owner),s:Session=Depends(db)):
    c=s.scalar(select(Catalog).where(Catalog.tenant_id==u.tenant_id,Catalog.code==b.code).with_for_update())
    if not c:
        c=Catalog(id=uid(),tenant_id=u.tenant_id,code=b.code);s.add(c)
    c.description=b.description;c.fee=b.fee
    audit(s,u,"catalog.save",c.id);s.commit();return {"id":c.id}
@router.get("/patients/{id}/plans")
def plans(id:str,u=Depends(clinician),s:Session=Depends(db)):
    patient_lock(s,u,id)
    result=[out(p) for p in s.scalars(select(Plan).where(Plan.tenant_id==u.tenant_id,Plan.patient_id==id).limit(200))]
    audit(s,u,"plan.read",id);s.commit();return result
@router.post("/patients/{id}/plans",status_code=201)
def create_plan(id:str,b:PlanInput,u=Depends(clinician),s:Session=Depends(db)):
    if patient_lock(s,u,id).archived: raise HTTPException(409)
    items=[]
    for i in b.items:
        c=s.scalar(select(Catalog).where(Catalog.id==i.catalog_id,Catalog.tenant_id==u.tenant_id))
        if not c or i.insurance>c.fee: raise HTTPException(422,"Invalid procedure or estimate")
        items.append({**i.model_dump(),"code":c.code,"description":c.description,"fee":c.fee})
    total=sum(i["fee"] for i in items); insurance=sum(i["insurance"] for i in items)
    p=Plan(id=uid(),tenant_id=u.tenant_id,patient_id=id,status="draft",revision=0,content={"items":items,"education":b.education,"alternatives":b.alternatives,"total":total,"insurance":insurance,"patient_portion":total-insurance,"events":[]})
    s.add(p);audit(s,u,"plan.create",p.id);s.commit();return out(p)
@router.post("/patients/{id}/plans/{pid}/decision")
def decide(id:str,pid:str,b:Decision,u=Depends(clinician),s:Session=Depends(db)):
    if patient_lock(s,u,id).archived: raise HTTPException(409)
    p=s.scalar(select(Plan).where(Plan.id==pid,Plan.patient_id==id,Plan.tenant_id==u.tenant_id).with_for_update())
    if not p: raise HTTPException(404)
    if p.revision!=b.revision or b.status not in {"draft":["reviewed"],"reviewed":["consented","declined"]}.get(p.status,[]): raise HTTPException(409)
    p.content={**p.content,"events":[*p.content["events"],{"status":b.status,"note":b.note,"actor":u.id,"at":now().isoformat()}]}
    p.status=b.status;p.revision+=1;audit(s,u,"plan.decision",pid);s.commit();return out(p)
