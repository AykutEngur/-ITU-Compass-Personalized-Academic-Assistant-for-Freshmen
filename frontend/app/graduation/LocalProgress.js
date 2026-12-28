import { useState } from "react";
import { progress, scale, plan } from "../../lib/degree.mjs";

export default function LocalProgress(){
  const [record,setRecord]=useState(null);
  const [error,setError]=useState(false);
  async function load(event){
    const file=event.target.files[0];
    setRecord(null);
    setError(false);
    if(!file) return;
    try {
      if(file.size>50000) throw Error();
      const data=JSON.parse(await file.text());
      progress(data);
      setRecord({...data,accepted:data.accepted ?? []});
    } catch { setError(true); }
  }
  const r=record && progress(record);
  return <section className="box" style={{marginTop:18}}>
    <h2>Private credit scenario · SBL 2024–25</h2>
    <p>Open a Compass JSON record on this device. No upload or profile changes. Reload the file to reset trial grades.</p>
    <label>Local transcript (.json)<input style={{maxWidth:"100%"}} type="file" accept=".json" onChange={load}/></label>
    {error && <p role="alert">Check the course codes, grades and accepted transfer total.</p>}
    {r && <>
      <p><b>ITU · {r.earned}/62</b> · GPA {r.gpa ?? "—"} · {r.active} in progress · {r.remaining} remaining</p>
      <p><b>Degree Works baseline · {r.combined}/126</b> · {r.left} remaining, including any outstanding transfer decisions.</p>
      <p>Possible total if all pending courses pass and all additional ITU credits transfer one for one · {r.projection}/126. Credit totals alone cannot establish graduation.</p>
      <p>Senior transition · {r.missingDC.length ? "DC or higher still needed in "+r.missingDC.join(", ") : "Both DC thresholds met"}</p>
      {Object.keys(record.grades).filter(c=>plan[c] && !record.accepted.includes(c)).map(c=>
        <label key={c}>{c} · {plan[c]} cr
          <select value={record.grades[c]} onChange={e=>setRecord({...record,grades:{...record.grades,[c]:e.target.value}})}>
            {["IP",...Object.keys(scale)].map(g=><option key={g}>{g}</option>)}
          </select>
        </label>)}
    </>}
  </section>;
}
