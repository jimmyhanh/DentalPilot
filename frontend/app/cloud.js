"use client";
import {useState} from "react";
export default function Cloud({api,me}){
 const [data,D]=useState(null),[error,E]=useState(""),[codes,C]=useState([]);
 async function run(fn){E("");try{await fn()}catch(e){E(e.message)}}
 async function load(){D({clinics:await api("/cloud/clinics"),subscription:await api("/cloud/subscription")})}
 return <div className="card"><h2>DentalPilot Cloud</h2>{error&&<p role="alert">{error}</p>}
 {me.role==="owner"&&<><button onClick={()=>run(load)}>Load clinic portfolio</button>{data&&<><p>Tier: {data.subscription.tier} (sandbox)</p><ul>{data.clinics.map(c=><li key={c.id}>{c.name}</li>)}</ul><form onSubmit={e=>{e.preventDefault();const f=e.currentTarget;const b=Object.fromEntries(new FormData(f));run(async()=>{await api("/cloud/clinics","POST",b);f.reset();await load()})}}><label>New clinic<input name="name" required/></label><label>Separate owner email<input name="email" type="email" required/></label><label>Owner password<input name="password" type="password" minLength={12} required/></label><button>Create clinic</button></form>{["professional","enterprise"].map(t=><button key={t} onClick={()=>run(async()=>{const x=await api("/cloud/checkout","POST",{tier:t});window.location.assign(x.url)})}>Sandbox {t}</button>)}</>}</>}
 <form onSubmit={e=>{e.preventDefault();const f=e.currentTarget;const b=Object.fromEntries(new FormData(f));run(async()=>{C((await api("/mfa/recovery","POST",b)).codes);f.reset()})}}><h3>Generate replacement recovery codes</h3><label>Password<input name="password" type="password" required/></label><label>Current authenticator code<input name="otp" pattern="[0-9]{6}" required/></label><button>Generate</button></form>{codes.length>0&&<><p>Save securely now. Each code works once.</p><ul>{codes.map(c=><li key={c}>{c}</li>)}</ul><button onClick={()=>C([])}>Hide codes</button></>}</div>
}
