// D-Bot Color Cycling: plugin natif PhysCAD (Worker sandboxe, sans DOM ni Node).
// Colorise les pieces, sous-ensembles, corps ou familles D-Bot via appearance.edit
// applique STRICTEMENT corps par corps (bodies: [bodyId]) afin de preserver a 100 %
// le materiau physique, la densite et la masse de chaque corps.
// La restauration supprime uniquement les apparences prefixees "DBot-CC:".

var PREFIX = "DBot-CC: ";
var MAX_RUNTIME_MS = 45000;
var STORAGE_KEY = "dbot_cc_state";

var PALETTE_24 = [
  "#2563eb", "#dc2626", "#16a34a", "#ea580c", "#7c3aed", "#0891b2",
  "#ca8a04", "#db2777", "#4f46e5", "#059669", "#d97706", "#9333ea",
  "#0284c7", "#65a30d", "#e11d48", "#0d9488", "#b45309", "#6366f1",
  "#15803d", "#be123c", "#0369a1", "#4d7c0f", "#a21caf", "#c2410c"
];

var FAMILY_COLORS = {
  carenages: "#2a9d8f",
  structure: "#3b82f6",
  tpu: "#f97316",
  moteurs: "#dc2626",
  batteries: "#eab308",
  electronique: "#22c55e",
  visserie: "#94a3b8",
  autres: "#a855f7"
};

var FAMILY_LABELS = {
  carenages: "Carenages / Plastron",
  structure: "Structure Alu / Brides",
  tpu: "TPU / Butees",
  moteurs: "Moteurs RobStride",
  batteries: "Batteries / Paniers",
  electronique: "Electronique",
  visserie: "Visserie / Roulements",
  autres: "Autres"
};

function hslToHex(h, s, l) {
  var c = (1 - Math.abs(2 * l - 1)) * s;
  var hh = ((h % 360) + 360) % 360 / 60;
  var x = c * (1 - Math.abs((hh % 2) - 1));
  var r = 0, g = 0, b = 0;
  if (hh < 1) { r = c; g = x; }
  else if (hh < 2) { r = x; g = c; }
  else if (hh < 3) { g = c; b = x; }
  else if (hh < 4) { g = x; b = c; }
  else if (hh < 5) { r = x; b = c; }
  else { r = c; b = x; }
  var m = l - c / 2;
  var toHex = function (v) {
    var n = Math.max(0, Math.min(255, Math.round((v + m) * 255)));
    var str = n.toString(16);
    return str.length < 2 ? "0" + str : str;
  };
  return "#" + toHex(r) + toHex(g) + toHex(b);
}

function colorForIndex(index, seedOffset) {
  var idx = Math.abs(index + seedOffset);
  if (idx < PALETTE_24.length && seedOffset === 0) {
    return PALETTE_24[idx];
  }
  if (seedOffset > 0 && index < PALETTE_24.length) {
    return PALETTE_24[(index + seedOffset * 7) % PALETTE_24.length];
  }
  var hue = (idx * 137.508 + seedOffset * 47) % 360;
  var sat = 0.68 + ((idx % 3) * 0.07);
  var lig = 0.44 + ((idx % 4) * 0.05);
  return hslToHex(hue, sat, lig);
}

function buildCompMap(doc) {
  var map = {};
  var comps = doc.components || [];
  for (var i = 0; i < comps.length; i++) {
    map[comps[i].id] = comps[i];
  }
  return map;
}

function getAncestors(compId, compMap) {
  var chain = [];
  var cur = compId ? compMap[compId] : null;
  var guard = 0;
  while (cur && guard < 64) {
    chain.push(cur);
    cur = cur.parent ? compMap[cur.parent] : null;
    guard++;
  }
  return chain;
}

function isBodyVisible(body, compMap) {
  if (body.visible === false) return false;
  var chain = getAncestors(body.component, compMap);
  for (var i = 0; i < chain.length; i++) {
    if (chain[i].visible === false) return false;
  }
  return true;
}

