import { test } from "node:test";
import assert from "node:assert/strict";
import { findDestination } from "./destinations.ts";

test("the latest mention wins, and aliases count", () => {
  assert.equal(findDestination(["Bali please", "What about Jogja?"])?.name, "Yogyakarta");
  assert.equal(findDestination(["Komodo trip", "sounds good"])?.name, "Labuan Bajo");
  assert.equal(findDestination(["hello"]), undefined);
});
