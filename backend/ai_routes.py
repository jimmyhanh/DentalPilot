import os, asyncio
from fastapi import APIRouter, Depends, HTTPException
from main import current, User
from ai_engine import ReviewRequest, run_case
router=APIRouter(prefix="/research")
limit=asyncio.Semaphore(1)
@router.post("/review")
async def review(body:ReviewRequest, user:User=Depends(current)):
    if user.role not in ("owner","dentist"): raise HTTPException(403)
    if os.getenv("AI_RESEARCH_ENABLED")!="true": raise HTTPException(503,"Research disabled")
    if limit.locked(): raise HTTPException(429,"Research busy")
    async with limit:
        try:
            result=await asyncio.wait_for(run_case(body.case_id),timeout=250)
        except Exception:
            raise HTTPException(503,"Research provider unavailable")
    return result