function isNumberedPrefix(str, prefix) {
  if (str === prefix) return true;
  if (str.indexOf(prefix) !== 0) return false;
  var rest = str.slice(prefix.length).trim();
  if (rest === "") return true;
  for (var i = 0; i < rest.length; i++) {
    var ch = rest.charCodeAt(i);
    if (ch < 48 || ch > 57) return false;
  }
  return true;
}

function isGenericName(name) {
  if (!name) return true;
  var n = String(name).trim().toLowerCase();
  if (n === "" || n === "root") return true;
  if (isNumberedPrefix(n, "component")) return true;
  if (isNumberedPrefix(n, "composant")) return true;
  if (isNumberedPrefix(n, "corps")) return true;
  if (isNumberedPrefix(n, "body")) return true;
  return false;
}

function textMatchesAny(text, keywords) {
  var t = String(text || "").toLowerCase();
  for (var i = 0; i < keywords.length; i++) {
    if (t.indexOf(keywords[i]) !== -1) return true;
  }
  return false;
}

function getFullContextText(body, chain) {
  var parts = [body.name || ""];
  for (var i = 0; i < chain.length; i++) {
    if (chain[i].name) parts.push(chain[i].name);
  }
  return parts.join(" ");
}

function isFastener(body, chain) {
  var bodyText = String(body.name || "").toLowerCase();
  var fastWords = [
    "visserie", "ecrou", "écrou", "rondelle", "bolt", "screw", "nut", "washer",
    "91292a", "92290a", "93475a", "93625a", "92196a", "91251a", "90592a",
    "insert", "goujon", "circlip", "clavette", "goupille", "din912", "din934", "iso4762"
  ];
  if (textMatchesAny(bodyText, fastWords)) return true;
  if (/\bvis[\s_-]/i.test(bodyText) || /\bm[2-8]x\d+/i.test(bodyText)) return true;
  for (var i = 0; i < chain.length; i++) {
    var cn = String(chain[i].name || "").toLowerCase();
    if (cn === "visserie" || cn.indexOf("visserie") !== -1) return true;
    if (textMatchesAny(cn, ["91292a", "92290a", "93475a", "93625a", "rondelle", "ecrou", "écrou"])) return true;
  }
  return false;
}

function isMotorDetail(body, chain) {
  var motorWords = ["moteur_rs04", "moteur_rs06", "moteur_el05", "robstride", "rs04", "rs06", "el05"];
  for (var i = 0; i < chain.length; i++) {
    if (chain[i].folder === true) continue;
    var cn = String(chain[i].name || "").toLowerCase();
    if (textMatchesAny(cn, motorWords)) {
      return true;
    }
  }
  return false;
}

function getFolderKey(chain) {
  for (var i = 0; i < chain.length; i++) {
    if (chain[i].folder === true) {
      return { key: "fld:" + chain[i].id, label: chain[i].name || chain[i].id };
    }
  }
  return { key: "fld:root", label: "Racine" };
}

function getComponentKey(body, chain) {
  var chosen = null;
  for (var i = 0; i < chain.length; i++) {
    var c = chain[i];
    if (c.folder === true || c.id === "root" || c.parent === null) break;
    if (!isGenericName(c.name)) {
      chosen = c;
      break;
    }
  }
  if (!chosen) {
    for (var j = 0; j < chain.length; j++) {
      var cj = chain[j];
      if (cj.id !== "root" && cj.parent !== null) {
        chosen = cj;
        break;
      }
    }
  }
  if (!chosen) {
    return { key: "body:" + body.id, label: body.name || body.id };
  }
  return { key: "cmp:" + chosen.id, label: chosen.name || chosen.id };
}

