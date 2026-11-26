/* FFmpeg (WebAssembly build) in a background worker, so the page stays responsive.
   Hosted on the site itself: a worker must come from the same origin as the page,
   but it may load the FFmpeg core from the CDN with importScripts. */
"use strict";

const CORE = "https://cdn.jsdelivr.net/npm/@ffmpeg/core@0.12.10/dist/umd/ffmpeg-core.js";
let ffmpeg = null;
let logs = [];

async function load() {
  if (ffmpeg) return;
  importScripts(CORE);
  const wasmURL = CORE.replace(/\.js$/, ".wasm");
  // The core finds its .wasm file through this hash (same trick as the official loader)
  ffmpeg = await self.createFFmpegCore({
    mainScriptUrlOrBlob: `${CORE}#${btoa(JSON.stringify({ wasmURL, workerURL: "" }))}`,
  });
  ffmpeg.setLogger(({ message }) => { logs.push(message); if (logs.length > 200) logs.shift(); });
  ffmpeg.setProgress(({ progress }) => self.postMessage({ type: "progress", progress }));
}

self.onmessage = async ({ data }) => {
  const { id, input, inputName, args, outputName } = data;
  try {
    await load();
    logs = [];
    ffmpeg.FS.writeFile(inputName, new Uint8Array(input));
    ffmpeg.setTimeout(-1);
    ffmpeg.exec(...args);
    const code = ffmpeg.ret;
    ffmpeg.reset();
    let output = null;
    if (code === 0) output = ffmpeg.FS.readFile(outputName);
    try { ffmpeg.FS.unlink(inputName); } catch (e) { /* already gone */ }
    try { ffmpeg.FS.unlink(outputName); } catch (e) { /* not created */ }
    if (code !== 0 || !output || !output.length) {
      self.postMessage({ id, type: "done", ok: false, logs });
      return;
    }
    self.postMessage({ id, type: "done", ok: true, output: output.buffer }, [output.buffer]);
  } catch (error) {
    self.postMessage({ id, type: "done", ok: false, logs: [...logs, String(error && error.message || error)] });
  }
};
