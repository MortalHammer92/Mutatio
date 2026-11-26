/* Mutatio online: the same interface as the desktop app, converting inside the browser.

   app.js talks to an "api" object. In the desktop app it is Python (pywebview);
   here it is this file. Files never leave the browser: every engine runs locally,
   loaded on demand from a CDN the first time it is needed:
     - Python (Pyodide) runs Mutatio's real engine: images, data, archives, fonts,
       and computes the FFmpeg and Pandoc settings exactly like the app (mutatio/web_bridge.py);
     - FFmpeg (WebAssembly) for audio, video and subtitles;
     - Pandoc (WebAssembly) for documents;
     - Typst (WebAssembly) to turn documents into PDF;
     - PDF.js and MuPDF (WebAssembly) for PDF files;
     - 7-Zip (WebAssembly) for 7z archives.
   Only camera RAW photos need the desktop app.
   window.MUTATIO_CATALOGUE is written by scripts/build_website.py from mutatio/formats.py. */
(function () {
  "use strict";

  const CATALOGUE = window.MUTATIO_CATALOGUE;
  const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
  const PDFJS = "https://cdn.jsdelivr.net/npm/pdfjs-dist@4.10.38/build/";
  const MUPDF = "https://cdn.jsdelivr.net/npm/mupdf@1.28.1/dist/mupdf.js";
  const TYPST = "https://cdn.jsdelivr.net/npm/@myriaddreamin/typst-all-in-one.ts@0.7.0/dist/esm/index.js";
  const SEVENZIP = "https://cdn.jsdelivr.net/npm/7z-wasm@1.2.0/";
  const SETTINGS_KEY = "mutatio-online-settings";
  const DEFAULT_SETTINGS = { theme: "dark", language: null, text_size: 1, quality: 82, max_width: 0,
    strip_metadata: true, auto_open: false, targets: {} };
  // Python modules needed by each family (micropip takes Pyodide's builds first, then PyPI wheels)
  const PYTHON_NEEDS = {
    image: ["Pillow", "pillow-heif"],
    data: ["pyyaml", "et_xmlfile", "openpyxl", "defusedxml", "odfpy"],
    archive: [],
    font: ["fonttools", "brotli"],
    pdf: ["Pillow"],
  };

  const tr = (text, vars) => (typeof t === "function" ? t(text, vars) : text);

  /* ---------------------------------------------------------------- settings */

  function readSettings() {
    try { return { ...DEFAULT_SETTINGS, ...JSON.parse(localStorage.getItem(SETTINGS_KEY) || "{}") }; }
    catch (e) { return { ...DEFAULT_SETTINGS }; }
  }
  const settings = readSettings();
  function saveSettings(values) {
    Object.assign(settings, values || {});
    try { localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings)); } catch (e) { /* private mode */ }
    return settings;
  }
  function browserLanguage() {
    const code = (navigator.language || "en").slice(0, 2).toLowerCase();
    return CATALOGUE.languages[code] ? code : "en";
  }
  let language = settings.language || browserLanguage();

  /* ---------------------------------------------------------------- formats (mirror of formats.py) */

  function extension(name) {
    const lower = name.toLowerCase();
    for (const double of CATALOGUE.double_extensions) if (lower.endsWith("." + double)) return double;
    const dot = lower.lastIndexOf(".");
    return dot > 0 ? lower.slice(dot + 1) : "";
  }
  function stem(name) {
    const ext = extension(name);
    return ext ? name.slice(0, -(ext.length + 1)) : name;
  }
  function inputFamily(name) {
    const ext = extension(name);
    for (const [family, exts] of Object.entries(CATALOGUE.inputs)) if (exts.includes(ext)) return family;
    return null;
  }
  function possibleOutputs(name) {
    const family = inputFamily(name);
    if (!family) return [];
    const ext = CATALOGUE.aliases[extension(name)] || extension(name);
    return CATALOGUE.outputs[family].filter((o) => o !== ext);
  }
  // Same rules as route() in mutatio/web_bridge.py
  function route(f) {
    const ext = extension(f.name);
    if (CATALOGUE.app_only_inputs.includes(ext)) return "app";
    if (f.family === "image" && ext === "svg") return "svg";
    if (f.family === "archive" && (ext === "7z" || f.target === "7z")) return "sevenzip";
    if (["audio", "video", "subtitle"].includes(f.family)) return "ffmpeg";
    if (f.family === "document") return f.target === "pdf" ? "typst" : "pandoc";
    if (f.family === "pdf") return "pdf";
    return "python";
  }
  function readableSize(size) {
    const units = ["B", "KB", "MB", "GB"];
    let i = 0;
    while (size >= 1024 && i < units.length - 1) { size /= 1024; i++; }
    const text = i === 0 ? `${size} ${tr(units[i])}` : `${size.toFixed(1)} ${tr(units[i])}`;
    return language === "en" ? text : text.replace(".", ",");
  }

  /* ---------------------------------------------------------------- the queue */

  let files = [];
  let counter = 0;
  let running = false;

  function publicFile(f) {
    const { file, results, ...visible } = f;
    return { ...visible, folder: f.target ? tr(CATALOGUE.folders[f.target]) : null };
  }
  function add(list) {
    const added = [];
    for (const file of list) {
      if (files.some((f) => f.file.name === file.name && f.file.size === file.size && f.status !== "done")) continue;
      const family = inputFamily(file.name);
      const targets = possibleOutputs(file.name);
      const preferred = settings.targets[family];
      const target = preferred && targets.includes(preferred) ? preferred : targets[0] || null;
      const f = { id: "w" + counter++, name: file.name, ext: (extension(file.name) || "?").toUpperCase(), family,
        size: readableSize(file.size), target, targets, status: family ? "waiting" : "unsupported", pct: 0,
        output: null, error: family ? null : tr("Unsupported format"), file, results: [] };
      files.push(f);
      added.push(publicFile(f));
    }
    return added;
  }

  function download(name, blob) {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = name;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  }

  /* ---------------------------------------------------------------- banner (engine loading) */

  function status(text) {
    const el = document.getElementById("online-status");
    if (el) { el.textContent = text || ""; el.hidden = !text; }
  }
  async function loading(label, size, promise) {
    status(tr("Loading {engine} ({size}, only the first time)…", { engine: label, size }));
    try { return await promise; }
    catch (error) {
      if (/could not be loaded|Failed to fetch|NetworkError|importScripts|dynamically imported/i.test(String(error))) {
        throw new Error(tr("Couldn't load {engine}: check your internet connection, then convert again.", { engine: label }));
      }
      throw error;
    } finally { status(""); }
  }
  function loadScript(src) {
    return new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src; s.onload = resolve; s.onerror = () => reject(new Error(`${src} could not be loaded`));
      document.head.appendChild(s);
    });
  }

  /* ---------------------------------------------------------------- Python (the real engine) */

  let python = null;
  const loadedNeeds = new Set();
  async function getPython() {
    if (!python) {
      python = loading("Python", "~10 MB", (async () => {
        await loadScript(PYODIDE + "pyodide.js");
        const py = await window.loadPyodide({ indexURL: PYODIDE });
        // Mutatio's own engine, copied next to this page by scripts/build_website.py
        py.FS.mkdirTree("/mutatio_app/mutatio");
        for (const name of CATALOGUE.python_files) {
          const code = await (await fetch(`py/mutatio/${name}`)).text();
          py.FS.writeFile(`/mutatio_app/mutatio/${name}`, code);
        }
        py.runPython("import sys; sys.path.insert(0, '/mutatio_app'); from mutatio import web_bridge");
        return py;
      })());
      python.catch(() => { python = null; });  // try again at the next conversion
    }
    const py = await python;
    py.globals.get("web_bridge").set_language(language);
    return py;
  }
  async function needs(family) {
    const py = await getPython();
    const need = PYTHON_NEEDS[family];
    if (!need || !need.length || loadedNeeds.has(family)) return py;
    await loading(tr("the conversion modules"), "~5 MB", (async () => {
      await py.loadPackage("micropip");
      await py.pyimport("micropip").install(need);
    })());
    loadedNeeds.add(family);
    return py;
  }
  function bridge(py) { return py.globals.get("web_bridge"); }
  function plain(proxy) {
    const value = proxy && proxy.toJs ? proxy.toJs({ dict_converter: Object.fromEntries }) : proxy;
    if (proxy && proxy.destroy) proxy.destroy();
    return value;
  }
  function pythonError(error) {
    // "ConversionError: message" is the last line of a Python traceback
    const text = String(error && error.message || error).trim().split("\n").pop();
    return text.replace(/^[\w.]*(Error|Exception): /, "");
  }
  async function withPython(family, action) {
    const py = await needs(family);
    try { return await action(py, bridge(py)); }
    catch (error) { throw new Error(pythonError(error)); }
  }

  /* ---------------------------------------------------------------- engines */

  let ffmpegWorker = null;
  let pandocWorker = null;
  let jobs = 0;
  function runWorker(worker, message, transfer, onProgress) {
    return new Promise((resolve) => {
      const id = ++jobs;
      const listener = ({ data }) => {
        if (data.type === "progress") { if (onProgress) onProgress(data.progress); return; }
        if (data.id !== id) return;
        worker.removeEventListener("message", listener);
        resolve(data);
      };
      worker.addEventListener("message", listener);
      worker.postMessage({ ...message, id }, transfer);
    });
  }

  async function mediaDuration(file) {
    // Only needed to take the still frame from the middle of a video
    return new Promise((resolve) => {
      const video = document.createElement("video");
      const url = URL.createObjectURL(file);
      const end = (value) => { URL.revokeObjectURL(url); resolve(value); };
      video.preload = "metadata";
      video.onloadedmetadata = () => end(Number.isFinite(video.duration) ? video.duration : null);
      video.onerror = () => end(null);
      setTimeout(() => end(null), 4000);
      video.src = url;
    });
  }

  async function withFfmpeg(f, options) {
    const duration = f.family === "video" && ["jpg", "png"].includes(f.target) ? await mediaDuration(f.file) : null;
    const plan = await withPython(null, (py, b) => plain(b.ffmpeg_plan(f.name, f.target, py.toPy(options), duration)));
    if (!ffmpegWorker) ffmpegWorker = new Worker("ffmpeg-worker.js");
    const inputName = "input." + (extension(f.name) || "bin");
    const outputName = "output." + plan.output.split(".").pop();
    const args = ["-hide_banner", "-y", ...plan.before, "-i", inputName, ...plan.args, "-f", plan.format, outputName];
    const first = !withFfmpeg.loaded;
    const job = runWorker(ffmpegWorker, { input: await f.file.arrayBuffer(), inputName, args, outputName }, [],
      (p) => { f.pct = Math.max(1, Math.min(99, Math.round(p * 100))); });
    const answer = first ? await loading("FFmpeg", "~31 MB", job) : await job;
    withFfmpeg.loaded = true;
    if (!answer.ok) {
      const text = answer.logs.join("\n");
      if (/matches no streams|Stream map .* matches/i.test(text)) throw new Error(await message("This video has no subtitles."));
      if (/bitmap to bitmap|text to text/.test(text)) throw new Error(await message("These subtitles are pictures: no text can be extracted."));
      const last = answer.logs.filter((l) => l.trim()).pop() || "";
      throw new Error(await message("FFmpeg couldn't convert this file ({detail}).", { detail: last.slice(0, 160) }));
    }
    let blob = new Blob([answer.output]);
    let name = plan.output;
    if (plan.then === "text") {  // subtitles -> plain text, with the engine's own cleaning
      const srt = await blob.text();
      const text = await withPython(null, (py, b) => b.srt_to_text(srt));
      blob = new Blob([text], { type: "text/plain" });
      name = stem(f.name) + ".txt";
    }
    return [{ name, blob }];
  }

  async function pandocConvert(inputName, input, options, extra) {
    if (!pandocWorker) pandocWorker = new Worker("pandoc-worker.js", { type: "module" });
    const job = runWorker(pandocWorker, { options, inputName, input, extra: extra || {} }, []);
    const answer = !pandocConvert.loaded ? await loading("Pandoc", "~56 MB", job) : await job;
    pandocConvert.loaded = true;
    if (!answer.ok) throw new Error(await message("Pandoc couldn't convert this document ({detail}).", { detail: answer.error || "?" }));
    const blob = new Blob([answer.output]);
    if (extra) return { blob, media: answer.media || {} };  // callers that pass extra files also get the pictures
    return blob;
  }

  async function withPandoc(f) {
    const options = await withPython(null, (py, b) => plain(b.pandoc_plan(f.name, f.target)));
    const blob = await pandocConvert(f.name, await f.file.arrayBuffer(), options);
    f.pct = 90;
    return [{ name: options["output-file"], blob }];
  }

  let pdfjs = null;
  async function getPdfjs() {
    if (!pdfjs) {
      pdfjs = loading("PDF.js", "~3 MB", (async () => {
        const lib = await import(PDFJS + "pdf.min.mjs");
        // A module worker must come from this site: a tiny same-origin blob imports the real one
        const source = `import "${PDFJS}pdf.worker.min.mjs";`;
        const url = URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
        lib.GlobalWorkerOptions.workerPort = new Worker(url, { type: "module" });
        return lib;
      })());
      pdfjs.catch(() => { pdfjs = null; });
    }
    return pdfjs;
  }

  async function withPdfjs(f, options) {
    const lib = await getPdfjs();
    let pdf;
    try { pdf = await lib.getDocument({ data: new Uint8Array(await f.file.arrayBuffer()) }).promise; }
    catch (e) { throw new Error(await message("This PDF is damaged or password-protected.")); }
    const name = stem(f.name);
    if (f.target === "svg") {
      const pages = await mupdfWrite(f, "svg");
      const digits = String(pages.length).length;
      const files = pages.map((data, i) => ({ name: `${name} - ${String(i + 1).padStart(digits, "0")}.svg`, blob: new Blob([data], { type: "image/svg+xml" }) }));
      return files.length === 1 ? [{ name: `${name}.svg`, blob: files[0].blob }] : [await zipFiles(`${name} (PDF).zip`, files)];
    }
    if (["docx", "odt", "rtf", "html", "md", "epub"].includes(f.target)) {
      // Like the app: rebuild an editable Word document first (MuPDF), then Pandoc for the other formats
      try {
        const [docx] = await mupdfWrite(f, f.target === "odt" ? "odt" : "docx");
        if (!docx || !docx.length) throw new Error("empty");
        if (["docx", "odt"].includes(f.target)) return [{ name: `${name}.${f.target}`, blob: new Blob([docx]) }];
        f.pct = 70;
        const options = await withPython(null, (py, b) => plain(b.pandoc_plan(`${name}.docx`, f.target)));
        return [{ name: options["output-file"], blob: await pandocConvert(`${name}.docx`, docx, options) }];
      } catch (error) {
        // Below: text only (layout not rebuilt), if MuPDF could not do it
      }
    }
    const textTargets = ["txt", "docx", "odt", "rtf", "html", "md", "epub"];
    if (textTargets.includes(f.target)) {
      const pages = [];
      for (let i = 1; i <= pdf.numPages; i++) {
        const content = await (await pdf.getPage(i)).getTextContent();
        let text = "";
        for (const item of content.items) text += item.str + (item.hasEOL ? "\n" : "");
        pages.push(text.trim());
        f.pct = Math.round((i / pdf.numPages) * 60);
      }
      if (f.target === "txt") return [{ name: `${name}.txt`, blob: new Blob([pages.join("\n\n\f") + "\n"], { type: "text/plain" })}];
      // Online, the layout is not rebuilt: the text goes through Pandoc, one paragraph per block
      const markdown = pages.map((p) => p.split(/\n{2,}/).map((b) => b.replace(/\n/g, " ")).join("\n\n")).join("\n\n");
      const options = await withPython(null, (py, b) => plain(b.pandoc_plan(`${name}.md`, f.target)));
      return [{ name: options["output-file"], blob: await pandocConvert(`${name}.md`, new TextEncoder().encode(markdown), options) }];
    }
    // One image per page, at 150 dots per inch like the app
    const pictures = [];
    for (let i = 1; i <= pdf.numPages; i++) {
      const page = await pdf.getPage(i);
      let scale = 150 / 72;
      const width = page.getViewport({ scale: 1 }).width;
      if (options.max_width && width * scale > options.max_width) scale = options.max_width / width;
      const viewport = page.getViewport({ scale });
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(viewport.width);
      canvas.height = Math.round(viewport.height);
      const context = canvas.getContext("2d");
      context.fillStyle = "#fff";
      context.fillRect(0, 0, canvas.width, canvas.height);
      await page.render({ canvasContext: context, viewport }).promise;
      const type = { jpg: "image/jpeg", webp: "image/webp" }[f.target] || "image/png";
      const blob = await new Promise((r) => canvas.toBlob(r, type, options.quality / 100));
      const digits = String(pdf.numPages).length;
      pictures.push({ name: `${name} - ${String(i).padStart(digits, "0")}.${f.target === "tiff" ? "png" : f.target}`, blob });
      f.pct = Math.round((i / pdf.numPages) * 80);
    }
    if (f.target === "tiff") {  // TIFF is written by the engine (Pillow)
      for (const p of pictures) {
        const [converted] = await runPython("pdf", p.name, p.blob, "tiff", options);
        p.name = converted.name; p.blob = converted.blob;
      }
    }
    if (pictures.length === 1) return [{ name: `${name}.${f.target}`, blob: pictures[0].blob }];
    return [await zipFiles(`${name} (PDF).zip`, pictures)];
  }

  /* Documents -> PDF: Pandoc writes Typst, Typst (browser build) makes the PDF, with the app's layout settings */
  let typst = null;
  async function getTypst() {
    if (!typst) {
      typst = loading("Typst", "~25 MB", (async () => {
        const module = await import(TYPST);
        return window.$typst || module.$typst;
      })());
      typst.catch(() => { typst = null; });
    }
    return typst;
  }
  async function withTypst(f) {
    const header = await withPython(null, (py, b) => b.typst_header());
    const options = await withPython(null, (py, b) => plain(b.pandoc_plan(f.name, "typ")));
    const source = await pandocConvert(f.name, await f.file.arrayBuffer(), {
      ...options, standalone: true, "output-file": "document.typ", "extract-media": "media",
    }, {});
    f.pct = 60;
    const $typst = await getTypst();
    if ($typst.resetShadow) $typst.resetShadow();
    for (const [path, blob] of Object.entries(source.media || {})) {
      $typst.mapShadow("/" + path.replace(/^\/+/, ""), new Uint8Array(await blob.arrayBuffer()));
    }
    let pdf;
    // Same place as the app's header: before the document, so the layout settings apply to all of it
    try { pdf = await $typst.pdf({ mainContent: header + "\n" + await source.blob.text() }); }
    catch (error) { throw new Error(tr("Typst couldn't make the PDF ({detail}).", { detail: String(error.message || error).slice(0, 160) })); }
    return [{ name: `${stem(f.name)}.pdf`, blob: new Blob([pdf], { type: "application/pdf" }) }];
  }

  /* SVG drawings: the browser draws them (sharp, about 2000 px wide), then the engine converts the picture */
  async function withSvg(f, options) {
    const url = URL.createObjectURL(f.file);
    try {
      const img = await new Promise((resolve, reject) => {
        const picture = new Image();
        picture.onload = () => resolve(picture);
        picture.onerror = () => reject(new Error(tr("This SVG drawing couldn't be read.")));
        picture.src = url;
      });
      const ratio = (img.naturalHeight || 1) / (img.naturalWidth || 1);
      const width = options.max_width || Math.max(2000, img.naturalWidth || 0);
      const canvas = document.createElement("canvas");
      canvas.width = width;
      canvas.height = Math.max(1, Math.round(width * ratio));
      canvas.getContext("2d").drawImage(img, 0, 0, canvas.width, canvas.height);
      const png = await new Promise((r) => canvas.toBlob(r, "image/png"));
      const name = `${stem(f.name)}.png`;
      if (f.target === "png") return [{ name, blob: png }];
      return runPython("image", name, png, f.target, { ...options, max_width: 0 });
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  /* 7z archives: 7-Zip (browser build) unpacks the input and packs the output */
  let sevenZip = null;
  async function getSevenZip() {
    if (!sevenZip) {
      sevenZip = loading("7-Zip", "~2 MB", (async () => {
        const module = await import(SEVENZIP + "7zz.es6.js");
        return module.default({ locateFile: (file) => SEVENZIP + file });
      })());
      sevenZip.catch(() => { sevenZip = null; });
    }
    return sevenZip;
  }
  async function withSevenZip(f) {
    const z = await getSevenZip();
    const work = `/job${++jobs}`;
    const run = (args) => { try { z.callMain(args); } catch (e) { /* 7-Zip reports through the files it writes */ } };
    z.FS.mkdir(work);
    z.FS.mkdir(`${work}/content`);
    const input = `${work}/${f.name}`;
    z.FS.writeFile(input, new Uint8Array(await f.file.arrayBuffer()));
    run(["x", input, `-o${work}/content`, "-y"]);
    let inner = z.FS.readdir(`${work}/content`).filter((n) => n !== "." && n !== "..");
    // A .tar.gz unpacks to a .tar first: unpack that one too
    if (inner.length === 1 && inner[0].toLowerCase().endsWith(".tar")) {
      const tar = `${work}/content/${inner[0]}`;
      z.FS.mkdir(`${work}/content2`);
      run(["x", tar, `-o${work}/content2`, "-y"]);
      z.FS.unlink(tar);
      for (const n of z.FS.readdir(`${work}/content2`)) if (n !== "." && n !== "..") z.FS.rename(`${work}/content2/${n}`, `${work}/content/${n}`);
      inner = z.FS.readdir(`${work}/content`).filter((n) => n !== "." && n !== "..");
    }
    if (!inner.length) throw new Error(await message("This file can't be converted to {format}.", { format: f.target.toUpperCase() }));
    const name = `${stem(f.name)}.${f.target}`;
    const out = `${work}/${name}`;
    const type = { zip: "zip", "7z": "7z", tar: "tar" }[f.target];
    if (type) {
      run(["a", `-t${type}`, out, `${work}/content/*`]);
    } else {  // tar.gz, tar.xz, tar.bz2: a tar, then compressed
      run(["a", "-ttar", `${work}/all.tar`, `${work}/content/*`]);
      run(["a", `-t${{ "tar.gz": "gzip", "tar.xz": "xz", "tar.bz2": "bzip2" }[f.target]}`, out, `${work}/all.tar`]);
    }
    let data;
    try { data = z.FS.readFile(out); } catch (e) { data = null; }
    if (!data || !data.length) throw new Error(tr("7-Zip couldn't convert this archive."));
    return [{ name, blob: new Blob([data]) }];
  }

  /* MuPDF (browser build): PDF -> SVG, and PDF -> Word/ODT with the layout rebuilt */
  let mupdf = null;
  async function getMupdf() {
    if (!mupdf) {
      mupdf = loading("MuPDF", "~10 MB", import(MUPDF));
      mupdf.catch(() => { mupdf = null; });
    }
    return mupdf;
  }
  async function mupdfWrite(f, format) {
    const lib = await getMupdf();
    const doc = lib.Document.openDocument(new Uint8Array(await f.file.arrayBuffer()), "application/pdf");
    const count = doc.countPages();
    const outputs = [];
    const write = (pages) => {
      const buffer = new lib.Buffer();
      const writer = new lib.DocumentWriter(buffer, format, "");
      for (const i of pages) {
        const page = doc.loadPage(i);
        const device = writer.beginPage(page.getBounds());
        page.run(device, lib.Matrix.identity);
        writer.endPage();
      }
      writer.close();
      return buffer.asUint8Array();
    };
    if (format === "svg") {  // one drawing per page
      for (let i = 0; i < count; i++) { outputs.push(write([i])); f.pct = Math.round(((i + 1) / count) * 80); }
    } else {
      outputs.push(write([...Array(count).keys()]));
    }
    return outputs;
  }

  async function runPython(family, name, blob, target, options) {
    return withPython(family, async (py, b) => {
      const folder = `/mutatio_input/${++jobs}`;
      py.FS.mkdirTree(folder);
      py.FS.writeFile(`${folder}/${name}`, new Uint8Array(await blob.arrayBuffer()));
      const paths = plain(b.convert(`${folder}/${name}`, target, py.toPy(options)));
      return paths.map((path) => {
        const data = py.FS.readFile(path);
        py.FS.unlink(path);
        return { name: path.split("/").pop(), blob: new Blob([data]) };
      });
    });
  }

  async function zipFiles(name, list) {
    return withPython(null, async (py) => {
      const folder = `/mutatio_zip/${++jobs}`;
      py.FS.mkdirTree(folder);
      for (const item of list) py.FS.writeFile(`${folder}/${item.name}`, new Uint8Array(await item.blob.arrayBuffer()));
      py.runPython(`
import zipfile, pathlib
folder = pathlib.Path(${JSON.stringify(folder)})
with zipfile.ZipFile(folder / "result.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for p in sorted(folder.iterdir()):
        if p.name != "result.zip":
            z.write(p, p.name)
`);
      return { name, blob: new Blob([py.FS.readFile(`${folder}/result.zip`)], { type: "application/zip" }) };
    });
  }

  async function message(text, vars) {
    // Error messages are translated by the engine's own dictionary (mutatio/i18n.py)
    try {
      const py = await getPython();
      const i18n = py.pyimport("mutatio.i18n");
      const translated = i18n._(text);
      return Object.entries(vars || {}).reduce((s, [k, v]) => s.replace(`{${k}}`, v), translated);
    } catch (e) {
      return Object.entries(vars || {}).reduce((s, [k, v]) => s.replace(`{${k}}`, v), text);
    }
  }

  async function convertOne(f, options) {
    const engine = route(f);
    if (engine === "app") throw new Error(tr("Only in the desktop app: download it from the banner above."));
    if (engine === "ffmpeg") return withFfmpeg(f, options);
    if (engine === "pandoc") return withPandoc(f);
    if (engine === "typst") return withTypst(f);
    if (engine === "pdf") return withPdfjs(f, options);
    if (engine === "svg") return withSvg(f, options);
    if (engine === "sevenzip") return withSevenZip(f);
    return runPython(f.family, f.name, f.file, f.target, options);
  }

  async function work(options) {
    if (running) return;
    running = true;
    try {
      for (;;) {
        const f = files.find((x) => x.status === "waiting");
        if (!f) break;
        f.status = "in_progress";
        f.pct = 1;
        f.error = null;
        try {
          f.results = await convertOne(f, options);
          f.status = "done";
          f.pct = 100;
          f.output = f.results.map((r) => r.name).join(", ");
          f.results.forEach((r) => download(r.name, r.blob));
        } catch (error) {
          f.status = "error";
          f.pct = 0;
          f.error = String(error && error.message || error);
        }
      }
    } finally {
      running = false;
      status("");
    }
  }

  /* ---------------------------------------------------------------- the api used by app.js */

  function info() {
    return {
      name: "Mutatio", version: CATALOGUE.version, format_count: CATALOGUE.format_count, online: true,
      families: CATALOGUE.families, folder: "", language, languages: CATALOGUE.languages,
      subfolders: ["Images", "Documents", "Videos", "Audio", "Other"].map((d) => tr(d)), settings,
    };
  }

  function chooseFiles() {
    return new Promise((resolve) => {
      const input = document.createElement("input");
      input.type = "file";
      input.multiple = true;
      input.onchange = () => resolve(add([...input.files]));
      input.oncancel = () => resolve([]);
      input.click();
    });
  }

  const api = {
    online: true,
    info: async () => info(),
    choose_language: async (code) => { language = code; saveSettings({ language: code }); return info(); },
    state: async () => ({ files: files.map(publicFile), busy: running }),
    save_settings: async (values) => saveSettings(values),
    choose_files: chooseFiles,
    drop_files: async (list) => add(list),
    remove: async (id) => { files = files.filter((f) => f.id !== id || f.status === "in_progress"); },
    clear: async () => { files = files.filter((f) => f.status === "in_progress"); },
    set_target: async (family, target) => {
      saveSettings({ targets: { ...settings.targets, [family]: target } });
      files.forEach((f) => { if (f.family === family && ["waiting", "error"].includes(f.status) && f.targets.includes(target)) { f.target = target; f.status = "waiting"; f.error = null; } });
      return files.map(publicFile);
    },
    set_target_all: async (target) => {
      files.forEach((f) => { if (["waiting", "error"].includes(f.status) && f.targets.includes(target)) { f.target = target; f.status = "waiting"; f.error = null; } });
      return files.map(publicFile);
    },
    set_file_target: async (id, target) => {
      const f = files.find((x) => x.id === id);
      if (f && f.targets.includes(target) && f.status !== "in_progress") { f.target = target; f.status = "waiting"; f.error = null; }
      return f ? publicFile(f) : null;
    },
    convert: async (options) => {
      saveSettings({ quality: options.quality, max_width: options.max_width, strip_metadata: options.strip_metadata });
      files.forEach((f) => { if (f.status === "error") { f.status = "waiting"; f.error = null; } });
      const count = files.filter((f) => f.status === "waiting").length;
      work({ quality: options.quality, max_width: options.max_width, strip_metadata: options.strip_metadata });
      return count;
    },
    show_file: async (id) => {  // download the result again
      const f = files.find((x) => x.id === id);
      if (f) f.results.forEach((r) => download(r.name, r.blob));
    },
    open_results: async () => {},
    open_folder: async () => {},
    combine_pdf: async () => {
      const images = files.filter((f) => f.family === "image");
      if (images.length < 2) return { ok: false, error: tr("Add at least two images.") };
      try {
        const result = await withPython("image", async (py, b) => {
          const folder = `/mutatio_combine/${++jobs}`;
          py.FS.mkdirTree(folder);
          const paths = [];
          for (const f of images) {
            py.FS.writeFile(`${folder}/${f.name}`, new Uint8Array(await f.file.arrayBuffer()));
            paths.push(`${folder}/${f.name}`);
          }
          const path = b.combine_pdf(py.toPy(paths));
          return { name: path.split("/").pop(), blob: new Blob([py.FS.readFile(path)], { type: "application/pdf" }) };
        });
        download(result.name, result.blob);
        return { ok: true };
      } catch (error) {
        return { ok: false, error: String(error.message || error) };
      }
    },
  };

  window.mutatioOnline = () => api;
})();
