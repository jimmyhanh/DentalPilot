import os, secrets
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import String, ForeignKey, select, text
from sqlalchemy.orm import Mapped, mapped_column, Session
from main import Base, Clinic, User, owner, db, uid, password_hash, Credentials, engine, throttle
from sqlalchemy.exc import IntegrityError
router=APIRouter()
class Portfolio(Base):
    __tablename__="portfolio_v9"
    clinic_id:Mapped[str]=mapped_column(ForeignKey("clinics.id"),primary_key=True)
    manager_id:Mapped[str]=mapped_column(ForeignKey("users.id"),index=True)
class Subscription(Base):
    __tablename__="subscription_v9"
    clinic_id:Mapped[str]=mapped_column(ForeignKey("clinics.id"),primary_key=True)
    tier:Mapped[str]=mapped_column(String(20),default="free")
    checkout_id:Mapped[str|None]=mapped_column(String(255),nullable=True)
class NewClinic(Credentials):
    name:str=Field(min_length=1,max_length=120)
@router.get("/cloud/clinics")
def clinics(u=Depends(owner),s:Session=Depends(db)):
    ids=[u.tenant_id]+list(s.scalars(select(Portfolio.clinic_id).where(Portfolio.manager_id==u.id)))
    return [{"id":c.id,"name":c.name} for c in s.scalars(select(Clinic).where(Clinic.id.in_(ids)))]
@router.post("/cloud/clinics",status_code=201)
def create(b:NewClinic,u=Depends(owner),s:Session=Depends(db)):
    throttle(("cloud-create",u.id))
    if os.getenv("ENFORCE_ENTITLEMENTS")=="true":
        sub=s.get(Subscription,u.tenant_id)
        if not sub or sub.tier!="enterprise":raise HTTPException(403,"Enterprise required")
    c=Clinic(id=uid(),name=b.name);s.add(c);s.flush()
    s.add(User(id=uid(),tenant_id=c.id,email=b.email.lower(),password=password_hash(b.password),role="owner"))
    s.add(Portfolio(clinic_id=c.id,manager_id=u.id))
    try:s.commit()
    except IntegrityError:s.rollback();raise HTTPException(409,"Account unavailable")
    return {"id":c.id}
TIERS={"free":0,"professional":1,"enterprise":2}
@router.get("/cloud/subscription")
def subscription(u=Depends(owner),s:Session=Depends(db)):
    row=s.get(Subscription,u.tenant_id)
    return {"tier":row.tier if row else "free","available":list(TIERS),"sandbox":True}
class Checkout(BaseModel):
    tier:str
@router.post("/cloud/checkout")
def checkout(b:Checkout,u=Depends(owner),s:Session=Depends(db)):
    throttle(("checkout",u.id))
    key=os.getenv("STRIPE_SECRET_KEY","")
    price=os.getenv("STRIPE_PRICE_"+b.tier.upper(),"") if b.tier in ("professional","enterprise") else ""
    if not key.startswith("sk_test_") or not price.startswith("price_"):raise HTTPException(503,"Sandbox not configured")
    import stripe
    origin=os.environ.get("APP_ORIGIN","http://localhost:3000")
    try:
        result=stripe.StripeClient(key).v1.checkout.sessions.create({"mode":"subscription","line_items":[{"price":price,"quantity":1}],"success_url":origin+"/?billing=success","cancel_url":origin+"/?billing=cancel","client_reference_id":u.tenant_id,"metadata":{"tier":b.tier},"subscription_data":{"metadata":{"clinic_id":u.tenant_id}}})
    except stripe.StripeError:raise HTTPException(502,"Sandbox unavailable")
    return {"url":result.url,"note":"Activation requires verified subscription webhook"}
@router.get("/ready")
def ready():
    try:
        with engine.connect() as c:c.execute(text("SELECT 1"))
    except Exception:raise HTTPException(503,"Database unavailable")
    return {"status":"ready"}

from fastapi.responses import PlainTextResponse
@router.get("/metrics",response_class=PlainTextResponse)
def metrics():
    try:
        with engine.connect() as c:c.execute(text("SELECT 1"))
        value=1
    except Exception:value=0
    return "# TYPE dental_database_up gauge\\n"+"dental_database_up "+str(value)+"\\n"
