"use strict";

/* Mutatio's interface.
   In the app, `pywebview.api` links this page to the Python engine.
   Opened in a plain browser, the page uses a demo (fakeApi) so it can still be looked at. */

const $ = (id) => document.getElementById(id);
const state = { info: null, files: [], family: "image", search: "", busy: false, polling: null, settings: {}, language: "fr" };
let api = null;

/* ------------------------------------------------------------ translations */

// t("Convert {n} files", { n: 3 }): French source text, translated with translations.js
function t(text, variables) {
  // A key may carry a context after "#" (e.g. "{n} done#plural"): it is never shown
  const translated = (state.language === "en" ? null : (window.TRANSLATIONS[text] || {})[state.language]) || text.replace(/#\w+$/, "");
  return translated.replace(/\{(\w+)\}/g, (all, name) => (variables && name in variables ? variables[name] : all));
}
// tn(3, "{n} file", "{n} files"): singular or plural
function tn(n, singular, plural) { return t(n > 1 ? plural : singular, { n }); }

function translatePage() {
  document.documentElement.lang = state.language;
  document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = t(el.dataset.t); });
  document.querySelectorAll("[data-t-aria]").forEach((el) => el.setAttribute("aria-label", t(el.dataset.tAria)));
  document.querySelectorAll("[data-t-title]").forEach((el) => el.setAttribute("title", t(el.dataset.tTitle)));
}

