import test from "node:test";
import assert from "node:assert/strict";
import {openLink,pageLink} from "../lib/links.mjs";

test("saved states retain their own IDs",()=>{
  for(const item_type of ["COURSE_PLAN","SCENARIO"])
    assert.equal(openLink({item_type,saved_item_id:42}),"/planner?saved=42");
  assert.equal(openLink({item_type:"ANSWER",data:{conversation_id:6}}),"/assistant?c=6");
});
test("PDF page fragment replaces only the previous fragment",()=>{
  assert.equal(pageLink("https://itu.edu.tr/a.pdf?v=2#old",3),"https://itu.edu.tr/a.pdf?v=2#page=3");
});
test("only official faculty destinations",()=>{
  for(const official_url of ["javascript:void(0)","https://itu.edu.tr.example.org/"])
    assert.equal(openLink({item_type:"FACULTY_MATCH",data:{official_url}}),null);
});
