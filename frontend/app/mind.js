"use client";
import {useState} from "react";
export default function Mind({api,me}){
 const [caseId,C]=useState("caries_demo"),[deep,D]=useState(false),[runs,R]=useState([]),[busy,B]=useState(false),[msg,M]=useState("");
 if(!["owner","dentist"].includes(me.role))return null;
 async function act(fn){B(true);M("");try{await fn()}catch(e){M(e.message)}finally{B(false)}}
 async function load(){R(await api("/mind/runs"))}
 return <div className="card"><h2>DentalPilot Mind</h2><p>Fixed fictional cases only. No diagnosis or treatment. Model critique is unverified.</p>
 <fieldset disabled={busy}><legend>Research case</legend><label>Case<select value={caseId} onChange={e=>C(e.target.value)}>{["caries_demo","perio_demo","urgent_demo","endo_demo","restorative_demo"].map(c=><option key={c}>{c}</option>)}</select></label>
 <label><input type="checkbox" checked={deep} onChange={e=>D(e.target.checked)}/>Request optional DeepSeek critique</label>
 <button onClick={()=>act(async()=>{const x=await api("/mind/runs","POST",{case_id:caseId,deepseek:deep});R(old=>[x,...old])})}>Run research</button><button onClick={()=>act(load)}>Load history</button></fieldset><p role="status">{msg}</p>
 {runs.map(x=><article key={x.id}><h3>{x.case_id} · {x.status}</h3><p>{x.coordinator} · {x.reviewer_status}</p>{x.warnings.map(w=><p key={w}>{w}</p>)}{x.findings.map(f=><details key={f.agent}><summary>{f.agent} — {f.uncertainty}</summary>{f.evidence.map(e=><p key={e.source}>{e.observation} ({e.source})</p>)}<p>Missing: {f.missing.join(", ")}</p><p>{f.conclusion}</p></details>)}{x.critique&&<details><summary>Unverified model critique</summary><p>{x.critique}</p></details>}
 {x.status==="unreviewed"&&["accepted_for_research","rejected"].map(d=><button key={d} disabled={busy} onClick={()=>act(async()=>{const y=await api(`/mind/runs/${x.id}/review`,"POST",{decision:d});R(old=>old.map(v=>v.id===y.id?y:v))})}>{d==="rejected"?"Reject":"Accept for research only"}</button>)}</article>)}</div>
}