const FAMILY_LABELS = { image: "Images", audio: "Audio", video: "Video", document: "Documents", pdf: "PDF", data: "Data", archive: "Archives", subtitle: "Subtitles", font: "Fonts" };
const STATUSES = { waiting: "Waiting", done: "Show", error: "Failed", unsupported: "Unsupported" };
const HELP_TEXTS = {
  webp: "The lightest image format, supported everywhere today.", png: "Lossless, keeps transparency.",
  jpg: "Works everywhere, perfect for photos.", avif: "Even smaller than WebP, slower to encode.",
  gif: "Silent looping animation.", bmp: "Simple uncompressed image.", tiff: "Pro format for printing and scans.",
  ico: "Icon (several sizes in one file).", pdf: "One page per image. To put everything together: “Combine images into one PDF”.",
  mp3: "The universal audio format.", m4a: "AAC audio, ideal for iPhone.", flac: "Audio with no quality loss at all.",
  wav: "Raw audio, plays everywhere, very large.", ogg: "Free and lightweight audio.", opus: "Great for voice and podcasts.",
  aiff: "Raw audio for Mac.", mp4: "The video that plays everywhere (H.264).", webm: "Very light video for the web (VP9).",
  mkv: "Flexible video, keeps several tracks.", mov: "Video for Apple (QuickTime).", avi: "Old video format, for older players.",
  docx: "Word document.", odt: "LibreOffice document.", html: "Standalone web page.", md: "Plain text with light formatting.",
  txt: "Plain text, no formatting.", epub: "E-book.", rtf: "Rich text, opens in any word processor.",
  tex: "LaTeX source, for scientific documents.", rst: "reStructuredText, for documentation.",
  json: "Structured data.", csv: "Table that opens in Excel.", tsv: "Tab-separated table.",
  zip: "Archive that works on every computer.", "tar.gz": "Compressed archive, common on Linux.",
  "tar.xz": "Highly compressed archive.", tar: "Uncompressed archive.",
  srt: "The most common subtitles.", vtt: "Subtitles for the web.", ass: "Subtitles with styles and colours.",
  heic: "The iPhone photo format, very light.",
  icns: "Icon for macOS.",
  jp2: "JPEG 2000, for archiving and medical imaging.",
  tga: "Image for video games and 3D.",
  qoi: "Lossless and very fast to open.",
  aac: "Raw AAC audio, for players and car radios.",
  wma: "Windows Media audio, for older players.",
  ac3: "Dolby Digital sound, for DVDs and home cinema.",
  wv: "WavPack: lossless and compressed.",
  caf: "Apple Lossless: lossless, for Mac and iPhone.",
  m4r: "iPhone ringtone (40 seconds max).",
  mp2: "MPEG Layer II audio, for radio and DVDs.",
  m4v: "Video for iTunes and Apple devices.",
  wmv: "Windows Media video, for older PCs.",
  flv: "Flash video, for older websites and players.",
  mpg: "MPEG-2 video, for DVD players.",
  ts: "Video stream used by TV boxes and camcorders.",
  "3gp": "Light video for older phones.",
  ogv: "Open video format (Theora).",
  pptx: "PowerPoint presentation: one slide per heading.",
  adoc: "AsciiDoc, for technical documentation.",
  org: "Org mode, for notes in Emacs.",
  typ: "Typst source, modern typesetting.",
  fb2: "FictionBook e-book, for e-readers.",
  ipynb: "Jupyter notebook.",
  wiki: "Wikipedia syntax (MediaWiki).",
  dbk: "DocBook, for manuals and technical books.",
  svg: "Vector drawing, sharp at any size.",
  xlsx: "Excel workbook.",
  ods: "LibreOffice Calc spreadsheet.",
  jsonl: "One JSON line per record.",
  xml: "Tagged data, read by many programs.",
  yaml: "Readable data, easy to edit by hand.",
  toml: "Readable settings file.",
  "7z": "Highly compressed archive (7-Zip).",
  "tar.bz2": "Archive compressed with bzip2.",
  ttml: "Subtitles for TV and streaming.",
  lrc: "Synced lyrics for music players.",
  woff2: "Web font, the lightest.",
  woff: "Web font.",
  ttf: "TrueType font, to install on your computer.",
  otf: "OpenType font, to install on your computer."
};
// Same format, different meaning depending on what is converted
const FAMILY_HELP_TEXTS = {
  document: { pdf: "A document to print or share, identical everywhere." },
  video: { webp: "Silent animation, lighter than a GIF.", jpg: "One frame taken from the middle of the video.", png: "One frame taken from the middle of the video.", srt: "Extracts the subtitles stored in the video.",
           mp3: "Keeps the sound only.", m4a: "Keeps the sound only.", aac: "Keeps the sound only.", ogg: "Keeps the sound only.", opus: "Keeps the sound only.", wav: "Keeps the sound only.", flac: "Keeps the sound only." },
  pdf: { docx: "Editable Word document: text, tables and pictures rebuilt.", odt: "Editable text, rebuilt from the PDF.", rtf: "Editable text, rebuilt from the PDF.", html: "Editable text, rebuilt from the PDF.", md: "Editable text, rebuilt from the PDF.", epub: "Editable text, rebuilt from the PDF.",
         png: "One image per page (a folder if the PDF has several pages).", jpg: "One image per page (a folder if the PDF has several pages).", webp: "One image per page (a folder if the PDF has several pages).", tiff: "One image per page (a folder if the PDF has several pages).", svg: "One page = one vector drawing, sharp at any size.",
         txt: "Extracts the PDF's text, without the layout." },
  data: { html: "Table to open in your browser.", md: "Markdown table (GitHub, notes)." },
  subtitle: { txt: "Just the dialogue text, without timings." }
};
const HELP_ALL = "Pick a format: every compatible file will be converted to it.";

/* ------------------------------------------------------------ helpers */

function escape(text) {
  return String(text ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function label(id) {
  for (const f of state.info.families) for (const s of f.outputs) if (s.id === id) return s.label;
  return id.toUpperCase();
}
function appPath(subfolder) {
  if (state.info.online) return t("Downloads");  // online, the browser saves into its own Downloads folder
  return [t("Downloads"), state.info.name, subfolder].filter(Boolean).join(" › ");
}
function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { el.hidden = true; }, 3500);
}

/* ------------------------------------------------------------ display */

function presentFamilies() {
  const counts = {};
  for (const f of state.files) if (f.family && f.status !== "done") counts[f.family] = (counts[f.family] || 0) + 1;
  return counts;
}

function waitingFiles() { return state.files.filter((f) => f.family && f.status !== "done" && f.status !== "in_progress"); }

function activeTarget(family) {
  if (family === "all") {
    const targets = new Set(waitingFiles().map((f) => f.target));
    return targets.size === 1 ? [...targets][0] : null;
  }
  const f = state.files.find((x) => x.family === family && x.status !== "done");
  if (f) return f.target;
  const fam = state.info.families.find((x) => x.id === family);
  return (state.settings.targets || {})[family] || fam.outputs[0].id;
}

