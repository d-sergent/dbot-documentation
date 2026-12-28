// Interface du panneau D-Bot Color Cycling (sandbox PhysCAD UI kit).
// Aucun gestionnaire inline dans panel.html.

var currentMode = "component";
var modeButtons = document.querySelectorAll(".mode-btn");
var visibleOnlyEl = document.getElementById("visibleOnly");
var skipFastenersEl = document.getElementById("skipFasteners");
var skipMotorDetailsEl = document.getElementById("skipMotorDetails");
var selectionOnlyEl = document.getElementById("selectionOnly");
var ensureMaterialViewEl = document.getElementById("ensureMaterialView");
var btnApply = document.getElementById("btnApply");
var btnCycle = document.getElementById("btnCycle");
var btnRestore = document.getElementById("btnRestore");
var statusBox = document.getElementById("statusBox");
var familyLegend = document.getElementById("familyLegend");

function setMode(mode) {
  currentMode = mode;
  for (var i = 0; i < modeButtons.length; i++) {
    var btn = modeButtons[i];
    if (btn.getAttribute("data-mode") === mode) {
      btn.classList.add("active");
    } else {
      btn.classList.remove("active");
    }
  }
  familyLegend.style.display = mode === "family" ? "grid" : "none";
}

function setBusy(busy, message) {
  btnApply.disabled = busy;
  btnCycle.disabled = busy;
  btnRestore.disabled = busy;
  if (message) statusBox.textContent = message;
}

function renderStatus(res) {
  if (!res) {
    statusBox.textContent = "Etat : pret.";
    return;
  }
  var count = typeof res.dbotAppearances === "number" ? res.dbotAppearances : 0;
  var st = res.state || {};
  if (count > 0) {
    var extra = st.partial ? " (partiel)" : "";
    statusBox.textContent = "Actif : " + count + " apparences D-Bot" + extra + " — mode " + (st.mode || currentMode);
  } else {
    statusBox.textContent = "Inactif : couleurs d'origine.";
  }
}

async function refreshStatus() {
  try {
    var res = await physcad.commands.run("status", {});
    if (res && res.state) {
      var st = res.state;
      if (st.mode) setMode(st.mode);
      if (typeof st.visibleOnly === "boolean") visibleOnlyEl.checked = st.visibleOnly;
      if (typeof st.skipFasteners === "boolean") skipFastenersEl.checked = st.skipFasteners;
      if (typeof st.skipMotorDetails === "boolean") skipMotorDetailsEl.checked = st.skipMotorDetails;
      if (typeof st.ensureMaterialView === "boolean") ensureMaterialViewEl.checked = st.ensureMaterialView;
    }
    renderStatus(res);
  } catch (e) {
    statusBox.textContent = "Etat indisponible : " + (e && e.message ? e.message : e);
  }
}

for (var i = 0; i < modeButtons.length; i++) {
  modeButtons[i].addEventListener("click", function () {
    setMode(this.getAttribute("data-mode"));
  });
}

btnApply.addEventListener("click", async function () {
  setBusy(true, "Colorisation en cours...");
  try {
    var res = await physcad.commands.run("apply", {
      mode: currentMode,
      visibleOnly: visibleOnlyEl.checked,
      skipFasteners: skipFastenersEl.checked,
      skipMotorDetails: skipMotorDetailsEl.checked,
      selectionOnly: selectionOnlyEl.checked,
      ensureMaterialView: ensureMaterialViewEl.checked
    });
    var note = res.partial ? " (limite 45 s atteinte)" : "";
    statusBox.textContent = "Actif : " + res.coloredBodies + " corps / " + res.groups + " groupes (" + (res.durationMs / 1000).toFixed(1) + " s)" + note;
  } catch (e) {
    var msg = e && e.message ? e.message : String(e);
    statusBox.textContent = "Erreur : " + msg;
    await physcad.ui.toast(msg, "error");
  } finally {
    setBusy(false);
  }
});

btnCycle.addEventListener("click", async function () {
  setBusy(true, "Changement de palette...");
  try {
    var res = await physcad.commands.run("cycle", {});
    statusBox.textContent = "Palette #" + res.seedOffset + " : " + res.coloredBodies + " corps / " + res.groups + " groupes";
  } catch (e) {
    var msg = e && e.message ? e.message : String(e);
    statusBox.textContent = "Erreur : " + msg;
    await physcad.ui.toast(msg, "error");
  } finally {
    setBusy(false);
  }
});

btnRestore.addEventListener("click", async function () {
  setBusy(true, "Restauration des couleurs d'origine...");
  try {
    var res = await physcad.commands.run("restore", {});
    statusBox.textContent = "Restaure : " + res.removed + " apparences retirees.";
  } catch (e) {
    var msg = e && e.message ? e.message : String(e);
    statusBox.textContent = "Erreur : " + msg;
    await physcad.ui.toast(msg, "error");
  } finally {
    setBusy(false);
  }
});

refreshStatus();
