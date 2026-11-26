/* Pandoc (official WebAssembly build) in a background worker: the conversion itself
   blocks the thread it runs on, so it must not run on the page. */

const PACKAGE = "https://cdn.jsdelivr.net/npm/pandoc-wasm@1.0.1/src";
let pandoc = null;

async function load() {
  if (pandoc) return pandoc;
  const { createPandocInstance } = await import(`${PACKAGE}/core.js/+esm`);
  const wasm = await (await fetch(`${PACKAGE}/pandoc.wasm`)).arrayBuffer();
  pandoc = await createPandocInstance(wasm);
  return pandoc;
}

self.onmessage = async ({ data }) => {
  const { id, options, inputName, input, extra } = data;
  try {
    const engine = await load();
    // Text files (e.g. the Typst header) can be passed as strings, the document itself as a Blob
    const files = { [inputName]: new Blob([input]) };
    for (const [path, text] of Object.entries(extra || {})) files[path] = new Blob([text]);
    const result = await engine.convert({ ...options, "input-files": [inputName] }, null, files);
    const output = result.files[options["output-file"]];
    if (!output) {
      self.postMessage({ id, ok: false, error: (result.stderr || "").trim().slice(0, 200) });
      return;
    }
    const text = typeof output === "string";
    self.postMessage({ id, ok: true, output: text ? new TextEncoder().encode(output).buffer : await output.arrayBuffer(),
      media: result.mediaFiles || {} });
  } catch (error) {
    self.postMessage({ id, ok: false, error: String(error && error.message || error).slice(0, 200) });
  }
};