function renderPanel() {
  // Every category is always there, in the same place: nothing jumps when switching between them.
  const counts = presentFamilies();
  $("families").innerHTML = `<button class="pill all${state.family === "all" ? " active" : ""}" data-family="all">${escape(t("All"))}</button><span class="separator" aria-hidden="true"></span>` +
    state.info.families.map((f) =>
    `<button class="pill${f.id === state.family ? " active" : ""}${counts[f.id] ? " has-files" : ""}" data-family="${f.id}"` +
    `${counts[f.id] ? ` title="${tn(counts[f.id], "{n} file", "{n} files")}"` : ""}>${escape(t(FAMILY_LABELS[f.id]))}</button>`).join("");

  let choices;
  const q = state.search.trim().toLowerCase();
  if (q) {
    choices = [];
    for (const f of state.info.families) for (const s of f.outputs)
      if ((s.id.includes(q) || s.label.toLowerCase().includes(q)) && !choices.some((c) => c.id === s.id)) choices.push({ ...s, family: f.id });
  } else if (state.family === "all") {
    // Every format possible for at least one queued file (or every format if the queue is empty)
    const possible = new Set(waitingFiles().flatMap((f) => f.targets));
    choices = [];
    for (const f of state.info.families) for (const s of f.outputs)
      if ((!possible.size || possible.has(s.id)) && !choices.some((c) => c.id === s.id)) choices.push({ ...s, family: "all" });
  } else {
    const fam = state.info.families.find((f) => f.id === state.family);
    choices = fam.outputs.map((s) => ({ ...s, family: fam.id }));
  }
  const active = activeTarget(state.family);
  $("formats").classList.toggle("scrolls", choices.length > 12);
  $("formats").innerHTML = choices.length ? choices.map((s) =>
    `<button class="format${s.label.length > 5 ? " long" : ""}${s.family === state.family && s.id === active ? " selected" : ""}" data-family="${s.family}" data-target="${s.id}" title="${escape(s.label)}">${escape(s.label)}</button>`).join("")
    : `<span class="muted small-text" style="grid-column: 1 / -1">${escape(t("No format found for “{q}”.", { q: state.search }))}</span>`;
  const help = state.family === "all" ? HELP_ALL : ((FAMILY_HELP_TEXTS[state.family] || {})[active] || HELP_TEXTS[active]);
  $("format-help").textContent = help ? t(help) : "";

  const doneCounts = {};
  for (const f of state.files) if (f.status === "done") doneCounts[f.folder] = (doneCounts[f.folder] || 0) + 1;
  $("subfolders").innerHTML = state.info.subfolders.map((d) =>
    `<span class="folder">${escape(d)} <span class="count">${doneCounts[d] || ""}</span></span>`).join("");
  $("output-path").textContent = appPath();

  const waitingCount = state.files.filter((f) => f.status === "waiting" || f.status === "error").length;  // failed files can be retried
  $("convert-button").disabled = state.busy || waitingCount === 0;
  $("convert-text").textContent = state.busy ? t("Converting…")
    : waitingCount ? tn(waitingCount, "Convert {n} file", "Convert {n} files") : t("Convert");
  $("pdf-button").hidden = state.files.filter((f) => f.family === "image").length < 2;
  $("open-results").hidden = state.info.online || state.busy || !state.files.some((f) => f.status === "done");
}

