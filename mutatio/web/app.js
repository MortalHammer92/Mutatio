"use strict";

/* Interface du Mutatio.
   Dans l'appli, `pywebview.api` relie cette page au moteur Python.
   Ouverte dans un simple navigateur, la page utilise une démo (fausseApi) pour qu'on puisse la regarder. */

const $ = (id) => document.getElementById(id);
const etat = { infos: null, fichiers: [], famille: "image", recherche: "", occupe: false, sondage: null, reglages: {}, langue: "fr" };
let api = null;

/* ------------------------------------------------------------ traductions */

// t("Convertir {n} fichiers", { n: 3 }) : texte source en français, traduit grâce à langues.js
function t(texte, variables) {
  const traduit = etat.langue === "fr" ? texte : ((window.TRADUCTIONS[texte] || {})[etat.langue] || texte);
  return traduit.replace(/\{(\w+)\}/g, (tout, nom) => (variables && nom in variables ? variables[nom] : tout));
}
// tn(3, "{n} fichier", "{n} fichiers") : singulier ou pluriel
function tn(n, singulier, pluriel) { return t(n > 1 ? pluriel : singulier, { n }); }

function traduirePage() {
  document.documentElement.lang = etat.langue;
  document.querySelectorAll("[data-t]").forEach((el) => { el.textContent = t(el.dataset.t); });
  document.querySelectorAll("[data-t-aria]").forEach((el) => el.setAttribute("aria-label", t(el.dataset.tAria)));
  document.querySelectorAll("[data-t-title]").forEach((el) => el.setAttribute("title", t(el.dataset.tTitle)));
}

const LIBELLES_FAMILLES = { image: "Images", audio: "Audio", video: "Vidéo", document: "Documents", pdf: "PDF", donnees: "Données", archive: "Archives", soustitre: "Sous-titres" };
const STATUTS = { attente: "En attente", termine: "Afficher", erreur: "Échec", non_pris: "Non pris" };
const AIDES = {
  webp: "Le plus léger pour les images, lu partout aujourd'hui.", png: "Sans perte, garde la transparence.",
  jpg: "Compatible partout, parfait pour les photos.", avif: "Encore plus léger que le WebP, encodage plus lent.",
  gif: "Animation sans son, en boucle.", bmp: "Image simple, sans compression.", tiff: "Format pro, pour l'impression et les scans.",
  ico: "Icône (plusieurs tailles dans un fichier).", pdf: "Une page par image. Pour tout réunir : « Assembler les images en un PDF ».",
  mp3: "Le format audio universel.", m4a: "Audio AAC, idéal pour iPhone.", flac: "Audio sans aucune perte de qualité.",
  wav: "Audio brut, lu partout, très lourd.", ogg: "Audio libre et léger.", opus: "Excellent pour la voix et les podcasts.",
  aiff: "Audio brut pour Mac.", mp4: "La vidéo lue partout (H.264).", webm: "Vidéo très légère pour le web (VP9).",
  mkv: "Vidéo souple, garde plusieurs pistes.", mov: "Vidéo pour Apple (QuickTime).", avi: "Ancien format vidéo, pour les vieux lecteurs.",
  docx: "Document Word.", odt: "Document LibreOffice.", html: "Page web autonome.", md: "Texte simple avec mise en forme légère.",
  txt: "Texte brut, sans mise en forme.", epub: "Livre numérique.", rtf: "Texte enrichi, ouvert par tous les traitements de texte.",
  tex: "Source LaTeX, pour les documents scientifiques.", rst: "reStructuredText, pour la documentation.",
  json: "Données structurées.", csv: "Tableau lisible par Excel.", tsv: "Tableau séparé par des tabulations.",
  zip: "Archive compatible avec tous les ordinateurs.", "tar.gz": "Archive compressée, courante sous Linux.",
  "tar.xz": "Archive très compressée.", tar: "Archive sans compression.",
  srt: "Sous-titres les plus répandus.", vtt: "Sous-titres pour le web.", ass: "Sous-titres avec styles et couleurs."
};
// Même format, sens différent selon ce qu'on convertit
const AIDES_FAMILLE = {
  document: { pdf: "Document à imprimer ou à partager, identique partout." },
  pdf: { png: "Une image par page (un dossier si le PDF a plusieurs pages).", jpg: "Une image par page (un dossier si le PDF a plusieurs pages).",
         webp: "Une image par page (un dossier si le PDF a plusieurs pages).", txt: "Récupère le texte du PDF, sans la mise en page." }
};
const AIDE_TOUS = "Choisis un format : chaque fichier compatible sera converti dedans.";

