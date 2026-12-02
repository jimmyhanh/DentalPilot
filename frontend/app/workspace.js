"use client";
import {useState} from "react";
const numbers=Array.from({length:32},(_,i)=>i+1);
const surfaces=["M","D","B","L","O/I"], sites=["MB","B","DB","ML","L","DL"];
export default function Workspace({api,me,rows}){
 const [id,I]=useState(""),[data,D]=useState(null),[tooth,T]=useState(1),[msg,M]=useState(""),[zoom,Z]=useState(1),[contrast,C]=useState(1),[label,L]=useState(""),[busy,B]=useState(false);
 const editable=["owner","dentist"].includes(me.role);
 if(me.role==="receptionist") return null;
 const active=rows.some(p=>p.id===id&&!p.archived);
 const t=data?.teeth.find(x=>x.number===tooth)||{number:tooth,status:"unrecorded",surfaces:{}};
 const q=data?.perio.find(x=>x.number===tooth)||{number:tooth,sites:{}};
 function update(key,value){D(old=>({...old,[key]:value}));}
 function replace(key,value){D(old=>({...old,[key]:[...old[key].filter(x=>x.number!==tooth),value]}));}
 async function load(){B(true);D(null);M("");try{D(await api(`/patients/${id}/workspace`));}catch(e){M(e.message)}finally{B(false)}}
 async function save(){B(true);M("");try{D(await api(`/patients/${id}/workspace`,"PUT",data));M("Workspace saved")}catch(e){M(e.message)}finally{B(false)}}
 return <div className="card"><h2>Digital dental workspace</h2><p>Synthetic records only. Not a diagnostic imaging tool.</p>
 <label>Patient<select disabled={busy} value={id} onChange={e=>{I(e.target.value);D(null);M("")}}><option value="">Select patient</option>{rows.filter(p=>!p.archived).map(p=><option key={p.id} value={p.id}>{p.display_name}</option>)}</select></label><button disabled={!active||busy} onClick={load}>Load workspace</button><p role="status">{msg}</p>
 {data&&active&&<><fieldset disabled={busy}><legend>Odontogram — Universal numbering</legend><div className="toothgrid">{numbers.map(n=><button type="button" key={n} aria-pressed={tooth===n} onClick={()=>T(n)}>{n} · {data.teeth.find(x=>x.number===n)?.status||"unrecorded"}</button>)}</div></fieldset>
 <fieldset disabled={!editable||busy}><legend>Tooth {tooth}</legend><label>Status<select value={t.status} onChange={e=>replace("teeth",{...t,status:e.target.value})}>{["unrecorded","present","missing","implant"].map(v=><option key={v}>{v}</option>)}</select></label>{surfaces.map(s=><label key={s}>Surface {s}<select value={t.surfaces[s]||"unrecorded"} onChange={e=>replace("teeth",{...t,surfaces:{...t.surfaces,[s]:e.target.value}})}>{["unrecorded","sound","suspected_caries","restoration"].map(v=><option key={v}>{v}</option>)}</select></label>)}
 <h3>Periodontal measurements (mm)</h3>{sites.map(s=><div key={s}><strong>{s}</strong>{["depth","recession"].map(k=><label key={k}>{k}<input type="number" min={k==="depth"?0:-10} max={20} value={q.sites[s]?.[k]??""} onChange={e=>replace("perio",{...q,sites:{...q.sites,[s]:{...q.sites[s],[k]:e.target.value===""?null:Number(e.target.value)}}})}/></label>)}<label>Bleeding<select value={q.sites[s]?.bleeding==null?"unknown":String(q.sites[s].bleeding)} onChange={e=>replace("perio",{...q,sites:{...q.sites,[s]:{...q.sites[s],bleeding:e.target.value==="unknown"?null:e.target.value==="true"}}})}><option>unknown</option><option value="true">Yes</option><option value="false">No</option></select></label></div>)}
 <h3>Clinical examination</h3>{["findings","notes"].map(k=><label key={k}>{k}<textarea maxLength={10000} value={data.exam[k]} onChange={e=>update("exam",{...data.exam,[k]:e.target.value})}/></label>)}</fieldset>
 <h3>Synthetic radiograph illustration</h3><label>Zoom<input type="range" min="1" max="3" step=".1" value={zoom} onChange={e=>Z(+e.target.value)}/></label><label>Contrast<input type="range" min=".5" max="2" step=".1" value={contrast} onChange={e=>C(+e.target.value)}/></label>
 <label>Annotation text<input value={label} maxLength={200} onChange={e=>L(e.target.value)}/></label><p>Click image to place annotation; keyboard users can add a centered annotation.</p><button disabled={!editable||busy||!label.trim()||data.annotations.length>=100} onClick={()=>{update("annotations",[...data.annotations,{x:.5,y:.5,label:label.trim()}]);L("")}}>Add centered annotation</button>
 <div style={{overflow:"auto",maxHeight:400}}><svg viewBox="0 0 400 200" width={400*zoom} style={{display:"block",filter:`contrast(${contrast})`}} onClick={e=>{if(!editable||busy||!label.trim()||data.annotations.length>=100)return;const r=e.currentTarget.getBoundingClientRect();update("annotations",[...data.annotations,{x:(e.clientX-r.left)/r.width,y:(e.clientY-r.top)/r.height,label:label.trim()}]);L("")}}><rect width="400" height="200" fill="#222"/>{[50,125,200,275,350].map(x=><path key={x} d={`M${x-28} 65 Q${x} 35 ${x+28} 65 L${x+20} 105 L${x+10} 170 L${x} 115 L${x-10} 170 L${x-20} 105 Z`} fill="#aaa" stroke="#eee"/>)}{data.annotations.map((a,i)=><g key={i}><circle cx={a.x*400} cy={a.y*200} r="5" fill="orange"/><text x={a.x*400} y={a.y*200-8} fill="white" fontSize="10">{i+1}</text></g>)}</svg></div>
 {data.annotations.map((a,i)=><p key={i}>{i+1}. {a.label} <button disabled={!editable||busy} onClick={()=>update("annotations",data.annotations.filter((_,j)=>j!==i))}>Remove</button></p>)}
 <button disabled={!editable||busy} onClick={save}>Save workspace</button></>}
 </div>
}
