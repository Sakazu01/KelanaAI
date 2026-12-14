import { test } from "node:test";
import assert from "node:assert/strict";
import { findDestination } from "./destinations.ts";

test("the latest mention wins, and Japan means Kyoto", () => {
  assert.equal(findDestination(["Bali please", "What about Japan?"])?.name, "Kyoto");
  assert.equal(findDestination(["Seoul trip", "sounds good"])?.name, "Seoul");
  assert.equal(findDestination(["hello"]), undefined);
});