function renderQueue() {
  const list = $("queue");
  $("queue-empty").hidden = state.files.length > 0;
  list.hidden = state.files.length === 0;
  const finishedCount = state.files.filter((f) => f.status === "done").length;
  $("queue-summary").textContent = state.files.length
    ? `${tn(state.files.length, "{n} file", "{n} files")} · ${tn(finishedCount, "{n} done", "{n} done#plural")}` : t("empty");

  list.innerHTML = state.files.map((f) => {
    const options = f.targets.map((c) => `<option value="${c}"${c === f.target ? " selected" : ""}>${escape(label(c))}</option>`).join("");
    const locked = f.status === "in_progress" || f.status === "done" ? "disabled" : "";
    const route = f.family
      ? `${escape(f.ext)} → <select data-id="${f.id}" aria-label="${escape(t("Output format"))}" ${locked}>${options}</select> · ${escape(f.folder)}`
      : escape(f.size);
    const bottom = f.error
      ? `<div class="error-message" title="${escape(f.error)}">${escape(f.error)}</div>`
      : `<div class="progress-bar"><div style="width:${f.pct}%"></div></div>`;
    const text = f.status === "in_progress" ? `${f.pct} %` : t(STATUSES[f.status]);
    const badge = f.status === "done"
      ? `<button class="badge done" data-show="${f.id}" title="${escape(t("Show in folder"))}">${escape(text)}</button>`
      : `<span class="badge ${f.status}">${escape(text)}</span>`;
    const remove = f.status === "in_progress" ? `<span class="remove"></span>`
      : `<button class="remove" data-remove="${f.id}" aria-label="${escape(t("Remove {name}", { name: f.name }))}"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button>`;
    return `<li class="element ${f.status}">
      <div class="thumbnail v-${f.family || "unknown"}">${escape(f.ext.slice(0, 5))}</div>
      <div class="middle"><div class="top"><span class="file-name" title="${escape(f.name)}">${escape(f.name)}</span>
      <span class="route">${route}</span></div>${bottom}</div>${badge}${remove}</li>`;
  }).join("");
}

function all() { renderQueue(); renderPanel(); }

async function refresh() {
  const answer = await api.state();
  const wasBusy = state.busy;
  state.files = answer.files;
  state.busy = answer.busy;
  all();
  if (state.busy && !state.polling) state.polling = setInterval(refresh, 400);
  if (!state.busy && state.polling) {
    clearInterval(state.polling);
    state.polling = null;
    if (wasBusy) {
      const ok = state.files.filter((f) => f.status === "done").length;
      const failed = state.files.filter((f) => f.status === "error").length;
      toast(failed ? t("Converted: {ok} · Failed: {failed}", { ok, failed }) : t("Done: saved to {path}", { path: appPath() }));
    }
  }
}

/* ------------------------------------------------------------ settings */

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme === "light" ? "light" : "dark";
  remember("mutatio-theme", document.documentElement.dataset.theme);
}

// Local copy of the look settings, read before Python answers so the window opens with the right theme.
// The real settings live in Python (settings.json); this copy only avoids a flash at start-up.
function remember(key, value) { try { localStorage.setItem(key, String(value)); } catch (e) { /* storage unavailable */ } }
function reread(key) { try { return localStorage.getItem(key); } catch (e) { return null; } }

// Text size: every font size in style.css is multiplied by --text-scale (1, 1.15 or 1.3)
const TEXT_SIZES = [1, 1.15, 1.3];
function applyTextSize(size) {
  const value = TEXT_SIZES.includes(Number(size)) ? Number(size) : 1;
  document.documentElement.style.setProperty("--text-scale", String(value));
  remember("mutatio-size", value);
  document.querySelectorAll(".text-size button").forEach((b) =>
    b.setAttribute("aria-pressed", String(Number(b.dataset.size) === value)));
}

function applyInfo(info) {
  state.info = info;
  state.settings = info.settings || {};
  state.language = info.language || "fr";
  if (!info.online) document.title = info.name;  // online, the page keeps its full title (search engines)
  $("app-name").textContent = info.name;
  $("format-count").textContent = t("{n} formats", { n: info.format_count });
  $("about").textContent = t("{name} {v} · GPL-3.0 licence · 100% offline", { name: info.name, v: info.version });
  $("language").innerHTML = Object.entries(info.languages).map(([code, name]) =>
    `<option value="${code}"${code === state.language ? " selected" : ""}>${escape(name)}</option>`).join("");
  translatePage();
}

function readOptions() {
  return {
    quality: Number($("quality").value),
    max_width: Number($("width").value),
    strip_metadata: $("strip-metadata").getAttribute("aria-checked") === "true",
    auto_open: $("auto-open").checked,
  };
}

/* ------------------------------------------------------------ events */

function added(list) {
  if (list && list.length) toast(tn(list.length, "{n} file added", "{n} files added"));
}