/* ------------------------------------------------------------ outils */

function echapper(texte) {
  return String(texte ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function libelle(id) {
  for (const f of etat.infos.familles) for (const s of f.sorties) if (s.id === id) return s.libelle;
  return id.toUpperCase();
}
function cheminAppli(sousDossier) {
  return [t("Téléchargements"), etat.infos.nom, sousDossier].filter(Boolean).join(" › ");
}
function toast(message) {
  const el = $("toast");
  el.textContent = message;
  el.hidden = false;
  clearTimeout(toast.minuteur);
  toast.minuteur = setTimeout(() => { el.hidden = true; }, 3500);
}

/* ------------------------------------------------------------ affichage */

function famillesPresentes() {
  const comptes = {};
  for (const f of etat.fichiers) if (f.famille && f.statut !== "termine") comptes[f.famille] = (comptes[f.famille] || 0) + 1;
  return comptes;
}

function enAttente() { return etat.fichiers.filter((f) => f.famille && f.statut !== "termine" && f.statut !== "en_cours"); }

function cibleActive(famille) {
  if (famille === "tous") {
    const cibles = new Set(enAttente().map((f) => f.cible));
    return cibles.size === 1 ? [...cibles][0] : null;
  }
  const f = etat.fichiers.find((x) => x.famille === famille && x.statut !== "termine");
  if (f) return f.cible;
  const fam = etat.infos.familles.find((x) => x.id === famille);
  return (etat.reglages.cibles || {})[famille] || fam.sorties[0].id;
}

function afficherPanneau() {
  // Les 7 catégories sont toujours là, au même endroit : rien ne saute quand on passe de l'une à l'autre.
  const comptes = famillesPresentes();
  $("familles").innerHTML = `<button class="puce tous${etat.famille === "tous" ? " active" : ""}" data-famille="tous">${echapper(t("Tous"))}</button><span class="separateur" aria-hidden="true"></span>` +
    etat.infos.familles.map((f) =>
    `<button class="puce${f.id === etat.famille ? " active" : ""}${comptes[f.id] ? " a-fichiers" : ""}" data-famille="${f.id}"` +
    `${comptes[f.id] ? ` title="${tn(comptes[f.id], "{n} fichier", "{n} fichiers")}"` : ""}>${echapper(t(LIBELLES_FAMILLES[f.id]))}</button>`).join("");

  let choix;
  const q = etat.recherche.trim().toLowerCase();
  if (q) {
    choix = [];
    for (const f of etat.infos.familles) for (const s of f.sorties)
      if ((s.id.includes(q) || s.libelle.toLowerCase().includes(q)) && !choix.some((c) => c.id === s.id)) choix.push({ ...s, famille: f.id });
  } else if (etat.famille === "tous") {
    // Tous les formats possibles pour au moins un fichier de la file (ou tous les formats si la file est vide)
    const possibles = new Set(enAttente().flatMap((f) => f.cibles));
    choix = [];
    for (const f of etat.infos.familles) for (const s of f.sorties)
      if ((!possibles.size || possibles.has(s.id)) && !choix.some((c) => c.id === s.id)) choix.push({ ...s, famille: "tous" });
  } else {
    const fam = etat.infos.familles.find((f) => f.id === etat.famille);
    choix = fam.sorties.map((s) => ({ ...s, famille: fam.id }));
  }
  const active = cibleActive(etat.famille);
  $("formats").classList.toggle("defile", choix.length > 10);
  $("formats").innerHTML = choix.length ? choix.map((s) =>
    `<button class="format${s.famille === etat.famille && s.id === active ? " actif" : ""}" data-famille="${s.famille}" data-cible="${s.id}">${echapper(s.libelle)}</button>`).join("")
    : `<span class="discret petit-texte" style="grid-column: 1 / -1">${echapper(t("Aucun format trouvé pour « {q} ».", { q: etat.recherche }))}</span>`;
  const aide = etat.famille === "tous" ? AIDE_TOUS : ((AIDES_FAMILLE[etat.famille] || {})[active] || AIDES[active]);
  $("aide-format").textContent = aide ? t(aide) : "";

  const termines = {};
  for (const f of etat.fichiers) if (f.statut === "termine") termines[f.dossier] = (termines[f.dossier] || 0) + 1;
  $("sous-dossiers").innerHTML = etat.infos.sous_dossiers.map((d) =>
    `<span class="dossier">${echapper(d)} <span class="compte">${termines[d] || ""}</span></span>`).join("");
  $("chemin-sortie").textContent = cheminAppli();

  const nbAttente = etat.fichiers.filter((f) => f.statut === "attente").length;
  $("bouton-convertir").disabled = etat.occupe || nbAttente === 0;
  $("texte-convertir").textContent = etat.occupe ? t("Conversion en cours…")
    : nbAttente ? tn(nbAttente, "Convertir {n} fichier", "Convertir {n} fichiers") : t("Convertir");
  $("bouton-pdf").hidden = etat.fichiers.filter((f) => f.famille === "image").length < 2;
  $("ouvrir-resultats").hidden = etat.occupe || !etat.fichiers.some((f) => f.statut === "termine");
}

function afficherFile() {
  const liste = $("file");
  $("file-vide").hidden = etat.fichiers.length > 0;
  liste.hidden = etat.fichiers.length === 0;
  const finis = etat.fichiers.filter((f) => f.statut === "termine").length;
  $("resume-file").textContent = etat.fichiers.length
    ? `${tn(etat.fichiers.length, "{n} fichier", "{n} fichiers")} · ${tn(finis, "{n} terminé", "{n} terminés")}` : t("vide");

  liste.innerHTML = etat.fichiers.map((f) => {
    const options = f.cibles.map((c) => `<option value="${c}"${c === f.cible ? " selected" : ""}>${echapper(libelle(c))}</option>`).join("");
    const fige = f.statut === "en_cours" || f.statut === "termine" ? "disabled" : "";
    const trajet = f.famille
      ? `${echapper(f.ext)} → <select data-id="${f.id}" aria-label="${echapper(t("Format de sortie"))}" ${fige}>${options}</select> · ${echapper(f.dossier)}`
      : echapper(f.taille);
    const bas = f.erreur
      ? `<div class="message-erreur" title="${echapper(f.erreur)}">${echapper(f.erreur)}</div>`
      : `<div class="barre-prog"><div style="width:${f.pct}%"></div></div>`;
    const texte = f.statut === "en_cours" ? `${f.pct} %` : t(STATUTS[f.statut]);
    const pastille = f.statut === "termine"
      ? `<button class="pastille termine" data-afficher="${f.id}" title="${echapper(t("Afficher dans le dossier"))}">${echapper(texte)}</button>`
      : `<span class="pastille ${f.statut}">${echapper(texte)}</span>`;
    const retirer = f.statut === "en_cours" ? `<span class="retirer"></span>`
      : `<button class="retirer" data-retirer="${f.id}" aria-label="${echapper(t("Retirer {nom}", { nom: f.nom }))}"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18"/></svg></button>`;
    return `<li class="element ${f.statut}">
      <div class="vignette v-${f.famille || "inconnu"}">${echapper(f.ext.slice(0, 5))}</div>
      <div class="milieu"><div class="haut"><span class="nom-fichier" title="${echapper(f.nom)}">${echapper(f.nom)}</span>
      <span class="trajet">${trajet}</span></div>${bas}</div>${pastille}${retirer}</li>`;
  }).join("");
}

function tout() { afficherFile(); afficherPanneau(); }

async function rafraichir() {
  const reponse = await api.etat();
  const etaitOccupe = etat.occupe;
  etat.fichiers = reponse.fichiers;
  etat.occupe = reponse.occupe;
  tout();
  if (etat.occupe && !etat.sondage) etat.sondage = setInterval(rafraichir, 400);
  if (!etat.occupe && etat.sondage) {
    clearInterval(etat.sondage);
    etat.sondage = null;
    if (etaitOccupe) {
      const ok = etat.fichiers.filter((f) => f.statut === "termine").length;
      const ko = etat.fichiers.filter((f) => f.statut === "erreur").length;
      toast(ko ? t("Converti : {ok} · Échec : {ko}", { ok, ko }) : t("Terminé : rangé dans {chemin}", { chemin: cheminAppli() }));
    }
  }
}

/* ------------------------------------------------------------ réglages */

function appliquerTheme(theme) {
  document.documentElement.dataset.theme = theme === "clair" ? "clair" : "sombre";
}

function appliquerInfos(infos) {
  etat.infos = infos;
  etat.reglages = infos.reglages || {};
  etat.langue = infos.langue || "fr";
  document.title = infos.nom;
  $("nom-appli").textContent = infos.nom;
  $("nb-formats").textContent = t("{n} formats", { n: infos.nb_formats });
  $("a-propos").textContent = t("{nom} {v} · licence GPL-3.0 · 100 % hors ligne", { nom: infos.nom, v: infos.version });
  $("langue").innerHTML = Object.entries(infos.langues).map(([code, nom]) =>
    `<option value="${code}"${code === etat.langue ? " selected" : ""}>${echapper(nom)}</option>`).join("");
  traduirePage();
}

function lireOptions() {
  return {
    qualite: Number($("qualite").value),
    largeur_max: Number($("largeur").value),
    retirer_meta: $("retirer-meta").getAttribute("aria-checked") === "true",
    ouvrir_auto: $("ouvrir-auto").checked,
  };
}

/* ------------------------------------------------------------ événements */

function ajoutes(liste) {
  if (liste && liste.length) toast(tn(liste.length, "{n} fichier ajouté", "{n} fichiers ajoutés"));
}

function brancher() {
  $("bouton-theme").addEventListener("click", () => {
    const theme = document.documentElement.dataset.theme === "sombre" ? "clair" : "sombre";
    appliquerTheme(theme);
    api.sauver_reglages({ theme });
  });
  $("langue").addEventListener("change", async (e) => {
    appliquerInfos(await api.choisir_langue(e.target.value));
    rafraichir();
  });
  $("bouton-choisir").addEventListener("click", async () => { ajoutes(await api.choisir_fichiers()); rafraichir(); });
  $("bouton-vider").addEventListener("click", async () => { await api.vider(); rafraichir(); });
  $("bouton-pdf").addEventListener("click", async () => {
    const r = await api.assembler_pdf();
    toast(r.ok ? t("PDF créé dans {chemin}", { chemin: cheminAppli(etat.infos.sous_dossiers[1]) }) : r.erreur);
  });
  $("ouvrir-dossier").addEventListener("click", () => api.ouvrir_dossier(null));
  $("ouvrir-resultats").addEventListener("click", () => api.ouvrir_resultats());
  $("ouvrir-auto").addEventListener("change", (e) => api.sauver_reglages({ ouvrir_auto: e.target.checked }));

  // Panneau Paramètres
  const ouvrirParametres = (ouvert) => {
    $("parametres").hidden = !ouvert;
    $("voile").hidden = !ouvert;
    $("bouton-parametres").setAttribute("aria-expanded", String(ouvert));
    (ouvert ? $("fermer-parametres") : $("bouton-parametres")).focus();
  };
  $("bouton-parametres").addEventListener("click", () => ouvrirParametres($("parametres").hidden));
  $("fermer-parametres").addEventListener("click", () => ouvrirParametres(false));
  $("voile").addEventListener("click", () => ouvrirParametres(false));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("parametres").hidden) ouvrirParametres(false); });
  $("bouton-convertir").addEventListener("click", async () => {
    await api.convertir(lireOptions());
    etat.occupe = true;
    rafraichir();
  });

  $("qualite").addEventListener("input", (e) => { $("valeur-qualite").textContent = `${e.target.value} %`; });
  $("qualite").addEventListener("change", () => api.sauver_reglages({ qualite: Number($("qualite").value) }));
  $("largeur").addEventListener("change", () => api.sauver_reglages({ largeur_max: Number($("largeur").value) }));
  $("retirer-meta").addEventListener("click", (e) => {
    const bouton = e.currentTarget;
    const actif = bouton.getAttribute("aria-checked") !== "true";
    bouton.setAttribute("aria-checked", String(actif));
    api.sauver_reglages({ retirer_meta: actif });
  });
  $("recherche").addEventListener("input", (e) => { etat.recherche = e.target.value; afficherPanneau(); });

  $("familles").addEventListener("click", (e) => {
    const b = e.target.closest("[data-famille]");
    if (b) { etat.famille = b.dataset.famille; afficherPanneau(); }
  });
  $("formats").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-cible]");
    if (!b) return;
    etat.famille = b.dataset.famille;
    if (b.dataset.famille === "tous") {
      etat.fichiers = await api.definir_cible_tous(b.dataset.cible);
    } else {
      etat.reglages.cibles = { ...(etat.reglages.cibles || {}), [b.dataset.famille]: b.dataset.cible };
      etat.fichiers = await api.definir_cible(b.dataset.famille, b.dataset.cible);
    }
    tout();
  });
  $("file").addEventListener("change", async (e) => {
    if (e.target.matches("select[data-id]")) { await api.definir_cible_fichier(e.target.dataset.id, e.target.value); rafraichir(); }
  });
  $("file").addEventListener("click", async (e) => {
    const r = e.target.closest("[data-retirer]");
    if (r) { await api.retirer(r.dataset.retirer); rafraichir(); return; }
    const a = e.target.closest("[data-afficher]");
    if (a) api.afficher_fichier(a.dataset.afficher);
  });

  // Glisser-déposer : la page gère l'effet visuel, Python reçoit les vrais chemins (main.py).
  const zone = $("zone-depot");
  let profondeur = 0;
  document.addEventListener("dragenter", (e) => { e.preventDefault(); profondeur++; zone.classList.add("survol"); });
  document.addEventListener("dragover", (e) => { e.preventDefault(); });
  document.addEventListener("dragleave", () => { if (--profondeur <= 0) { profondeur = 0; zone.classList.remove("survol"); } });
  document.addEventListener("drop", (e) => {
    e.preventDefault();
    profondeur = 0;
    zone.classList.remove("survol");
    if (api.demo) api.deposer([...e.dataTransfer.files].map((f) => f.name)).then((l) => { ajoutes(l); rafraichir(); });
  });
}

