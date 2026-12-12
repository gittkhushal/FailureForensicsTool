// Exercise the actual browser script with a small DOM/fetch harness.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

function app(proofreadingResponse = {}) {
  const html = fs.readFileSync("static/index.html", "utf8");
  const elements = new Map();
  function element(id) {
    if (!elements.has(id)) {
      const classes = new Set();
      const listeners = new Map();
      elements.set(id, { id, value: "", checked: false, files: [], disabled: false,
        textContent: "", innerHTML: "",
        classList: { add: x => classes.add(x), remove: x => classes.delete(x),
          contains: x => classes.has(x), toggle: (x, on) => on ? classes.add(x) : classes.delete(x) },
        addEventListener: (name, fn) => listeners.set(name, fn),
        fire(name) { return listeners.get(name)?.({ target: this }); },
        click() { this.clicked = true; return this.fire("click"); },
        insertAdjacentHTML() {}, querySelector() { return element(id + "-child"); },
      });
    }
    return elements.get(id);
  }
  const select = html.match(/<select id="analysis-mode"[\s\S]*?<\/select>/)[0];
  element("analysis-mode").value = select.match(/<option value="([^"]+)"/)[1];
  element("pdf-output-no").checked = true;
  element("normalize-formatting").checked = true;
  const calls = [];
  const context = {
    document: { getElementById: element, body: element("body"), querySelectorAll: () => [],
      createElement: () => ({ click() {} }) },
    localStorage: { getItem: () => null, setItem() {} },
    window: { scrollTo() {} }, console, Blob, Uint8Array,
    URL: { createObjectURL: () => "blob:test", revokeObjectURL() {} },
    setTimeout: () => {},
    fetch: async (url, options = {}) => {
      calls.push({ url, options });
      let data = {};
      if (url === "/api/presets") data = { presets: [] };
      else if (url.startsWith("/api/traces")) data = [];
      else if (url.startsWith("/api/documents/parse")) data = {
        filename: element("document-file").files[0].name,
        text: element("file-text").value, char_count: element("file-text").value.length, warnings: [],
      };
      else if (url.startsWith("/api/documents/proofread")) data = {
        status: "completed", edits: [], errors: [], corrected_text: "Corrected text.", notice: "Review edits.",
        ...proofreadingResponse,
        ...(url.includes("proofread-docx") ? { source_format: "docx", docx_base64: "UEs=", pdf_available: true, formatting_changes: [], protected_paragraphs: 0 } : {}),
      };
      return { ok: true, json: async () => data, blob: async () => new Blob(["%PDF-1.4"]) };
    },
  };
  vm.runInNewContext(fs.readFileSync("static/app.js", "utf8"), context);
  return { element, calls };
}

test("pasted paragraph defaults to writing improvements, with optional PDF after the run", async () => {
  const { element: e, calls } = app();
  await e("developer-toggle").fire("click");
  e("analysis-mode").value = "proofread";
  await e("analysis-mode").fire("change");
  e("input-text").value = "This are a short paragraph.";
  await e("run-button").fire("click");
  assert.ok(calls.some(call => call.url === "/api/documents/proofread"));
  assert.equal(JSON.parse(calls.find(call => call.url === "/api/documents/proofread").options.body).provider, "ollama");
  assert.ok(e("download-proofread").classList.contains("hidden"));
  assert.ok(e("client-answer").innerHTML.includes("Corrected text."));
  const count = calls.length;
  e("pdf-output-yes").checked = true;
  e("pdf-output-yes").fire("change");
  assert.equal(calls.length, count, "PDF choice must not re-run the model");
  assert.ok(!e("download-proofread").classList.contains("hidden"));
  await e("download-proofread").fire("click");
  assert.ok(calls.some(call => call.url === "/api/documents/proofread-pdf"));
});