function bind() {
  $("theme-button").addEventListener("click", () => {
    const theme = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(theme);
    api.save_settings({ theme });
  });
  document.querySelectorAll(".text-size button").forEach((b) => b.addEventListener("click", () => {
    applyTextSize(b.dataset.size);
    api.save_settings({ text_size: Number(b.dataset.size) });
  }));
  $("language").addEventListener("change", async (e) => {
    applyInfo(await api.choose_language(e.target.value));
    refresh();
  });
  $("choose-button").addEventListener("click", async () => { added(await api.choose_files()); refresh(); });
  $("clear-button").addEventListener("click", async () => { await api.clear(); refresh(); });
  $("pdf-button").addEventListener("click", async () => {
    const r = await api.combine_pdf();
    toast(r.ok ? t("PDF created in {path}", { path: appPath(state.info.subfolders[1]) }) : r.error);
  });
  $("open-folder").addEventListener("click", () => api.open_folder(null));
  $("open-results").addEventListener("click", () => api.open_results());
  $("auto-open").addEventListener("change", (e) => api.save_settings({ auto_open: e.target.checked }));

  // Settings panel
  const openSettings = (app_open) => {
    $("settings").hidden = !app_open;
    $("overlay").hidden = !app_open;
    $("settings-button").setAttribute("aria-expanded", String(app_open));
    (app_open ? $("close-settings") : $("settings-button")).focus();
  };
  $("settings-button").addEventListener("click", () => openSettings($("settings").hidden));
  $("close-settings").addEventListener("click", () => openSettings(false));
  $("overlay").addEventListener("click", () => openSettings(false));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("settings").hidden) openSettings(false); });
  $("convert-button").addEventListener("click", async () => {
    await api.convert(readOptions());
    state.busy = true;
    refresh();
  });

  $("quality").addEventListener("input", (e) => { $("quality-value").textContent = `${e.target.value} %`; });
  $("quality").addEventListener("change", () => api.save_settings({ quality: Number($("quality").value) }));
  $("width").addEventListener("change", () => api.save_settings({ max_width: Number($("width").value) }));
  $("strip-metadata").addEventListener("click", (e) => {
    const button = e.currentTarget;
    const selected = button.getAttribute("aria-checked") !== "true";
    button.setAttribute("aria-checked", String(selected));
    api.save_settings({ strip_metadata: selected });
  });
  $("search").addEventListener("input", (e) => { state.search = e.target.value; renderPanel(); });

  $("families").addEventListener("click", (e) => {
    const b = e.target.closest("[data-family]");
    if (b) { state.family = b.dataset.family; renderPanel(); }
  });
  $("formats").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-target]");
    if (!b) return;
    state.family = b.dataset.family;
    if (b.dataset.family === "all") {
      state.files = await api.set_target_all(b.dataset.target);
    } else {
      state.settings.targets = { ...(state.settings.targets || {}), [b.dataset.family]: b.dataset.target };
      state.files = await api.set_target(b.dataset.family, b.dataset.target);
    }
    all();
  });
  $("queue").addEventListener("change", async (e) => {
    if (e.target.matches("select[data-id]")) { await api.set_file_target(e.target.dataset.id, e.target.value); refresh(); }
  });
  $("queue").addEventListener("click", async (e) => {
    const r = e.target.closest("[data-remove]");
    if (r) { await api.remove(r.dataset.remove); refresh(); return; }
    const a = e.target.closest("[data-show]");
    if (a) api.show_file(a.dataset.show);
  });

  // Drag and drop: the page handles the visual effect, Python receives the real paths (main.py).
  const zone = $("drop-zone");
  let depth = 0;
  document.addEventListener("dragenter", (e) => { e.preventDefault(); depth++; zone.classList.add("hover"); });
  document.addEventListener("dragover", (e) => { e.preventDefault(); });
  document.addEventListener("dragleave", () => { if (--depth <= 0) { depth = 0; zone.classList.remove("hover"); } });
  document.addEventListener("drop", (e) => {
    e.preventDefault();
    depth = 0;
    zone.classList.remove("hover");
    // Desktop app: main.py receives the real paths. Online and demo: the page passes the files themselves.
    if (api.drop_files) api.drop_files([...e.dataTransfer.files]).then((l) => { added(l); refresh(); });
  });
}

