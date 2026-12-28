// One entry per course. Transfer credit is already included in the audit baseline.
export const scale = {AA:4,"BA+":3.75,BA:3.5,"BB+":3.25,BB:3,"CB+":2.75,CB:2.5,"CC+":2.25,CC:2,"DC+":1.75,DC:1.5,"DD+":1.25,DD:1,FF:0,VF:0};
export const plan = {
  "MTH 101":4,"PHY 127":3,"PHY 127L":1,"ISE 111":3,"ISE 101":4,"TUR 101":2,"ULP 101":0,
  "MTH 102":4,"ISE 112":3,"ISE 102":4,"TUR 102":2,"GED 103":3,"ULP 102":0,
  "ISE 302":3,"ISE 315":4,"ISE 304":3,"ATA 101":2,
  "ISE 305":3,"ISE 307":3,"ATA 102":2,"ISE 316":3,
  "ISE 306":3,"ISE 308":3,"ISE 309":3,"ISE 313":3,"ISE 333":3
};
const electives = new Set(["ISE 306","ISE 308","ISE 309","ISE 313","ISE 333"]);
export function progress({grades, applied, transfer, accepted = []}) {
  if (!Number.isInteger(applied) || !Number.isInteger(transfer) || transfer<0 || applied<transfer ||
      applied>126 || !Array.isArray(accepted) || !grades || typeof grades!=="object" || Array.isArray(grades)) throw Error("Invalid totals");
  let points=0, graded=0, earned=0, active=0, elective=0, ongoingElective=0;
  const passed=[];
  for (const [code,g] of Object.entries(grades)) {
    const cr=plan[code];
    if (!Number.isInteger(cr) || typeof g!=="string") throw Error("Invalid course");
    if (g==="IP") {
      if(electives.has(code)) ongoingElective+=cr;
      else active+=cr;
      continue;
    }
    if(cr===0 ? !["BL","BZ"].includes(g) : !Object.hasOwn(scale,g)) throw Error("Invalid grade");
    if(cr) {points+=cr*scale[g]; graded+=cr;}
    if(g==="BL" || scale[g]>0) {
      passed.push(code);
      if(electives.has(code)) elective+=cr;
      else earned+=cr;
    }
  }
  earned+=Math.min(6,elective);
  active+=Math.min(ongoingElective,Math.max(0,6-elective));
  if(new Set(accepted).size!==accepted.length || accepted.some(c=>!passed.includes(c)) ||
     accepted.reduce((sum,c)=>sum+plan[c],0)!==transfer) throw Error("Check transfer matches");
  const potential=Math.max(0,earned+active-transfer);
  return {points,graded,gpa:graded?(points/graded).toFixed(2):null,earned,active,
    remaining:62-earned,combined:applied,left:126-applied,projection:applied+potential,
    missingDC:["ISE 302","ISE 315"].filter(c=>!(scale[grades[c]]>=1.5))};
}
