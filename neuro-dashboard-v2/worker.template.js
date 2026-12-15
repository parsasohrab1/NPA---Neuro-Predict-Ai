const packed = "__PACKED_HTML__";
let page;
async function html() {
  if (!page) {
    const bytes = Uint8Array.from(atob(packed), c => c.charCodeAt(0));
    page = new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer()
      .catch(error => { page = undefined; throw error; });
  }
  return page;
}
const allowed = new Map([
  ["/api/v1/auth/login", "POST"],
  ["/api/v1/patients/", "GET"]
]);
function backendOrigin(env) {
  try {
    const url = new URL(env.BACKEND_ORIGIN);
    return url.protocol === "https:" && !url.username && !url.password &&
      url.pathname === "/" && !url.search && !url.hash ? url.origin : null;
  } catch { return null; }
}
const privateHeaders = {"Cache-Control":"no-store", "X-Content-Type-Options":"nosniff"};
async function readLimitedBody(request, maximum) {
  const reader = request.body?.getReader();
  if (!reader) return "";
  const chunks = [];
  let size = 0;
  while (true) {
    const {value, done} = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > maximum) { await reader.cancel(); throw new Error("Too large"); }
    chunks.push(value);
  }
  const bytes = new Uint8Array(size);
  let offset = 0;
  for (const chunk of chunks) { bytes.set(chunk, offset); offset += chunk.byteLength; }
  return new TextDecoder().decode(bytes);
}
export default { async fetch(request, env) {
  const url = new URL(request.url);
  const path = url.pathname;
  if (path === "/api/connection" && request.method === "GET") {
    return Response.json({configured:!!backendOrigin(env)}, {headers:privateHeaders});
  }
  if (path.startsWith("/api/")) {
    if (allowed.get(path) !== request.method) return new Response("Not found", {status:404, headers:privateHeaders});
    const origin = backendOrigin(env);
    if (!origin) return new Response("Backend not configured", {status:503, headers:privateHeaders});
    if (request.method === "POST" && request.headers.get("Origin") !== url.origin)
      return new Response("Forbidden", {status:403, headers:privateHeaders});
    const headers = new Headers();
    let body;
    if (request.method === "POST") {
      if (!request.headers.get("Content-Type")?.startsWith("application/x-www-form-urlencoded"))
        return new Response("Unsupported media type", {status:415, headers:privateHeaders});
      const length = Number(request.headers.get("Content-Length") || 0);
      if (length > 8192) return new Response("Too large", {status:413, headers:privateHeaders});
      try { body = await readLimitedBody(request, 8192); }
      catch { return new Response("Too large", {status:413, headers:privateHeaders}); }
      headers.set("Content-Type", "application/x-www-form-urlencoded");
    } else {
      const auth = request.headers.get("Authorization");
      if (!auth?.startsWith("Bearer ")) return new Response("Unauthorized", {status:401, headers:privateHeaders});
      headers.set("Authorization", auth);
    }
    const target = new URL(path, origin);
    if (path === "/api/v1/patients/") target.searchParams.set("limit", "100");
    try {
      const upstream = await fetch(target, {method:request.method, headers, redirect:"manual",
        body});
      if (upstream.status >= 300 && upstream.status < 400)
        return new Response("Unexpected redirect", {status:502, headers:privateHeaders});
      if (!upstream.ok) return new Response("Upstream request failed", {status:upstream.status, headers:privateHeaders});
      const data = await upstream.json();
      if (path === "/api/v1/auth/login") {
        if (typeof data.access_token !== "string") throw new Error("Invalid login response");
        return Response.json({access_token:data.access_token}, {headers:privateHeaders});
      }
      if (!Array.isArray(data)) throw new Error("Invalid patient response");
      return Response.json(data.map(row => ({id:row.id})), {headers:privateHeaders});
    } catch { return new Response("Backend unavailable", {status:502, headers:privateHeaders}); }
  }
  if (path !== "/" && path !== "/index.html") return new Response("Not found", {status:404});
  if (request.method !== "GET" && request.method !== "HEAD") return new Response("Method not allowed", {status:405, headers:{Allow:"GET, HEAD"}});
  return new Response(request.method === "HEAD" ? null : await html(), {headers:{
    "Content-Type":"text/html; charset=utf-8", "X-Content-Type-Options":"nosniff", "Cache-Control":"public, max-age=300"
  }});
} };