function getFamilyKey(body, chain) {
  var text = getFullContextText(body, chain);
  if (isFastener(body, chain) || textMatchesAny(text, ["rb8016", "roulement", "bearing"])) {
    return "visserie";
  }
  if (textMatchesAny(text, ["tpu", "butee", "butée", "tampon", "capuchon"])) {
    return "tpu";
  }
  if (textMatchesAny(text, ["rs04", "rs06", "el05", "robstride", "moteur"])) {
    return "moteurs";
  }
  if (textMatchesAny(text, ["batterie", "panier"])) {
    return "batteries";
  }
  if (textMatchesAny(text, [
    "electronique", "électronique", "jetson", "spresense", "teensy", "busbar",
    "meanwell", "sunon", "pcb", "waveshare", "secu", "fusible", "lev100",
    "bmi270", "d4184", "pc817", "hub", "usb", "ventilateur"
  ])) {
    return "electronique";
  }
  if (textMatchesAny(text, ["carenage", "carénage", "plastron", "capot", "torse_haut", "torse gauche", "torse droit"])) {
    return "carenages";
  }
  if (textMatchesAny(text, [
    "7075", "6060", "6061", "alu", "bride", "plaque", "colonne", "traverse",
    "squelette", "waist_plate", "equerre", "équerre", "semelle", "eclisse",
    "éclisse", "pont", "support_hanche", "liaison_hanche", "cou - tube"
  ])) {
    return "structure";
  }
  return "autres";
}

function collectSelectedBodyIds(sel, doc, compMap) {
  var result = {};
  if (!sel) return result;
  var bodies = doc.bodies || [];

  var rawBodies = sel.bodies || [];
  for (var i = 0; i < rawBodies.length; i++) {
    var rb = rawBodies[i];
    var bid = typeof rb === "string" ? rb : (rb && rb.id);
    if (bid) result[bid] = true;
  }

  var rawFaces = sel.faces || [];
  for (var f = 0; f < rawFaces.length; f++) {
    var rf = rawFaces[f];
    if (rf && rf.body) result[rf.body] = true;
  }

  var rawEdges = sel.edges || [];
  for (var e = 0; e < rawEdges.length; e++) {
    var re = rawEdges[e];
    if (re && re.body) result[re.body] = true;
  }

  var compSet = {};
  var rawComps = sel.components || [];
  for (var c = 0; c < rawComps.length; c++) {
    var rc = rawComps[c];
    var cid = typeof rc === "string" ? rc : (rc && rc.id);
    if (cid) compSet[cid] = true;
  }

  if (Object.keys(compSet).length > 0) {
    for (var b = 0; b < bodies.length; b++) {
      var chain = getAncestors(bodies[b].component, compMap);
      for (var k = 0; k < chain.length; k++) {
        if (compSet[chain[k].id]) {
          result[bodies[b].id] = true;
          break;
        }
      }
    }
  }
  return result;
}

function truncateLabel(str, maxLen) {
  var s = String(str || "Piece").replace(/\s+/g, " ").trim();
  if (s.length <= maxLen) return s;
  return s.slice(0, maxLen - 1) + "…";
}

async function listDbotAppearanceIds() {
  var res = await physcad.commands.run("appearance.list", {});
  var list = (res && res.appearances) ? res.appearances : [];
  var ids = [];
  for (var i = 0; i < list.length; i++) {
    var name = list[i].name || "";
    if (name.indexOf(PREFIX) === 0) {
      ids.push(list[i].id);
    }
  }
  return ids;
}

async function clearDbotAppearances() {
  var ids = await listDbotAppearanceIds();
  if (ids.length === 0) return 0;
  await physcad.commands.run("appearance.delete", { ids: ids });
  return ids.length;
}

async function loadState() {
  var st = await physcad.storage.get(STORAGE_KEY);
  if (st && typeof st === "object") return st;
  return {
    active: false,
    mode: "component",
    seedOffset: 0,
    visibleOnly: true,
    skipFasteners: true,
    skipMotorDetails: false,
    selectionOnly: false,
    ensureMaterialView: true,
    groups: 0,
    coloredBodies: 0,
    skippedNoMaterial: 0,
    partial: false,
    durationMs: 0
  };
}

