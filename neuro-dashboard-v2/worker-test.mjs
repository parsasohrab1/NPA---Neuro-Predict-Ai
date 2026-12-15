import assert from "node:assert/strict";
import worker from "./worker.js";
const env = {BACKEND_ORIGIN:"https://backend.example"};
const req = (path, options={}) => new Request("https://dashboard.example" + path, options);
assert.equal((await worker.fetch(req("/api/connection"), {})).status, 200);
assert.deepEqual(await (await worker.fetch(req("/api/connection"), {})).json(), {configured:false});
assert.equal((await worker.fetch(req("/api/v1/patients/"), env)).status, 401);
assert.equal((await worker.fetch(req("/api/v1/auth/login", {method:"POST"}), env)).status, 403);
assert.equal((await worker.fetch(req("/api/v1/other"), env)).status, 404);
let seen;
globalThis.fetch = async (url, options) => {
  seen = {url:String(url), options};
  return Response.json([{id:7, first_name:"Sensitive"}]);
};
const response = await worker.fetch(req("/api/v1/patients/?limit=999", {
  headers:{Authorization:"Bearer test"}
}), env);
assert.deepEqual(await response.json(), [{id:7}]);
assert.equal(response.headers.get("Cache-Control"), "no-store");
assert.equal(seen.url, "https://backend.example/api/v1/patients/?limit=100");
globalThis.fetch = async () => Response.json({access_token:"test", refresh_token:"secret"});
const login = await worker.fetch(req("/api/v1/auth/login", {method:"POST", headers:{
  Origin:"https://dashboard.example", "Content-Type":"application/x-www-form-urlencoded"
}, body:"username=test&password=test"}), env);
assert.deepEqual(await login.json(), {access_token:"test"});
console.log("Worker API proxy tests passed");