// Appelé par Python après un dépôt de fichiers
window.app = { recus(liste) { ajoutes(liste); rafraichir(); } };

async function demarrer() {
  appliquerInfos(await api.infos());
  appliquerTheme(etat.reglages.theme);
  $("qualite").value = etat.reglages.qualite ?? 82;
  $("valeur-qualite").textContent = `${$("qualite").value} %`;
  $("largeur").value = String(etat.reglages.largeur_max ?? 0);
  $("retirer-meta").setAttribute("aria-checked", String(etat.reglages.retirer_meta !== false));
  $("ouvrir-auto").checked = Boolean(etat.reglages.ouvrir_auto);
  brancher();
  rafraichir();
}

/* ------------------------------------------------------------ démo navigateur */

function fausseApi() {
  const S = (ids) => ids.map((id) => ({ id, libelle: { webp: "WebP", opus: "Opus", "tar.gz": "TAR.GZ", "tar.xz": "TAR.XZ" }[id] || id.toUpperCase() }));
  const familles = [
    ["image", ["webp", "png", "jpg", "avif", "gif", "bmp", "tiff", "ico", "pdf"]],
    ["audio", ["mp3", "m4a", "flac", "wav", "ogg", "opus", "aiff"]],
    ["video", ["mp4", "webm", "mkv", "mov", "avi", "gif", "mp3", "m4a", "wav", "flac"]],
    ["document", ["docx", "pdf", "odt", "html", "md", "txt", "epub", "rtf", "tex", "rst"]],
    ["pdf", ["png", "jpg", "webp", "txt"]],
    ["donnees", ["json", "csv", "tsv"]],
    ["archive", ["zip", "tar.gz", "tar.xz", "tar"]],
    ["soustitre", ["srt", "vtt", "ass"]],
  ].map(([id, s]) => ({ id, libelle: LIBELLES_FAMILLES[id], sorties: S(s) }));
  const langues = { fr: "Français", en: "English", es: "Español", de: "Deutsch", it: "Italiano" };
  const cle = (c) => (["mp3", "m4a", "flac", "wav", "ogg", "opus", "aiff"].includes(c) ? "Audio"
    : ["mp4", "webm", "mkv", "mov", "avi"].includes(c) ? "Vidéos"
    : ["webp", "png", "jpg", "avif", "gif", "bmp", "tiff", "ico"].includes(c) ? "Images"
    : ["json", "csv", "tsv", "zip", "tar", "tar.gz", "tar.xz", "srt", "vtt", "ass"].includes(c) ? "Autres" : "Documents");
  const familleDe = (ext) => ({ heic: "image", png: "image", jpg: "image", docx: "document", md: "document", mov: "video", mp4: "video", flac: "audio", wav: "audio", csv: "donnees", zip: "archive", srt: "soustitre", pdf: "pdf" }[ext] || null);
  let fichiers = [];
  let n = 0;
  let langue = "fr";
  const reglages = { theme: "sombre", langue, qualite: 82, largeur_max: 0, retirer_meta: true, ouvrir_auto: false, cibles: {} };
  const publics = () => fichiers.map((f) => ({ ...f, dossier: f.cle ? t(f.cle) : null }));
  const ajouter = (noms) => noms.map((nom) => {
    const ext = nom.split(".").pop().toLowerCase();
    const famille = familleDe(ext);
    const cibles = famille ? familles.find((f) => f.id === famille).sorties.map((s) => s.id).filter((c) => c !== ext) : [];
    const cible = reglages.cibles[famille] && cibles.includes(reglages.cibles[famille]) ? reglages.cibles[famille] : cibles[0] || null;
    const f = { id: "d" + n++, nom, ext: ext.toUpperCase(), famille, taille: "2,4 Mo", cible, cibles, statut: famille ? "attente" : "non_pris", pct: 0,
      sortie: null, cle: cible ? cle(cible) : null, erreur: famille ? null : `.${ext} ?` };
    fichiers.push(f);
    return f;
  });
  ajouter(["holiday_beach_001.heic", "lease_agreement.docx", "birthday_party.mov", "podcast_episode_12.flac"]);
  let minuteur = null;
  const occupe = () => fichiers.some((f) => f.statut === "en_cours" || (minuteur && f.statut === "attente"));
  const infos = async () => ({ nom: "Mutatio", version: "démo", nb_formats: 81, familles, dossier: "", langue, langues,
    sous_dossiers: ["Images", "Documents", "Vidéos", "Audio", "Autres"].map((d) => t(d)), reglages });
  return {
    demo: true,
    infos,
    choisir_langue: async (code) => { langue = code; reglages.langue = code; etat.langue = code; return infos(); },
    etat: async () => ({ fichiers: publics(), occupe: occupe() }),
    sauver_reglages: async (r) => Object.assign(reglages, r),
    choisir_fichiers: async () => ajouter(["meeting_notes.md", "logo.png", "invoice.pdf"]),
    definir_cible_tous: async (c) => { fichiers.forEach((f) => { if (f.statut === "attente" && f.cibles.includes(c)) { f.cible = c; f.cle = cle(c); } }); return publics(); },
    ouvrir_resultats: async () => toast(t("Dans l'appli, ceci ouvre le dossier.")),
    deposer: async (noms) => ajouter(noms),
    vider: async () => { fichiers = fichiers.filter((f) => f.statut === "en_cours"); },
    retirer: async (id) => { fichiers = fichiers.filter((f) => f.id !== id); },
    definir_cible: async (fam, c) => { reglages.cibles[fam] = c; fichiers.forEach((f) => { if (f.famille === fam && f.statut === "attente") { f.cible = c; f.cle = cle(c); } }); return publics(); },
    definir_cible_fichier: async (id, c) => { const f = fichiers.find((x) => x.id === id); f.cible = c; f.cle = cle(c); },
    assembler_pdf: async () => ({ ok: true }),
    ouvrir_dossier: async () => toast(t("Dans l'appli, ceci ouvre le dossier.")),
    afficher_fichier: async () => toast(t("Dans l'appli, ceci montre le fichier dans l'explorateur.")),
    convertir: async () => {
      if (minuteur) return 0;
      minuteur = setInterval(() => {
        const f = fichiers.find((x) => x.statut === "en_cours") || fichiers.find((x) => x.statut === "attente");
        if (!f) { clearInterval(minuteur); minuteur = null; return; }
        f.statut = "en_cours";
        f.pct = Math.min(100, f.pct + 20);
        if (f.pct === 100) f.statut = "termine";
      }, 250);
      return fichiers.filter((f) => f.statut === "attente").length;
    },
  };
}

function lancer(source) { if (!api) { api = source; demarrer(); } }
window.addEventListener("pywebviewready", () => lancer(window.pywebview.api));
setTimeout(() => { if (!api && !(window.pywebview && window.pywebview.api)) lancer(fausseApi()); }, 600);
if (window.pywebview && window.pywebview.api) lancer(window.pywebview.api);
