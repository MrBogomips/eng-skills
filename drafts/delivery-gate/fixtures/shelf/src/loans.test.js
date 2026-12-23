import assert from "node:assert/strict";
import test from "node:test";
import { dueDate } from "./loans.js";

test("three weeks", () => assert.equal(dueDate("2026-01-01", 0), "2026-01-22"));
test("one week when others wait", () => assert.equal(dueDate("2026-01-01", 2), "2026-01-08"));
