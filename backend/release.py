import os
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import String, ForeignKey, select, delete
from sqlalchemy.orm import Mapped, mapped_column, Session
from main import Base, User, Login, db, throttle, password_hash, Credentials, owner
from cloud_security import consume_recovery
from mfa import MFA
from cloud import Subscription, TIERS
router=APIRouter()
class BillingLink(Base):
    __tablename__="billing_link_rc1"
    subscription_id:Mapped[str]=mapped_column(String(255),primary_key=True)
    clinic_id:Mapped[str]=mapped_column(ForeignKey("clinics.id"),unique=True)
class BillingEvent(Base):
    __tablename__="billing_event_rc1"
    id:Mapped[str]=mapped_column(String(255),primary_key=True)
class Recover(Credentials):
    recovery_code:str=Field(min_length=20,max_length=64)
    new_password:str=Field(min_length=12,max_length=128)
@router.post("/account/recover")
def recover(b:Recover,request:Request,s:Session=Depends(db)):
    import hmac
    throttle(("recover",b.email.lower()))
    throttle(("recover-ip",request.client.host if request.client else "unknown"))
    u=s.scalar(select(User).where(User.email==b.email.lower()).with_for_update())
    stored=u.password if u else "0"*32+":"+"0"*128
    if not hmac.compare_digest(stored,password_hash(b.password,stored.split(":")[0])) or not u:
        raise HTTPException(401,"Invalid recovery credentials")
    m=s.scalar(select(MFA).where(MFA.user_id==u.id).with_for_update())
    if not m or not m.enabled or not consume_recovery(s,u.id,b.recovery_code):
        raise HTTPException(401,"Invalid recovery credentials")
    u.password=password_hash(b.new_password)
    s.execute(delete(Login).where(Login.user_id==u.id))
    s.commit()
    return {"ok":True,"mfa_remains_enabled":True}
@router.get("/cloud/entitlements")
def entitlements(u=Depends(owner),s:Session=Depends(db)):
    row=s.get(Subscription,u.tenant_id)
    tier=row.tier if row else "free"
    return {"tier":tier,"portfolio_create":tier=="enterprise"}
@router.post("/cloud/webhook")
async def webhook(request:Request,s:Session=Depends(db)):
    key=os.getenv("STRIPE_SECRET_KEY","")
    secret=os.getenv("STRIPE_WEBHOOK_SECRET","")
    if not key.startswith("sk_test_") or not secret.startswith("whsec_"):
        raise HTTPException(503,"Sandbox not configured")
    import stripe
    body=bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body)>262144:raise HTTPException(413)
    try:event=stripe.Webhook.construct_event(bytes(body),request.headers.get("stripe-signature",""),secret)
    except (ValueError,stripe.SignatureVerificationError):raise HTTPException(400,"Invalid signature")
    if event.get("livemode") is not False:raise HTTPException(400,"Sandbox only")
    if s.get(BillingEvent,event["id"]):return {"ok":True}
    obj=event["data"]["object"]
    if event["type"] in ("customer.subscription.updated","customer.subscription.deleted","customer.subscription.created"):
        # Retrieve current state, not potentially stale event payload.
        try: sub=stripe.StripeClient(key).v1.subscriptions.retrieve(obj["id"])
        except stripe.StripeError:raise HTTPException(502,"Billing unavailable")
        meta=sub.get("metadata",{})
        clinic=meta.get("clinic_id")
        from main import Clinic
        if not clinic or not s.scalar(select(Clinic).where(Clinic.id==clinic).with_for_update()):
            raise HTTPException(400,"Unknown clinic")
        link=s.get(BillingLink,sub.id)
        existing=s.scalar(select(BillingLink).where(BillingLink.clinic_id==clinic))
        if existing and existing.subscription_id!=sub.id:raise HTTPException(409,"Multiple subscriptions require reconciliation")
        if link and link.clinic_id!=clinic:raise HTTPException(409)
        if not link:s.add(BillingLink(subscription_id=sub.id,clinic_id=clinic))
        prices=[i["price"]["id"] for i in sub["items"]["data"]]
        tier=next((t for t in ("professional","enterprise") if prices==[os.getenv("STRIPE_PRICE_"+t.upper())]),"free")
        if sub.status not in ("active","trialing"):tier="free"
        row=s.get(Subscription,clinic)
        if not row:row=Subscription(clinic_id=clinic);s.add(row)
        row.tier=tier
    s.add(BillingEvent(id=event["id"]))
    from sqlalchemy.exc import IntegrityError
    try:s.commit()
    except IntegrityError:s.rollback();raise HTTPException(409,"Retry event")
    return {"ok":True}
