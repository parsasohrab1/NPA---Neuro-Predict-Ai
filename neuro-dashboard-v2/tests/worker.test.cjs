const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");

const dist = path.join(__dirname, "../dist");
const source = fs.readFileSync(path.join(dist, "worker.js"));
const portable = fs.readFileSync(path.join(dist, "neuropredict-dashboard.html"));
// Import the actual Worker module without credentials or network calls.
const worker = import("data:text/javascript;base64," + source.toString("base64")).then(m => m.default);
const request = async (route, method = "GET") =>
  (await worker).fetch(new Request("https://example.test" + route, { method }));

test("GET / and /index.html return the exact portable build", async () => {
  for (const route of ["/", "/index.html"]) {
    const res = await request(route);
    assert.equal(res.status, 200);
    assert.equal(res.headers.get("content-type"), "text/html; charset=utf-8");
    assert.equal(res.headers.get("x-content-type-options"), "nosniff");
    assert.deepEqual(Buffer.from(await res.arrayBuffer()), portable);
  }
});
test("HEAD returns headers without a body", async () => {
  const res = await request("/", "HEAD");
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("content-type"), "text/html; charset=utf-8");
  assert.equal(await res.text(), "");
});
test("unknown route and unsupported methods are rejected", async () => {
  assert.equal((await request("/unknown")).status, 404);
  const res = await request("/", "POST");
  assert.equal(res.status, 405);
  assert.equal(res.headers.get("allow"), "GET, HEAD");
});
