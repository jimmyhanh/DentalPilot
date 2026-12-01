"""Synthetic-only research. No patient inputs or automatic clinical actions."""
import os, asyncio
from typing import Literal
from typing_extensions import TypedDict
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import String, ForeignKey, JSON, select
from sqlalchemy.orm import Mapped, mapped_column
from main import Base, db, audit, uid, now, throttle
from office import editor
from ai_engine import OllamaProvider

router=APIRouter(prefix="/mind")
CASES={
 "caries_demo":{"radiology":"Simulated posterior radiolucency","caries":"Simulated candidate lesion"},
 "perio_demo":{"periodontics":"Simulated bleeding on probing"},
 "urgent_demo":{"oral_pathology":"Simulated facial swelling and difficulty swallowing"},
 "endo_demo":{"endodontics":"Simulated pain history without testing"},
 "restorative_demo":{"prosthodontics":"Simulated damaged restoration"},
}
MISSING={
 "radiology":"Original diagnostic-quality images and interpretation",
 "caries":"Clinical examination and lesion activity assessment",
 "periodontics":"Six-site probing, attachment levels and radiographs",
 "endodontics":"Pulp sensibility and periapical examination",
 "oral_pathology":"Tissue examination, history and appropriate referral assessment",
 "prosthodontics":"Restorability, occlusion and structural examination",
}
class RunInput(BaseModel):
    model_config={"extra":"forbid"}
    case_id: Literal["caries_demo","perio_demo","urgent_demo","endo_demo","restorative_demo"]
    deepseek: bool=False
class ReviewInput(BaseModel):
    model_config={"extra":"forbid"}
    decision: Literal["accepted_for_research","rejected"]
class State(TypedDict,total=False):
    case_id:str
    deepseek:bool
    findings:list[dict]
    warnings:list[str]
    critique:str
    reviewer_status:str
    coordinator:str

def specialty(case_id, name):
    evidence=CASES[case_id].get(name)
    return {"agent":name,"evidence":[{"source":f"fixture:{case_id}:{name}","observation":evidence}] if evidence else [],
            "missing":[MISSING[name]],"uncertainty":"high" if evidence else "insufficient_evidence",
            "conclusion":"No diagnosis established","method":"deterministic_fixture_rules_v1"}

def reconcile(s):
    return {"findings":[specialty(s["case_id"],n) for n in MISSING]}
def safety(s):
    warnings=["Synthetic research only; no diagnosis or treatment established."]
    if s["case_id"]=="urgent_demo":
        warnings.append("Simulated emergency red flag: facial swelling with difficulty swallowing.")
    return {"warnings":warnings}
async def secondary(s):
    if not s["deepseek"]: return {"reviewer_status":"not_requested","critique":""}
    if os.getenv("MIND_DEEPSEEK_ENABLED")!="true":
        return {"reviewer_status":"disabled","critique":""}
    try:
        text=await asyncio.wait_for(OllamaProvider(os.getenv("OLLAMA_MODEL","deepseek-r1:8b")).review(
            "Critique missing evidence only in this fixed fictional case: "+str(CASES[s["case_id"]])),timeout=30)
        return {"reviewer_status":"unverified_model_output","critique":text}
    except Exception:
        return {"reviewer_status":"unavailable","critique":""}
def build_graph():
    from langgraph.graph import StateGraph, START, END
    g=StateGraph(State)
    g.add_node("specialties",reconcile); g.add_node("safety",safety); g.add_node("secondary",secondary)
    g.add_edge(START,"specialties"); g.add_edge("specialties","safety"); g.add_edge("safety","secondary"); g.add_edge("secondary",END)
    return g.compile()
async def execute(case_id,deepseek=False):
    if case_id not in CASES: raise ValueError("Unknown fixture")
    s={"case_id":case_id,"deepseek":deepseek}
    try: graph=build_graph()
    except ImportError:
        s.update(reconcile(s)); s.update(safety(s)); s.update(await secondary(s))
        return {**s,"coordinator":"sequential_fallback"}
    return {**await graph.ainvoke(s),"coordinator":"langgraph"}
class MindRun(Base):
    __tablename__="mind_runs_v7"
    id:Mapped[str]=mapped_column(String(36),primary_key=True)
    tenant_id:Mapped[str]=mapped_column(ForeignKey("clinics.id"),index=True)
    data:Mapped[dict]=mapped_column(JSON)

@router.post("/runs",status_code=201)
def run(b:RunInput,u=Depends(editor),s=Depends(db)):
    throttle(("mind",u.id))
    result=asyncio.run(execute(b.case_id,b.deepseek))
    rid=uid()
    data={**result,"id":rid,"synthetic":True,"status":"unreviewed","created_at":now().isoformat(),"created_by":u.id}
    s.add(MindRun(id=rid,tenant_id=u.tenant_id,data=data)); audit(s,u,"mind.run",rid); s.commit()
    return data
@router.get("/runs")
def runs(u=Depends(editor),s=Depends(db)):
    result=[r.data for r in s.scalars(select(MindRun).where(MindRun.tenant_id==u.tenant_id).limit(100))]
    audit(s,u,"mind.read",u.tenant_id); s.commit(); return result
@router.post("/runs/{rid}/review")
def review(rid:str,b:ReviewInput,u=Depends(editor),s=Depends(db)):
    r=s.scalar(select(MindRun).where(MindRun.id==rid,MindRun.tenant_id==u.tenant_id).with_for_update())
    if not r: raise HTTPException(404)
    if r.data["status"]!="unreviewed": raise HTTPException(409,"Already reviewed")
    r.data={**r.data,"status":b.decision,"reviewed_by":u.id,"reviewed_at":now().isoformat()}
    result=r.data; audit(s,u,"mind.review",rid); s.commit(); return result
