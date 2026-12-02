"""Fixed synthetic fixtures only; no uploads or patient data sent to providers."""
import os, hashlib, asyncio
from typing import Literal, Protocol
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import ForeignKey, JSON, String, select
from sqlalchemy.orm import Mapped, mapped_column
from main import Base, db, patient, audit, uid, now
from office import clinical_user, editor

router=APIRouter()
class RunRequest(BaseModel):
    model_config={"extra":"forbid"}
    case_id: Literal["bitewing_demo","periapical_demo"]
    provider: Literal["fixture","yolo","monai","medgemma"]="fixture"

def preprocess(case_id):
    if case_id not in ("bitewing_demo","periapical_demo"): raise ValueError("Unknown fixture")
    # Deterministic grayscale raster, nearest-neighbor resize to 128x64.
    raw=bytes(180 if any(abs(x-c)<8 and 8<y<52 for c in (16,40,64,88,112)) else 25 for y in range(64) for x in range(128))
    if case_id=="bitewing_demo":
        raw=bytes(45 if 45<x<51 and 20<y<27 else raw[y*128+x] for y in range(64) for x in range(128))
    large=bytes(raw[(y//2)*128+x//2] for y in range(128) for x in range(256))
    raw=bytes(large[(y*2)*256+x*2] for y in range(64) for x in range(128))
    lo,hi=min(raw),max(raw)
    pixels=bytes(round((v-lo)*255/(hi-lo)) for v in raw)
    return pixels

class Finding(BaseModel):
    kind: Literal["tooth_localization","caries_candidate"]
    box: tuple[float,float,float,float]
    @model_validator(mode="after")
    def valid_box(self):
        x,y,w,h=self.box
        if not (0<=x<1 and 0<=y<1 and 0<w<=1-x and 0<h<=1-y): raise ValueError("Invalid box")
        return self
class ImagingProvider(Protocol):
    async def infer(self, pixels: bytes, case_id: str) -> list[Finding]: ...
class FixtureProvider:
    async def infer(self,pixels,case_id):
        out=[Finding(kind="tooth_localization",box=(.25,.15,.12,.65))]
        if case_id=="bitewing_demo": out.append(Finding(kind="caries_candidate",box=(.35,.31,.05,.11)))
        return out
class YOLOProvider:
    async def infer(self,pixels,case_id):
        raise NotImplementedError("Validated weights and adapter required")
class MONAIProvider:
    async def infer(self,pixels,case_id):
        raise NotImplementedError("Validated segmentation adapter required")
class MedGemmaResearch:
    async def review(self,case_id):
        # Text-only research via explicitly enabled local Ollama model.
        if os.getenv("VISION_MEDGEMMA_ENABLED")!="true": raise NotImplementedError("MedGemma disabled")
        from ai_engine import OllamaProvider
        return await OllamaProvider(os.environ["VISION_MEDGEMMA_MODEL"]).review(
            "Synthetic geometric dental image fixture "+case_id+". Discuss limitations of this simulation only. No image was supplied.")

class VisionRun(Base):
    __tablename__="vision_runs_v6"
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id: Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    patient_id: Mapped[str]=mapped_column(ForeignKey("patient_v2.id"),index=True)
    data: Mapped[dict]=mapped_column(JSON)

class Review(BaseModel):
    model_config={"extra":"forbid"}
    decision: Literal["accepted_for_research","rejected"]
    note: str=Field("",max_length=1000)

@router.get("/vision/fixtures/{case_id}")
def fixture(case_id:str,u=Depends(clinical_user)):
    from fastapi.responses import Response
    try: pixels=preprocess(case_id)
    except ValueError: raise HTTPException(404)
    # PNG generated with standard library; no arbitrary file access.
    import struct,zlib
    def chunk(k,v): return struct.pack(">I",len(v))+k+v+struct.pack(">I",zlib.crc32(k+v))
    png=b"\\x89PNG\\r\\n\\x1a\\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",128,64,8,0,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(b"\\0"+pixels[i:i+128] for i in range(0,len(pixels),128))))+chunk(b"IEND",b"")
    return Response(png,media_type="image/png")

@router.post("/patients/{id}/vision",status_code=201)
def run(id:str,b:RunRequest,u=Depends(editor),s=Depends(db)):
    if patient(s,u,id).archived: raise HTTPException(409,"Archived patient")
    pixels=preprocess(b.case_id)
    try:
        if b.provider=="medgemma":
            commentary=asyncio.run(MedGemmaResearch().review(b.case_id)); findings=[]
        else:
            commentary=None
            findings=asyncio.run({"fixture":FixtureProvider,"yolo":YOLOProvider,"monai":MONAIProvider}[b.provider]().infer(pixels,b.case_id))
    except (NotImplementedError,KeyError): raise HTTPException(503,"Provider not configured")
    except Exception: raise HTTPException(502,"Provider failed")
    rid=uid()
    data={"id":rid,"case_id":b.case_id,"provider":b.provider,"image_sha256":hashlib.sha256(pixels).hexdigest(),"created_at":now().isoformat(),"status":"unreviewed","synthetic":True,"findings":[f.model_dump(mode="json") for f in findings],"commentary":commentary,"warning":"Research only; fixture boxes are simulated, not diagnoses."}
    s.add(VisionRun(id=rid,tenant_id=u.tenant_id,patient_id=id,data=data)); audit(s,u,"vision.run",id); s.commit()
    return data

@router.get("/patients/{id}/vision")
def runs(id:str,u=Depends(clinical_user),s=Depends(db)):
    patient(s,u,id)
    rows=list(s.scalars(select(VisionRun).where(VisionRun.patient_id==id,VisionRun.tenant_id==u.tenant_id).limit(100)))
    result=[r.data for r in rows]; audit(s,u,"vision.read",id); s.commit(); return result

@router.post("/patients/{id}/vision/{rid}/review")
def review(id:str,rid:str,b:Review,u=Depends(editor),s=Depends(db)):
    if patient(s,u,id).archived: raise HTTPException(409,"Archived patient")
    r=s.scalar(select(VisionRun).where(VisionRun.id==rid,VisionRun.patient_id==id,VisionRun.tenant_id==u.tenant_id).with_for_update())
    if not r: raise HTTPException(404)
    if r.data["status"]!="unreviewed": raise HTTPException(409,"Already reviewed")
    r.data={**r.data,"status":b.decision,"review_note":b.note,"reviewer":u.id,"reviewed_at":now().isoformat()}
    result=r.data; audit(s,u,"vision.review",id); s.commit(); return result