// Called by Python after files are dropped
window.app = { received(list) { added(list); refresh(); } };

let bound = false;
async function start() {
  applyInfo(await api.info());
  applyTheme(state.settings.theme);
  applyTextSize(state.settings.text_size);
  $("quality").value = state.settings.quality ?? 82;
  $("quality-value").textContent = `${$("quality").value} %`;
  $("width").value = String(state.settings.max_width ?? 0);
  $("strip-metadata").setAttribute("aria-checked", String(state.settings.strip_metadata !== false));
  $("auto-open").checked = Boolean(state.settings.auto_open);
  if (state.info.online) {  // the browser downloads results itself: no folder to open
    $("auto-open").closest("label").hidden = true;
    $("open-folder").hidden = true;
    $("subfolders").hidden = true;
  }
  if (!bound) { bind(); bound = true; }  // event handlers use the global `api`, so bind them once
  refresh();
}

/* ------------------------------------------------------------ browser demo */

function fakeApi() {
  const S = (ids) => ids.map((id) => ({ id, label: {"webp": "WebP", "opus": "Opus", "wv": "WavPack", "adoc": "AsciiDoc", "typ": "Typst", "ipynb": "Jupyter", "wiki": "MediaWiki", "dbk": "DocBook"}[id] || id.toUpperCase() }));
  const families = [
    ["image", ["webp", "png", "jpg", "avif", "heic", "gif", "bmp", "tiff", "ico", "icns", "jp2", "tga", "qoi", "pdf"]],
    ["audio", ["mp3", "m4a", "aac", "flac", "wav", "ogg", "opus", "aiff", "wma", "ac3", "wv", "caf", "m4r", "mp2"]],
    ["video", ["mp4", "webm", "mkv", "mov", "avi", "m4v", "wmv", "flv", "mpg", "ts", "3gp", "ogv", "gif", "webp", "mp3", "m4a", "aac", "ogg", "opus", "wav", "flac", "jpg", "png", "srt"]],
    ["document", ["docx", "pdf", "odt", "html", "md", "txt", "epub", "rtf", "pptx", "tex", "rst", "adoc", "org", "typ", "fb2", "ipynb", "wiki", "dbk"]],
    ["pdf", ["docx", "odt", "rtf", "html", "md", "txt", "epub", "png", "jpg", "webp", "tiff", "svg"]],
    ["data", ["xlsx", "ods", "csv", "tsv", "json", "jsonl", "xml", "yaml", "toml", "html", "md"]],
    ["archive", ["zip", "7z", "tar.gz", "tar.xz", "tar.bz2", "tar"]],
    ["subtitle", ["srt", "vtt", "ass", "ttml", "lrc", "txt"]],
    ["font", ["woff2", "woff", "ttf", "otf"]],
  ].map(([id, s]) => ({ id, label: FAMILY_LABELS[id], outputs: S(s) }));
  const languages = { fr: "Français", en: "English", es: "Español", de: "Deutsch", it: "Italiano" };
  const DEMO_FOLDERS = { "Images": ["webp", "png", "jpg", "avif", "heic", "gif", "bmp", "tiff", "ico", "icns", "jp2", "tga", "qoi", "svg"], "Audio": ["mp3", "m4a", "aac", "flac", "wav", "ogg", "opus", "aiff", "wma", "ac3", "wv", "caf", "m4r", "mp2"], "Videos": ["mp4", "webm", "mkv", "mov", "avi", "m4v", "wmv", "flv", "mpg", "ts", "3gp", "ogv"], "Other": ["xlsx", "ods", "csv", "tsv", "json", "jsonl", "xml", "yaml", "toml", "zip", "7z", "tar.gz", "tar.xz", "tar.bz2", "tar", "srt", "vtt", "ass", "ttml", "lrc", "woff2", "woff", "ttf", "otf"] };
  const key = (c) => Object.keys(DEMO_FOLDERS).find((d) => DEMO_FOLDERS[d].includes(c)) || "Documents";
  const familyOf = (ext) => ({ heic: "image", png: "image", jpg: "image", docx: "document", md: "document", mov: "video", mp4: "video", flac: "audio", wav: "audio", csv: "data", zip: "archive", srt: "subtitle", pdf: "pdf", ttf: "font", xlsx: "data" }[ext] || null);
  let files = [];
  let n = 0;
  let language = "fr";
  const settings = { theme: "dark", language, text_size: 1, quality: 82, max_width: 0, strip_metadata: true, auto_open: false, targets: {} };
  const publicFiles = () => files.map((f) => ({ ...f, folder: f.key ? t(f.key) : null }));
  const add = (names) => names.map((name) => {
    const ext = name.split(".").pop().toLowerCase();
    const family = familyOf(ext);
    const targets = family ? families.find((f) => f.id === family).outputs.map((s) => s.id).filter((c) => c !== ext) : [];
    const target = settings.targets[family] && targets.includes(settings.targets[family]) ? settings.targets[family] : targets[0] || null;
    const f = { id: "d" + n++, name, ext: ext.toUpperCase(), family, size: "2,4 Mo", target, targets, status: family ? "waiting" : "unsupported", pct: 0,
      output: null, key: target ? key(target) : null, error: family ? null : `.${ext} ?` };
    files.push(f);
    return f;
  });
  add(["holiday_beach_001.heic", "lease_agreement.docx", "birthday_party.mov", "podcast_episode_12.flac"]);
  let timer = null;
  const busy = () => files.some((f) => f.status === "in_progress" || (timer && f.status === "waiting"));
  const info = async () => ({ name: "Mutatio", version: "demo", format_count: 147, families, folder: "", language, languages,
    subfolders: ["Images", "Documents", "Videos", "Audio", "Other"].map((d) => t(d)), settings });
  return {
    demo: true,
    info,
    choose_language: async (code) => { language = code; settings.language = code; state.language = code; return info(); },
    state: async () => ({ files: publicFiles(), busy: busy() }),
    save_settings: async (r) => Object.assign(settings, r),
    choose_files: async () => add(["meeting_notes.md", "logo.png", "invoice.pdf"]),
    set_target_all: async (c) => { files.forEach((f) => { if (f.status === "waiting" && f.targets.includes(c)) { f.target = c; f.key = key(c); } }); return publicFiles(); },
    open_results: async () => toast(t("In the app, this opens the folder.")),
    drop_files: async (list) => add(list.map((f) => f.name)),
    clear: async () => { files = files.filter((f) => f.status === "in_progress"); },
    remove: async (id) => { files = files.filter((f) => f.id !== id); },
    set_target: async (fam, c) => { settings.targets[fam] = c; files.forEach((f) => { if (f.family === fam && f.status === "waiting") { f.target = c; f.key = key(c); } }); return publicFiles(); },
    set_file_target: async (id, c) => { const f = files.find((x) => x.id === id); f.target = c; f.key = key(c); },
    combine_pdf: async () => ({ ok: true }),
    open_folder: async () => toast(t("In the app, this opens the folder.")),
    show_file: async () => toast(t("In the app, this shows the file in your file manager.")),
    convert: async () => {
      if (timer) return 0;
      timer = setInterval(() => {
        const f = files.find((x) => x.status === "in_progress") || files.find((x) => x.status === "waiting");
        if (!f) { clearInterval(timer); timer = null; return; }
        f.status = "in_progress";
        f.pct = Math.min(100, f.pct + 20);
        if (f.pct === 100) f.status = "done";
      }, 250);
      return files.filter((f) => f.status === "waiting").length;
    },
  };
}

// The demo only starts if no app answers; if the app connects later, it replaces the demo.
// On the website (docs/), online.js provides window.mutatioOnline: the real conversions, in the browser.
function run(source) {
  if (api && !api.demo) return;
  if (api && source.demo) return;
  api = source;
  start();
}
applyTheme(reread("mutatio-theme"));
if (reread("mutatio-size")) applyTextSize(reread("mutatio-size"));
window.addEventListener("pywebviewready", () => run(window.pywebview.api));
setTimeout(() => { if (!api && !(window.pywebview && window.pywebview.api)) run(fakeApi()); }, 1500);
if (window.pywebview && window.pywebview.api) run(window.pywebview.api);
else if (window.mutatioOnline) run(window.mutatioOnline());