test("25k PDF text uses the same proofreading endpoint without a mode switch or truncation", async () => {
  const { element: e, calls } = app();
  await e("developer-toggle").fire("click");
  e("analysis-mode").value = "proofread";
  await e("analysis-mode").fire("change");
  const text = "Paper content. ".repeat(1700) + "UNIQUE END";
  e("file-text").value = text;
  e("document-file").files = [{ name: "paper.pdf", size: 10000 }];
  await e("document-file").fire("change");
  assert.equal(e("analysis-mode").value, "proofread");
  await e("run-button").fire("click");
  const run = calls.find(call => call.url === "/api/documents/proofread");
  assert.equal(JSON.parse(run.options.body).text, text);
});

test("writing samples populate the editor and actual changes open with sentence context", async () => {
  const { element: e } = app({corrected_text: "We need feedback.", edits: [
    {original: "needs", replacement: "need", start: 3, end: 8}
  ]});
  await e("developer-toggle").fire("click");
  e("analysis-mode").value = "proofread";
  await e("analysis-mode").fire("change");
  assert.match(e("preset-select").innerHTML, /Student email/);
  e("preset-select").value = "0";
  await e("preset-select").fire("change");
  assert.match(e("input-text").value, /We needs your feedback/);
  await e("run-button").fire("click");
  assert.equal(e("correction-note").open, true);
  assert.match(e("correction-text").textContent, /Before: We needs feedback\.\n   After: We need feedback\./);
});

test("proofreading summary uses singular counts and preserves report line breaks", async () => {
  const text = "REPORT\nPatient denies chest pressure.";
  const { element: e } = app({ corrected_text: text,
    edits: [{ original: "report", replacement: "REPORT", reason: "Capitalization" }],
    quality: { parts_passed: 1, parts: 1, repair_attempts: 0 } });
  await e("developer-toggle").fire("click");
  e("analysis-mode").value = "proofread";
  await e("analysis-mode").fire("change");
  e("input-text").value = text;
  await e("run-button").fire("click");
  assert.match(e("client-answer").innerHTML, /1 language edit applied/);
  assert.match(e("client-answer").innerHTML, /1 of 1 part\./);
  assert.ok(e("client-answer").innerHTML.includes(text));
});

test("DOCX input retains its file and uses the original-layout PDF exporter when requested", async () => {
  const { element: e, calls } = app();
  await e("developer-toggle").fire("click");
  e("analysis-mode").value = "proofread";
  await e("analysis-mode").fire("change");
  const file = { name: "paper.docx", size: 10000 };
  e("file-text").value = "The document content.";
  e("document-file").files = [file];
  await e("document-file").fire("change");
  e("pdf-output-yes").checked = true;
  e("writing-provider").value = "gemini";
  e("writing-provider").fire("change");
  assert.match(e("writing-provider-note").textContent, /sent to Google/);
  await e("run-button").fire("click");
  const run = calls.find(call => call.url.startsWith("/api/documents/proofread-docx"));
  assert.equal(run.options.body, file);
  assert.equal(new URL(run.url, "http://localhost").searchParams.get("provider"), "gemini");
  assert.ok(!e("download-docx").classList.contains("hidden"));
  await e("download-proofread").fire("click");
  assert.ok(calls.some(call => call.url === "/api/documents/export-docx-pdf"));
});

test("returning to client view always uses pipeline forensics", async () => {
  const { element: e, calls } = app();
  await e("developer-toggle").fire("click");
  e("analysis-mode").value = "paper";
  e("analysis-mode").fire("change");
  await e("developer-toggle").fire("click");
  e("input-text").value = "A paragraph.";
  await e("run-button").fire("click");
  assert.ok(calls.some(call => call.url === "/api/pipeline/run"));
  assert.ok(!calls.some(call => call.url === "/api/documents/proofread"));
});

test("PDF and Word buttons open their file pickers in client view", async () => {
  const { element: e } = app();
  await e("upload-pdf").fire("click");
  assert.equal(e("document-file").accept, ".pdf");
  assert.ok(e("document-file").clicked);
  await e("upload-word").fire("click");
  assert.equal(e("document-file").accept, ".docx");
});
