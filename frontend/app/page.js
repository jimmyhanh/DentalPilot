"use client";
import {useState,useEffect} from "react";
import Treatment,{MFA} from "./treatment";
import Cloud from "./cloud";
import Office from "./office";
import Mind from "./mind";
import Vision from "./vision";
import Workspace from "./workspace";
const blank={display_name:"",dob:"",email:"",phone:""};
async function api(path,method="GET",body){
 const r=await fetch("/api"+path,{method,headers:{"Content-Type":"application/json","X-Dental-Request":"1"},...(body?{body:JSON.stringify(body)}:{})});
 if(!r.ok) throw Error(r.status===401?"Sign in required":`Request failed (${r.status})`);
 return r.json();
}
export default function Page(){
 const [me,M]=useState(null),[register,R]=useState(false),[error,E]=useState(""),[rows,P]=useState([]),[form,F]=useState(blank),[id,I]=useState(null),[q,Q]=useState(""),[arch,A]=useState(false),[busy,B]=useState(false);
 async function run(fn){B(true);E("");try{await fn()}catch(e){E(e.message)}finally{B(false)}}
 async function load(query=q,archived=arch){P(await api("/patients?q="+encodeURIComponent(query)+"&archived="+archived))}
 useEffect(()=>{api("/me").then(async u=>{M(u);await load()}).catch(()=>{})},[]);
 async function auth(e){e.preventDefault();const b=Object.fromEntries(new FormData(e.currentTarget));await run(async()=>{if(!b.otp)delete b.otp;if(!b.recovery_code)delete b.recovery_code;await api(register?"/register":"/login","POST",b);M(await api("/me"));await load()})}
 async function save(e){e.preventDefault();await run(async()=>{await api(id?"/patients/"+id:"/patients",id?"PUT":"POST",{...form,dob:form.dob||null,email:form.email||null,phone:form.phone||null});F(blank);I(null);await load()})}
 return <main><aside><h2>DentalPilot</h2><p>{me?.clinic||"Diagnostics"}</p>{me&&<nav aria-label="Workspace"><a href="#registry">Patients</a><a href="#clinical">Clinical workspace</a></nav>}{me&&<button onClick={()=>run(async()=>{await api("/logout","POST");M(null);P([]);F(blank);I(null);Q("");A(false)})}>Sign out</button>}</aside><section><small>DEVELOPMENT • SYNTHETIC DATA ONLY</small><h1>{me?"Clinic dashboard":register?"Register clinic":"Sign in"}</h1>{error&&<p role="alert">{error}</p>}
 {!me?<div className="card"><form onSubmit={auth}>{register&&<label>Clinic name<input name="clinic" required maxLength={120}/></label>}<label>Email<input name="email" type="email" required/></label><label>Password<input name="password" type="password" required minLength={12} maxLength={128}/></label>{!register&&<label>Authenticator code (if enabled)<input name="otp" pattern="[0-9]{6}" inputMode="numeric"/></label>}{!register&&<label>Recovery code (alternative)<input name="recovery_code" autoComplete="off"/></label>}<button disabled={busy}>{register?"Create clinic":"Sign in"}</button></form><button onClick={()=>R(!register)}>{register?"Back to login":"Register a clinic"}</button></div>:<>
 <p>{me.email} · {me.role}</p><Cloud api={api} me={me}/><div className="card"><h2>{id?"Edit patient":"Add patient"}</h2><form onSubmit={save}>{Object.entries({display_name:"Patient name",dob:"Date of birth",email:"Email",phone:"Phone"}).map(([k,label])=><label key={k}>{label}<input type={k==="dob"?"date":k==="email"?"email":k==="phone"?"tel":"text"} required={k==="display_name"} value={form[k]||""} onChange={e=>F({...form,[k]:e.target.value})}/></label>)}<button disabled={busy}>Save patient</button>{id&&<button type="button" onClick={()=>{I(null);F(blank)}}>Cancel edit</button>}</form></div>
 <div className="card" id="registry"><h2>Patient registry</h2><form onSubmit={e=>{e.preventDefault();run(()=>load())}}><label>Search name<input value={q} onChange={e=>Q(e.target.value)}/></label><button disabled={busy}>Search</button></form><button onClick={()=>run(async()=>{await load(q,!arch);A(!arch)})}>{arch?"Show active":"Show archived"}</button><p>{rows.length} results (up to 200)</p>{rows.map(p=><article key={p.id}><strong>{p.display_name}</strong><p>{p.dob||"No birth date"} · {p.email||"No email"} · {p.phone||"No phone"}</p>{!p.archived&&<button onClick={()=>{I(p.id);F(Object.fromEntries(Object.keys(blank).map(k=>[k,p[k]||""])))}}>Edit</button>} {me.role==="owner"&&<button disabled={busy} onClick={()=>{if(confirm(p.archived?"Restore patient?":"Archive patient?"))run(async()=>{await api("/patients/"+p.id+(p.archived?"/restore":"/archive"),"POST");await load()})}}>{p.archived?"Restore":"Archive"}</button>}</article>)}</div>
 <MFA api={api}/><div id="clinical"/><Treatment api={api} me={me} rows={rows}/><Office api={api} me={me} rows={rows}/><Workspace api={api} me={me} rows={rows}/><Vision api={api} me={me} rows={rows}/><Mind api={api} me={me}/>{me.role==="owner"&&<div className="card"><h2>Add staff account</h2><form onSubmit={e=>{e.preventDefault();const f=e.currentTarget;const b=Object.fromEntries(new FormData(f));run(async()=>{await api("/staff","POST",b);f.reset()})}}><label>Email<input name="email" type="email" required/></label><label>Temporary password<input name="password" type="password" minLength={12} required/></label><label>Role<select name="role"><option>dentist</option><option>assistant</option><option>receptionist</option></select></label><button disabled={busy}>Create staff</button></form></div>}</>}
 </section></main>
}
