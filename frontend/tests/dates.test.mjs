import test from "node:test";
import assert from "node:assert/strict";
import { formatDate, formatRange } from "../lib/dates.mjs";

test("dates are readable and single days are not repeated", () => {
  assert.equal(formatDate("2027-01-04"), "4 Jan 2027");
  assert.equal(formatRange("2027-01-04", "2027-01-04"), "4 Jan 2027");
  assert.equal(formatRange("2027-01-02", "2027-01-17"), "2 – 17 Jan 2027");
  assert.equal(formatRange("2027-01-28", "2027-02-01"), "28 Jan – 1 Feb 2027");
});
