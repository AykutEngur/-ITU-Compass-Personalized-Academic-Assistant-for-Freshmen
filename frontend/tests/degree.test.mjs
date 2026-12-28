import test from "node:test";
import assert from "node:assert/strict";
import {progress} from "../lib/degree.mjs";

const record = {applied:10,transfer:4,accepted:["MTH 101"],grades:{"MTH 101":"AA","ISE 302":"IP"}};
test("pending grades affect projections only",()=>{
  const r=progress(record);
  assert.deepEqual([r.earned,r.active,r.combined,r.projection],[4,3,10,13]);
  const failed=progress({...record,grades:{...record.grades,"ISE 302":"FF"}});
  assert.equal(failed.projection,10);
  assert.equal(failed.gpa,"2.29");
});
test("reject duplicate or inconsistent transfers",()=>{
  assert.throws(()=>progress({...record,accepted:["MTH 101","MTH 101"]}));
  assert.throws(()=>progress({...record,transfer:3}));
});
test("cap technical electives and distinguish DC from DD",()=>{
  const r=progress({...record,grades:{...record.grades,"ISE 302":"DC","ISE 315":"DD","ISE 306":"AA","ISE 308":"AA","ISE 309":"IP"}});
  assert.equal(r.earned,17);
  assert.equal(r.active,0);
  assert.deepEqual(r.missingDC,["ISE 315"]);
});
