"use client";
import {useState} from "react";
export default function Vision({api,me,rows}){
 const [id,I]=useState(""),[caseId,C]=useState("bitewing_demo"),[provider,P]=useState("fixture"),[runs,R]=useState([]),[msg,M]=useState(""),[busy,B]=useState(false),[loaded,L]=useState("");
 if(me.role==="receptionist")return null;
 const edit=["owner","dentist"].includes(me.role), active=rows.some(r=>r.id===id&&!r.archived);
 const url=`/patients/${id}/vision`;
 async function act(fn){B(true);M("");try{await fn();R(await api(url));L(id)}catch(e){M(e.message)}finally{B(false)}}
 return <div className="card"><h2>DentalPilot Vision — synthetic research</h2><p>Geometric fixtures only. Simulated boxes are not clinical findings.</p>
 <label>Patient<select disabled={busy} value={id} onChange={e=>{I(e.target.value);R([]);L("");M("")}}><option value="">Select</option>{rows.filter(r=>!r.archived).map(r=><option key={r.id} value={r.id}>{r.display_name}</option>)}</select></label>
 <label>Fixture<select value={caseId} onChange={e=>C(e.target.value)}><option>bitewing_demo</option><option>periapical_demo</option></select></label>
 <label>Provider<select value={provider} onChange={e=>P(e.target.value)}><option value="fixture">Simulated fixture</option><option value="medgemma">MedGemma text research (optional)</option><option value="yolo">YOLO (interface only)</option><option value="monai">MONAI (interface only)</option></select></label>
 <button disabled={!active||busy} onClick={()=>act(async()=>{})}>Load research history</button><button disabled={!active||busy||!edit} onClick={()=>act(()=>api(url,"POST",{case_id:caseId,provider}))}>Run research</button><p role="status">{msg}</p>
 {loaded===id&&active&&runs.map(r=><article key={r.id}><strong>{r.provider} · {r.status}</strong><p>{r.warning}</p><svg viewBox="0 0 128 64" width="100%" style={{maxWidth:512}}><image href={`/api/vision/fixtures/${r.case_id}`} width="128" height="64"/>{r.findings.map((f,i)=><rect key={i} x={f.box[0]*128} y={f.box[1]*64} width={f.box[2]*128} height={f.box[3]*64} fill="none" stroke="orange" strokeWidth=".6"/>)}</svg>{r.findings.map((f,i)=><p key={i}>{f.kind}</p>)}{r.commentary&&<p>{r.commentary}</p>}{edit&&r.status==="unreviewed"&&["accepted_for_research","rejected"].map(decision=><button key={decision} disabled={busy} onClick={()=>act(()=>api(`${url}/${r.id}/review`,"POST",{decision}))}>{decision}</button>)}</article>)}</div>
}
