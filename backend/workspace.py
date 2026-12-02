from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import ForeignKey, JSON, select, String
from sqlalchemy.orm import Mapped, mapped_column
from main import Base, db, patient, audit, uid, now, Patient
from office import clinical_user, editor

router = APIRouter()
class Workspace(Base):
    __tablename__ = "workspace_v5"
    id: Mapped[str] = mapped_column(ForeignKey("patient_v2.id"), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(ForeignKey("clinics.id"), index=True)
    data: Mapped[dict] = mapped_column(JSON)

class WorkspaceVersion(Base):
    __tablename__="workspace_versions_v6"
    id: Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id: Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    patient_id: Mapped[str]=mapped_column(ForeignKey("patient_v2.id"),index=True)
    data: Mapped[dict]=mapped_column(JSON)

class Tooth(BaseModel):
    number: int = Field(ge=1, le=32)
    status: Literal["unrecorded","present","missing","implant"] = "unrecorded"
    surfaces: dict[Literal["M","D","B","L","O/I"], Literal["unrecorded","sound","suspected_caries","restoration"]] = Field(default_factory=dict)
class Site(BaseModel):
    depth: int | None = Field(None, ge=0, le=20)
    recession: int | None = Field(None, ge=-10, le=20)
    bleeding: bool | None = None
class Perio(BaseModel):
    number: int = Field(ge=1, le=32)
    sites: dict[Literal["MB","B","DB","ML","L","DL"], Site] = Field(default_factory=dict)
class Annotation(BaseModel):
    x: float = Field(ge=0, le=1)
    y: float = Field(ge=0, le=1)
    label: str = Field(min_length=1,max_length=200)
class Exam(BaseModel):
    findings: str = Field("",max_length=10000)
    notes: str = Field("",max_length=10000)
class Chart(BaseModel):
    revision: int | None = Field(None, ge=0)
    model_config = {"extra":"forbid"}
    teeth: list[Tooth] = Field(default_factory=list,max_length=32)
    perio: list[Perio] = Field(default_factory=list,max_length=32)
    annotations: list[Annotation] = Field(default_factory=list,max_length=100)
    exam: Exam = Field(default_factory=Exam)
    @model_validator(mode="after")
    def unique(self):
        for rows in (self.teeth,self.perio):
            if len({r.number for r in rows}) != len(rows):
                raise ValueError("Duplicate tooth")
        return self

@router.get("/patients/{id}/workspace")
def read_workspace(id:str,u=Depends(clinical_user),s=Depends(db)):
    patient(s,u,id)
    row=s.scalar(select(Workspace).where(Workspace.id==id,Workspace.tenant_id==u.tenant_id))
    result={**row.data,"revision":row.data.get("revision",0)} if row else Chart(revision=0).model_dump()
    audit(s,u,"workspace.read",id); s.commit()
    return result

@router.put("/patients/{id}/workspace")
def save_workspace(id:str,b:Chart,u=Depends(editor),s=Depends(db)):
    patient(s,u,id)
    locked=s.scalar(select(Patient).where(Patient.id==id,Patient.tenant_id==u.tenant_id).with_for_update().execution_options(populate_existing=True))
    if locked.archived: raise HTTPException(409,"Archived patient")
    row=s.scalar(select(Workspace).where(Workspace.id==id,Workspace.tenant_id==u.tenant_id))
    revision=row.data.get("revision",0) if row else 0
    if (b.revision is None and row is not None) or (b.revision is not None and b.revision!=revision):
        raise HTTPException(409,"Workspace changed; reload before saving")
    result={**b.model_dump(),"revision":revision+1}
    if row:
        s.add(WorkspaceVersion(id=uid(),tenant_id=u.tenant_id,patient_id=id,data={"chart":row.data,"superseded_by":u.id,"superseded_at":now().isoformat()}))
        row.data=result
    else: s.add(Workspace(id=id,tenant_id=u.tenant_id,data=result))
    audit(s,u,"workspace.update",id); s.commit()
    return result


@router.get("/patients/{id}/workspace/history")
def history(id:str,u=Depends(clinical_user),s=Depends(db)):
    patient(s,u,id)
    result=[{"id":r.id,**r.data} for r in s.scalars(select(WorkspaceVersion).where(WorkspaceVersion.patient_id==id,WorkspaceVersion.tenant_id==u.tenant_id).order_by(WorkspaceVersion.data["superseded_at"].as_string().desc(),WorkspaceVersion.id).limit(100))]
    audit(s,u,"workspace.history",id); s.commit(); return result