async function runApply(args) {
  var startMs = Date.now();
  var prev = await loadState();
  var mode = args.mode || prev.mode || "component";
  if (mode !== "component" && mode !== "folder" && mode !== "body" && mode !== "family") {
    throw new Error("Mode invalide : " + mode);
  }

  var visibleOnly = typeof args.visibleOnly === "boolean" ? args.visibleOnly : (prev.visibleOnly !== false);
  var skipFasteners = typeof args.skipFasteners === "boolean" ? args.skipFasteners : (prev.skipFasteners !== false);
  var skipMotorDetails = typeof args.skipMotorDetails === "boolean" ? args.skipMotorDetails : (prev.skipMotorDetails === true);
  var selectionOnly = typeof args.selectionOnly === "boolean" ? args.selectionOnly : false;
  var ensureMaterialView = typeof args.ensureMaterialView === "boolean" ? args.ensureMaterialView : (prev.ensureMaterialView !== false);
  var seedOffset = typeof args.seedOffset === "number" ? args.seedOffset : (prev.seedOffset || 0);

  var doc = await physcad.model.document();
  if (!doc || !doc.bodies || doc.bodies.length === 0) {
    throw new Error("Aucun corps present dans le document actif.");
  }

  var compMap = buildCompMap(doc);
  var selectedSet = null;
  if (selectionOnly) {
    var sel = await physcad.model.selection();
    selectedSet = collectSelectedBodyIds(sel, doc, compMap);
    if (Object.keys(selectedSet).length === 0) {
      throw new Error("Selection vide : selectionnez des corps ou composants dans PhysCAD.");
    }
  }

  // Nettoie les anciennes apparences DBot-CC: avant de recoloriser.
  await clearDbotAppearances();

  var groupOrder = [];
  var groupIndexMap = {};
  var tasks = [];

  for (var i = 0; i < doc.bodies.length; i++) {
    var body = doc.bodies[i];
    if (selectedSet && !selectedSet[body.id]) continue;
    if (visibleOnly && !isBodyVisible(body, compMap)) continue;
    var chain = getAncestors(body.component, compMap);
    if (skipFasteners && isFastener(body, chain)) continue;
    if (skipMotorDetails && isMotorDetail(body, chain)) continue;

    var gKey = "";
    var gLabel = "";
    var hex = "";

    if (mode === "family") {
      var fam = getFamilyKey(body, chain);
      gKey = "fam:" + fam;
      gLabel = FAMILY_LABELS[fam] || fam;
      hex = FAMILY_COLORS[fam] || FAMILY_COLORS.autres;
    } else if (mode === "folder") {
      var fk = getFolderKey(chain);
      gKey = fk.key;
      gLabel = fk.label;
    } else if (mode === "body") {
      gKey = "body:" + body.id;
      gLabel = body.name || body.id;
    } else {
      var ck = getComponentKey(body, chain);
      gKey = ck.key;
      gLabel = ck.label;
    }

    if (groupIndexMap[gKey] === undefined) {
      groupIndexMap[gKey] = groupOrder.length;
      groupOrder.push(gKey);
    }
    if (!hex) {
      hex = colorForIndex(groupIndexMap[gKey], seedOffset);
    }

    tasks.push({
      bodyId: body.id,
      color: hex,
      name: PREFIX + truncateLabel(gLabel, 48)
    });
  }

  if (tasks.length === 0) {
    throw new Error("Aucun corps a coloriser avec les filtres actifs.");
  }

  if (ensureMaterialView) {
    try {
      await physcad.commands.run("view.look", { look: "material" });
    } catch (eLook) {
      // Non bloquant si la vue refuse le changement.
    }
  }

  var coloredBodies = 0;
  var skippedNoMaterial = 0;
  var partial = false;

  // Regle de securite absolue : STRICTEMENT UN seul corps par appel appearance.edit
  // afin de ne jamais ecraser le materiau physique ni la masse d'un autre corps.
  for (var t = 0; t < tasks.length; t++) {
    if (Date.now() - startMs > MAX_RUNTIME_MS) {
      partial = true;
      break;
    }
    var item = tasks[t];
    try {
      await physcad.commands.run("appearance.edit", {
        bodies: [item.bodyId],
        color: item.color,
        name: item.name
      });
      coloredBodies++;
    } catch (err) {
      var msg = String(err && err.message ? err.message : err);
      if (msg.toLowerCase().indexOf("material") !== -1) {
        skippedNoMaterial++;
      } else {
        throw err;
      }
    }
  }

  var durationMs = Date.now() - startMs;
  var state = {
    active: true,
    mode: mode,
    seedOffset: seedOffset,
    visibleOnly: visibleOnly,
    skipFasteners: skipFasteners,
    skipMotorDetails: skipMotorDetails,
    selectionOnly: selectionOnly,
    ensureMaterialView: ensureMaterialView,
    groups: groupOrder.length,
    coloredBodies: coloredBodies,
    skippedNoMaterial: skippedNoMaterial,
    partial: partial,
    durationMs: durationMs
  };
  await physcad.storage.set(STORAGE_KEY, state);

  var toastText = coloredBodies + " corps / " + groupOrder.length + " groupes colorises (" + (durationMs / 1000).toFixed(1) + " s)";
  if (skippedNoMaterial > 0) {
    toastText = toastText + " — " + skippedNoMaterial + " sans materiau ignores";
  }
  if (partial) {
    toastText = "Arret securite (45 s) : " + toastText;
    await physcad.ui.toast(toastText, "info");
  } else {
    await physcad.ui.toast(toastText, "success");
  }
  return state;
}

