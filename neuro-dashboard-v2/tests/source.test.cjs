const { test } = require("node:test");
const assert = require("node:assert/strict");
const path = require("node:path");
const { JSDOM, ResourceLoader, VirtualConsole } = require("jsdom");

class LocalResources extends ResourceLoader {
  fetch(url, options) {
    if (new URL(url).protocol !== "file:") throw new Error("Unexpected external resource");
    return super.fetch(url, options);
  }
}

test("unbundled entry page resolves local dependencies and initializes the dashboard", async () => {
  const errors = [];
  const virtualConsole = new VirtualConsole();
  virtualConsole.on("jsdomError", error => errors.push(error.message));
  const dom = await JSDOM.fromFile(path.join(__dirname, "../index.html"), {
    resources: new LocalResources(), runScripts: "dangerously", virtualConsole
  });
  try {
    if (dom.window.document.readyState !== "complete") {
      await new Promise(resolve => dom.window.addEventListener("load", resolve, { once: true }));
    }
    assert.equal(dom.window.NP_DATA.length, 15000);
    assert.equal(dom.window.NP_VOICE.length, 195);
    assert.equal(dom.window.document.querySelectorAll(".metric").length, 4);
    assert.equal(dom.window.document.querySelectorAll("link[rel=stylesheet]").length, 1);
    assert.deepEqual(errors, []);
  } finally {
    dom.window.close();
  }
});