physcad.commands.register({
  id: "open",
  title: "D-Bot Color Cycling",
  description: "Ouvre le panneau D-Bot Color Cycling.",
  run: function () {
    return physcad.ui.openPanel("panel");
  }
});

physcad.commands.register({
  id: "apply",
  title: "Coloriser",
  description: "Colorise les corps selon le mode (component, folder, body, family) sans modifier les materiaux ni les masses.",
  params: {
    type: "object",
    properties: {
      mode: { type: "string" },
      visibleOnly: { type: "boolean" },
      skipFasteners: { type: "boolean" },
      skipMotorDetails: { type: "boolean" },
      selectionOnly: { type: "boolean" },
      ensureMaterialView: { type: "boolean" },
      seedOffset: { type: "number" }
    },
    additionalProperties: false
  },
  run: function (args) {
    return runApply(args || {});
  }
});

physcad.commands.register({
  id: "cycle",
  title: "Autre palette",
  description: "Decale la palette de couleurs et reapplique la colorisation.",
  params: { type: "object", properties: {}, additionalProperties: false },
  run: async function () {
    var prev = await loadState();
    return runApply({
      mode: prev.mode || "component",
      visibleOnly: prev.visibleOnly !== false,
      skipFasteners: prev.skipFasteners !== false,
      skipMotorDetails: prev.skipMotorDetails === true,
      selectionOnly: prev.selectionOnly === true,
      ensureMaterialView: prev.ensureMaterialView !== false,
      seedOffset: (prev.seedOffset || 0) + 1
    });
  }
});

physcad.commands.register({
  id: "restore",
  title: "Restaurer l'origine",
  description: "Supprime toutes les apparences DBot-CC: pour retrouver les couleurs d'origine.",
  params: { type: "object", properties: {}, additionalProperties: false },
  run: async function () {
    var removed = await clearDbotAppearances();
    var prev = await loadState();
    prev.active = false;
    prev.coloredBodies = 0;
    prev.groups = 0;
    prev.partial = false;
    await physcad.storage.set(STORAGE_KEY, prev);
    var msg = removed > 0
      ? "Couleurs d'origine restaurees (" + removed + " apparences retirees)."
      : "Aucune apparence D-Bot Color Cycling active.";
    await physcad.ui.toast(msg, removed > 0 ? "success" : "info");
    return { removed: removed };
  }
});

physcad.commands.register({
  id: "status",
  title: "Statut Color Cycling",
  description: "Retourne l'etat sauvegarde et le nombre d'apparences DBot-CC: presentes.",
  params: { type: "object", properties: {}, additionalProperties: false },
  run: async function () {
    var st = await loadState();
    var ids = await listDbotAppearanceIds();
    return {
      active: ids.length > 0,
      dbotAppearances: ids.length,
      state: st
    };
  }
});

physcad.ui.addToolbarButton({
  command: "open",
  tip: "D-Bot Color Cycling"
});
