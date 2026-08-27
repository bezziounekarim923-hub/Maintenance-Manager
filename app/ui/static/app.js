/* Maintenance Manager — interface locale (français) */
"use strict";

// --------------------------------------------------------------------------
// Utilitaires
// --------------------------------------------------------------------------
const $ = (sel, ctx = document) => ctx.querySelector(sel);
const $$ = (sel, ctx = document) => Array.from(ctx.querySelectorAll(sel));

let UTILISATEUR = null;
let CACHE = { machines: [], utilisateurs: [] };

function h(txt) {
  if (txt === null || txt === undefined) return "";
  return String(txt).replace(/[&<>"']/g, c => (
    { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function notifier(message, type = "") {
  const el = document.createElement("div");
  el.className = "notification " + type;
  el.textContent = (window.I18N ? I18N.t(message) : message);
  $("#zone-notification").appendChild(el);
  setTimeout(() => el.remove(), 4200);
}

async function api(url, options = {}) {
  const opts = Object.assign({ credentials: "same-origin" }, options);
  if (opts.json !== undefined) {
    opts.method = opts.method || "POST";
    opts.headers = Object.assign({ "Content-Type": "application/json" }, opts.headers || {});
    opts.body = JSON.stringify(opts.json);
    delete opts.json;
  }
  const rep = await fetch(url, opts);
  if (rep.status === 401) { deconnecter(true); throw new Error("Session expirée"); }
  if (!rep.ok) {
    let detail = "Erreur " + rep.status;
    try { const d = await rep.json(); detail = d.detail || detail; } catch (e) { }
    notifier(typeof detail === "string" ? detail : JSON.stringify(detail), "erreur");
    throw new Error(detail);
  }
  const type = rep.headers.get("content-type") || "";
  return type.includes("application/json") ? rep.json() : rep;
}

function jour(d) { return d.toISOString().slice(0, 10); }
function aujourdhui() { return jour(new Date()); }
function frDate(iso) {
  if (!iso) return "—";
  const s = String(iso).slice(0, 10).split("-");
  return s.length === 3 ? `${s[2]}/${s[1]}/${s[0]}` : iso;
}
function minutes(m) { return m ? (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`) : "—"; }

const ETATS_MACHINE = {
  en_service: ["🟢", "En service", "et-vert"], maintenance: ["🟡", "Maintenance", "et-jaune"],
  arret_planifie: ["🟠", "Arrêt planifié", "et-orange"], en_panne: ["🔴", "En panne", "et-rouge"],
  hors_service: ["⚫", "Hors service", "et-gris"],
};
const STATUTS_PLANNING = {
  planifiee: ["Planifiée", "et-bleu"], en_cours: ["En cours", "et-jaune"],
  realisee: ["Réalisée", "et-vert"], non_realisee: ["Non réalisée", "et-rouge"],
  reportee: ["Reportée", "et-orange"], annulee: ["Annulée", "et-gris"],
};
const RESULTATS = {
  conforme: ["✅ Conforme", "et-vert"], non_conforme: ["❌ Non conforme", "et-rouge"],
  conforme_observation: ["⚠️ Avec observation", "et-orange"],
  non_realisee: ["❌ Non réalisée", "et-gris"],
};

function etiquette(texte, classe) { return `<span class="etiquette ${classe}">${h(texte)}</span>`; }
function etiquetteMachine(etat) {
  const e = ETATS_MACHINE[etat] || ["", etat, "et-gris"];
  return etiquette(`${e[0]} ${e[1]}`, e[2]);
}
function etiquettePlanning(statut) {
  const e = STATUTS_PLANNING[statut] || [statut, "et-gris"];
  return etiquette(e[0], e[1]);
}
function libelleFrequence(t) {
  if (t.frequence_libelle) return t.frequence_libelle;
  if (t.frequence_type === "compteur" && t.frequence_valeur)
    return `Tous les ${t.frequence_valeur} ${t.frequence_unite || ""}`;
  if (t.frequence_type === "calendaire" && t.frequence_valeur)
    return `Tous les ${t.frequence_valeur} ${t.frequence_unite || ""}`;
  return t.frequence_texte || "Ponctuelle";
}

// --------------------------------------------------------------------------
// Modales
// --------------------------------------------------------------------------
function ouvrirModale(titre, contenuHtml, boutons = [], large = false) {
  const fond = document.createElement("div");
  fond.className = "fond-modale";
  fond.innerHTML = `<div class="modale ${large ? "large" : ""}">
      <h3>${h(titre)}</h3>
      <div class="corps-modale">${contenuHtml}</div>
      <div class="pied"></div></div>`;
  const pied = $(".pied", fond);
  (boutons.length ? boutons : [{ texte: "Fermer" }]).forEach(b => {
    if (!b.texte || !b.texte.trim()) return;
    const btn = document.createElement("button");
    btn.textContent = b.texte;
    if (b.classe) btn.className = b.classe;
    btn.onclick = async () => {
      if (b.action) { const r = await b.action(fond); if (r === false) return; }
      fond.remove();
    };
    pied.appendChild(btn);
  });
  fond.addEventListener("click", e => { if (e.target === fond) fond.remove(); });
  $("#zone-modale").appendChild(fond);
  if (window.I18N) I18N.traduire(fond);
  return fond;
}
function fermerModales() { $("#zone-modale").innerHTML = ""; }

function champ(label, nom, valeur = "", type = "text", options = null) {
  if (type === "select") {
    const opts = options.map(o => {
      const [v, t] = Array.isArray(o) ? o : [o, o];
      return `<option value="${h(v)}" ${String(valeur) === String(v) ? "selected" : ""}>${h(t)}</option>`;
    }).join("");
    return `<div><label>${h(label)}</label><select name="${nom}">${opts}</select></div>`;
  }
  if (type === "textarea")
    return `<div style="grid-column:1/-1"><label>${h(label)}</label>
      <textarea name="${nom}">${h(valeur)}</textarea></div>`;
  return `<div><label>${h(label)}</label>
    <input type="${type}" name="${nom}" value="${h(valeur === null ? "" : valeur)}"></div>`;
}
function donneesFormulaire(racine) {
  const d = {};
  $$("[name]", racine).forEach(el => {
    let v = el.type === "checkbox" ? el.checked : el.value;
    if (el.type === "number" && v !== "") v = parseFloat(v);
    if (v === "") v = null;
    d[el.name] = v;
  });
  return d;
}

// --------------------------------------------------------------------------
// Authentification
// --------------------------------------------------------------------------
$("#formulaire-connexion").addEventListener("submit", async e => {
  e.preventDefault();
  try {
    UTILISATEUR = await api("/api/connexion", {
      json: { identifiant: $("#identifiant").value, mot_de_passe: $("#mot_de_passe").value },
    });
    demarrer();
  } catch (err) { /* notification déjà affichée */ }
});

$("#bouton-deconnexion").onclick = () => deconnecter();
async function deconnecter(silencieux) {
  if (!silencieux) { try { await api("/api/deconnexion", { method: "POST" }); } catch (e) { } }
  UTILISATEUR = null;
  $("#application").style.display = "none";
  $("#ecran-connexion").style.display = "flex";
}

async function demarrer() {
  const roles = { administrateur: "Administrateur", responsable: "Responsable maintenance",
    intervenant: "Intervenant" };
  $("#info-utilisateur").innerHTML =
    `<b>${h(UTILISATEUR.nom)}</b> — ${h(roles[UTILISATEUR.role] || UTILISATEUR.role)}`;
  $("#ecran-connexion").style.display = "none";
  $("#application").style.display = "block";
  appliquerLangue();
  await rafraichirCache();
  appliquerDroits();
  const accueil = UTILISATEUR.role === "intervenant" ? "#/mon-espace" : "#/tableau-de-bord";
  if (!location.hash || location.hash === "#/") location.hash = accueil;
  const cloche = $("#bouton-notifications");
  if (cloche) cloche.onclick = ouvrirNotifications;
  rafraichirNotifications();
  if (TIMER_NOTIFICATIONS) clearInterval(TIMER_NOTIFICATIONS);
  TIMER_NOTIFICATIONS = setInterval(rafraichirNotifications, 30000);
  router();
}

function appliquerDroits() {
  const technicien = UTILISATEUR.role === "intervenant";
  // §23/§51 : le technicien dispose d'une interface volontairement simple
  const menuTechnicien = ["#/mon-espace", "#/mes-interventions", "#/mon-planning",
    "#/mes-anomalies", "#/mon-historique"];
  const cacher = [];
  if (technicien)
    cacher.push("#/tableau-de-bord", "#/aujourdhui", "#/planning", "#/alertes", "#/machines",
      "#/manuels", "#/taches", "#/rapports", "#/utilisateurs", "#/parametres", "#/arrets",
      "#/ordres-travail", "#/charge", "#/plan-annuel", "#/kpi", "#/interventions",
      "#/anomalies", "#/historique", "#/audit");
  else cacher.push(...menuTechnicien);
  if (UTILISATEUR.role === "responsable") cacher.push("#/utilisateurs");
  $$("nav.menu a").forEach(a => {
    a.style.display = cacher.includes(a.getAttribute("href")) ? "none" : "flex";
  });
  $$("nav.menu .groupe").forEach(g => {
    g.style.display = (g.classList.contains("menu-technicien") === technicien) ? "block" : "none";
  });
  // Les groupes du bureau des méthodes n'ont pas la classe : on les masque pour le technicien
  if (technicien) {
    $$("nav.menu .groupe").forEach(g => {
      if (!g.classList.contains("menu-technicien")) g.style.display = "none";
    });
  }
}

async function rafraichirCache() {
  try {
    CACHE.machines = await api("/api/machines");
  } catch (e) { }
  try {
    // Le technicien n'a pas accès à la liste du personnel (§45)
    if (UTILISATEUR && UTILISATEUR.role !== "intervenant")
      CACHE.utilisateurs = await api("/api/utilisateurs");
  } catch (e) { }
}
const listeMachines = () => CACHE.machines.map(m => [m.id, m.nom]);
const listeIntervenants = () => [["", "— non affecté —"]]
  .concat(CACHE.utilisateurs.filter(u => u.actif).map(u => [u.id, u.nom]));

// --------------------------------------------------------------------------
// Langue de l'interface
// --------------------------------------------------------------------------
function remplirSelecteursLangue() {
  const options = Object.entries(I18N.LANGUES)
    .map(([code, l]) => `<option value="${code}">${l.drapeau} ${l.nom}</option>`).join("");
  ["#selecteur-langue", "#langue-connexion"].forEach(sel => {
    const el = $(sel);
    if (!el) return;
    el.innerHTML = options;
    el.value = I18N.langue();
    el.onchange = () => changerLangue(el.value);
  });
}

function changerLangue(code) {
  I18N.definir(code);
  location.reload();   // rechargement pour appliquer la langue à tout l'écran
}

function appliquerLangue() {
  I18N.definir(I18N.langue());
  I18N.traduire(document.body);
}

// --------------------------------------------------------------------------
// Routeur
// --------------------------------------------------------------------------
const ROUTES = {
  "/tableau-de-bord": pageTableauDeBord,
  "/aujourdhui": pageAujourdhui,
  "/planning": pagePlanning,
  "/alertes": pageAlertes,
  "/machines": pageMachines,
  "/manuels": pageManuels,
  "/taches": pageTaches,
  "/interventions": pageInterventions,
  "/anomalies": pageAnomalies,
  "/historique": pageHistorique,
  "/rapports": pageRapports,
  "/utilisateurs": pageUtilisateurs,
  "/parametres": pageParametres,
  "/recherche": pageRecherche,
  "/arrets": pageArrets,
  "/ordres-travail": pageOrdresTravail,
  "/charge": pageCharge,
  "/plan-annuel": pagePlanAnnuel,
  "/kpi": pageKPI,
  "/mon-espace": pageMonEspace,
  "/mes-interventions": pageMesInterventions,
  "/mon-planning": pageMonPlanning,
  "/mes-anomalies": pageMesAnomalies,
  "/mon-historique": pageMonHistorique,
  "/audit": pageAudit,
};

window.addEventListener("hashchange", router);
function router() {
  if (!UTILISATEUR) return;
  const brut = location.hash.replace(/^#/, "") || "/tableau-de-bord";
  const [chemin, requete] = brut.split("?");
  const params = new URLSearchParams(requete || "");
  $$("nav.menu a").forEach(a =>
    a.classList.toggle("actif", a.getAttribute("href") === "#" + chemin));
  const defaut = UTILISATEUR.role === "intervenant" ? pageMonEspace : pageTableauDeBord;
  const page = ROUTES[chemin] || defaut;
  $("#page").innerHTML = '<div class="chargement">Chargement…</div>';
  Promise.resolve(page(params))
    .then(() => { if (window.I18N) I18N.traduire($("#page")); })
    .catch(err => {
      $("#page").innerHTML = `<div class="carte"><b>Erreur :</b> ${h(err.message)}</div>`;
    });
}

// --------------------------------------------------------------------------
// Tableau de bord
// --------------------------------------------------------------------------
async function pageTableauDeBord() {
  const d = await api("/api/tableau-de-bord");
  const etape = await api("/api/prochaine-etape").catch(() => null);
  const i = d.indicateurs;
  const bandeauEtape = etape ? `
    <div class="assistant-etape">
      <div class="numero">${etape.numero || "✓"}</div>
      <div class="texte">
        <div class="titre">Que dois-je faire maintenant ? — ${h(etape.titre)}</div>
        <div class="explication">${h(etape.explication)}</div>
      </div>
      <button class="principal" onclick="location.hash='${etape.lien}'">${h(etape.bouton)}</button>
    </div>` : "";
  const carte = (classe, valeur, libelle, lien) => `
    <div class="indicateur ${classe} ${lien ? "cliquable" : ""}"
         ${lien ? `onclick="location.hash='${lien}'"` : ""}>
      <div class="valeur">${valeur}</div><div class="libelle">${libelle}</div></div>`;
  $("#page").innerHTML = `
    <h2 class="titre-page">Tableau de bord maintenance</h2>
    <p class="description">Vue d'ensemble au ${frDate(aujourdhui())}</p>
    ${bandeauEtape}
    <div class="grille k4" style="margin-bottom:16px">
      ${carte("rouge", i.en_retard, "🔴 En retard", "/aujourdhui")}
      ${carte("orange", i.aujourdhui, "🟠 Aujourd'hui", "/aujourdhui")}
      ${carte("jaune", i.cette_semaine, "🟡 Cette semaine", "/planning")}
      ${carte("vert", i.realisees, "✅ Réalisées", "/historique")}
      ${carte("rouge", i.anomalies_ouvertes, "⚠️ Anomalies ouvertes", "/anomalies")}
      ${carte("bleu", i.taches_a_valider, "🧾 Tâches à valider", "/taches?statut=proposee")}
      ${carte("vert", i.machines_en_service, "Machines en service", "/machines")}
      ${carte("jaune", i.machines_en_maintenance, "Machines en maintenance", "/machines")}
    </div>
    <div class="barre-actions">
      <button class="principal" onclick="location.hash='/aujourdhui'">🔔 Maintenance du jour</button>
      <button onclick="location.hash='/manuels'">📚 Importer & analyser un manuel</button>
      <button onclick="modaleUrgence()">🔴 Intervention urgente</button>
      <button onclick="imprimerSemaine()">🖨️ Imprimer les checklists de la semaine</button>
    </div>
    <div class="grille k2">
      <div class="carte"><h3>Maintenances du jour (${d.aujourdhui.length})</h3>
        ${tableauOccurrences(d.aujourdhui)}</div>
      <div class="carte"><h3>En retard (${d.retard.length})</h3>
        ${tableauOccurrences(d.retard)}</div>
    </div>
    <div class="carte"><h3>Alertes</h3>
      ${d.alertes.length ? d.alertes.map(a => `<div class="alerte-ligne">
          <span class="icone">${a.icone}</span>
          <span style="flex:1">${h(a.message)}</span>
          <span class="mini">${h(a.machine || "")} ${a.tache ? "— " + h(a.tache) : ""}</span>
        </div>`).join("") : '<div class="vide">Aucune alerte active 👍</div>'}
    </div>`;
}

function tableauOccurrences(liste) {
  if (!liste.length) return '<div class="vide">Aucune maintenance</div>';
  return `<div class="tableau-boite"><table><thead><tr>
      <th>Heure</th><th>N°</th><th>Machine</th><th>Tâche</th><th>Intervenant</th><th></th>
    </tr></thead><tbody>${liste.map(o => `<tr>
      <td>${h(o.heure_prevue || "")}</td><td>${h(o.numero_fiche || "")}</td>
      <td>${h(o.machine_nom)}</td><td>${h(o.tache_nom)}</td>
      <td>${h(o.intervenant_nom || "—")}</td>
      <td style="white-space:nowrap">
        <button class="petit principal" onclick="demarrerIntervention(${o.id})">▶ Réaliser</button>
        <button class="petit" onclick="window.open('/api/export/checklist/${o.tache_id}?planning_id=${o.id}')">🖨️</button>
      </td></tr>`).join("")}</tbody></table></div>`;
}

async function imprimerSemaine() {
  const debut = aujourdhui();
  const d = new Date(); d.setDate(d.getDate() + 7);
  window.open(`/api/export/checklists?debut=${debut}&fin=${jour(d)}`);
}

// --------------------------------------------------------------------------
// Maintenance du jour
// --------------------------------------------------------------------------
async function pageAujourdhui() {
  const j = aujourdhui();
  const [dujour, retard, encours] = await Promise.all([
    api(`/api/planning?debut=${j}&fin=${j}`),
    api(`/api/planning?fin=${j}&statut=planifiee`).then(l => l.filter(o => o.date_prevue < j)),
    api(`/api/planning?statut=en_cours`),
  ]);
  $("#page").innerHTML = `
    <h2 class="titre-page">Maintenance du jour</h2>
    <p class="description">${frDate(j)} — interventions à réaliser</p>
    <div class="barre-actions">
      <button onclick="window.open('/api/export/checklists?debut=${j}&fin=${j}')">🖨️ Imprimer les checklists du jour</button>
      <button onclick="modaleUrgence()">🔴 Intervention urgente</button>
    </div>
    <div class="carte"><h3>🔴 En retard (${retard.length})</h3>${tableauOccurrences(retard)}</div>
    <div class="carte"><h3>🟠 Aujourd'hui (${dujour.length})</h3>${tableauOccurrences(dujour)}</div>
    <div class="carte"><h3>🟡 En cours (${encours.length})</h3>${tableauOccurrences(encours)}</div>`;
}

// --------------------------------------------------------------------------
// Planning / calendrier
// --------------------------------------------------------------------------
let VUE_CAL = { mois: new Date().getMonth(), annee: new Date().getFullYear(), mode: "mois" };

async function pagePlanning() {
  const debutMois = new Date(VUE_CAL.annee, VUE_CAL.mois, 1);
  const finMois = new Date(VUE_CAL.annee, VUE_CAL.mois + 1, 0);
  let debut = jour(debutMois), fin = jour(finMois);
  if (VUE_CAL.mode === "annee") { debut = `${VUE_CAL.annee}-01-01`; fin = `${VUE_CAL.annee}-12-31`; }
  const occurrences = await api(`/api/planning?debut=${debut}&fin=${fin}`);
  const mois = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août",
    "Septembre", "Octobre", "Novembre", "Décembre"];
  $("#page").innerHTML = `
    <h2 class="titre-page">Calendrier de maintenance</h2>
    <p class="description">Vue ${VUE_CAL.mode === "annee" ? "annuelle" : "mensuelle"} des interventions planifiées</p>
    <div class="barre-actions">
      <button onclick="changerMois(-1)">◀</button>
      <b style="min-width:180px;text-align:center">${VUE_CAL.mode === "annee" ? VUE_CAL.annee : mois[VUE_CAL.mois] + " " + VUE_CAL.annee}</b>
      <button onclick="changerMois(1)">▶</button>
      <button onclick="VUE_CAL.mode='mois';router()">Mois</button>
      <button onclick="VUE_CAL.mode='annee';router()">Année</button>
      <button onclick="VUE_CAL.mode='liste';router()">Liste</button>
      <span style="flex:1"></span>
      <button class="principal" onclick="genererPlanning()">⚙️ Générer le planning</button>
      <button onclick="window.open('/api/export/planning?debut=${debut}&fin=${fin}')">📄 Exporter PDF</button>
      <button onclick="window.open('/api/export/checklists?debut=${debut}&fin=${fin}')">🖨️ Checklists</button>
    </div>
    <div id="zone-calendrier"></div>`;
  if (VUE_CAL.mode === "liste") { $("#zone-calendrier").innerHTML = listePlanning(occurrences); }
  else if (VUE_CAL.mode === "annee") { $("#zone-calendrier").innerHTML = calendrierAnnee(occurrences); }
  else { $("#zone-calendrier").innerHTML = calendrierMois(occurrences, debutMois); }
}

function changerMois(delta) {
  if (VUE_CAL.mode === "annee") { VUE_CAL.annee += delta; }
  else {
    VUE_CAL.mois += delta;
    if (VUE_CAL.mois < 0) { VUE_CAL.mois = 11; VUE_CAL.annee--; }
    if (VUE_CAL.mois > 11) { VUE_CAL.mois = 0; VUE_CAL.annee++; }
  }
  router();
}

function calendrierMois(occurrences, debutMois) {
  const parJour = {};
  occurrences.forEach(o => (parJour[o.date_prevue] = parJour[o.date_prevue] || []).push(o));
  const jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"];
  const premier = (debutMois.getDay() + 6) % 7;
  const nbJours = new Date(VUE_CAL.annee, VUE_CAL.mois + 1, 0).getDate();
  let cases = "";
  for (let i = 0; i < premier; i++) cases += '<div class="jour-cal hors"></div>';
  for (let d = 1; d <= nbJours; d++) {
    const iso = `${VUE_CAL.annee}-${String(VUE_CAL.mois + 1).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
    const liste = parJour[iso] || [];
    cases += `<div class="jour-cal ${iso === aujourdhui() ? "today" : ""}">
      <div class="num">${d}</div>
      ${liste.slice(0, 4).map(o => `<div class="occ ${o.statut === "realisee" ? "realisee"
        : (iso < aujourdhui() && o.statut === "planifiee" ? "retard" : "")}"
        onclick="detailOccurrence(${o.id})" title="${h(o.machine_nom + " — " + o.tache_nom)}">
        ${h(o.heure_prevue || "")} N°${h(o.numero_fiche || o.tache_id)} ${h(o.tache_nom)}</div>`).join("")}
      ${liste.length > 4 ? `<div class="mini">+${liste.length - 4} autre(s)</div>` : ""}
    </div>`;
  }
  return `<div class="entete-cal">${jours.map(j => `<div>${j}</div>`).join("")}</div>
    <div class="calendrier">${cases}</div>`;
}

function calendrierAnnee(occurrences) {
  const parMois = {};
  occurrences.forEach(o => {
    const m = o.date_prevue.slice(0, 7);
    (parMois[m] = parMois[m] || []).push(o);
  });
  const noms = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août",
    "Septembre", "Octobre", "Novembre", "Décembre"];
  return `<div class="grille k3">${noms.map((nom, idx) => {
    const cle = `${VUE_CAL.annee}-${String(idx + 1).padStart(2, "0")}`;
    const liste = parMois[cle] || [];
    return `<div class="carte"><h3>${nom} — ${liste.length} intervention(s)</h3>
      ${liste.slice(0, 8).map(o => `<div class="alerte-ligne" onclick="detailOccurrence(${o.id})"
        style="cursor:pointer"><span class="mini">${frDate(o.date_prevue)}</span>
        <span style="flex:1">${h(o.tache_nom)}</span>${etiquettePlanning(o.statut)}</div>`).join("")
      || '<div class="vide">—</div>'}</div>`;
  }).join("")}</div>`;
}

function listePlanning(occurrences) {
  if (!occurrences.length) return '<div class="carte vide">Aucune intervention planifiée</div>';
  return `<div class="tableau-boite"><table><thead><tr>
    <th>Date</th><th>Heure</th><th>N°</th><th>Machine</th><th>Tâche</th><th>Intervenant</th>
    <th>Statut</th><th>Actions</th></tr></thead><tbody>
    ${occurrences.map(o => `<tr>
      <td>${frDate(o.date_prevue)}</td><td>${h(o.heure_prevue || "")}</td>
      <td>${h(o.numero_fiche || "")}</td><td>${h(o.machine_nom)}</td><td>${h(o.tache_nom)}</td>
      <td>${h(o.intervenant_nom || "—")}</td><td>${etiquettePlanning(o.statut)}</td>
      <td style="white-space:nowrap">
        <button class="petit" onclick="modaleAffectation(${o.id})">👤 Affecter</button>
        <button class="petit principal" onclick="demarrerIntervention(${o.id})">▶ Réaliser</button>
        <button class="petit" onclick="window.open('/api/export/checklist/${o.tache_id}?planning_id=${o.id}')">🖨️</button>
      </td></tr>`).join("")}</tbody></table></div>`;
}

async function genererPlanning() {
  const r = await api("/api/planning/generer", { json: {} });
  notifier(`${r.planifiees} occurrence(s) planifiée(s)`, "succes");
  router();
}

async function detailOccurrence(id) {
  const occ = (await api(`/api/planning?debut=1900-01-01`)).find(o => o.id === id);
  if (!occ) return;
  const tache = await api(`/api/taches/${occ.tache_id}`);
  ouvrirModale(`Maintenance N° ${tache.numero_fiche || tache.id} — ${tache.nom}`,
    ficheTacheHtml(tache, occ), [
      { texte: "🖨️ Checklist PDF", action: () => { window.open(`/api/export/checklist/${tache.id}?planning_id=${occ.id}`); return false; } },
      { texte: "👤 Affecter", action: () => { modaleAffectation(occ.id); } },
      { texte: "▶ Réaliser", classe: "principal", action: () => { demarrerIntervention(occ.id); } },
      { texte: "Fermer" },
    ], true);
}

function ficheTacheHtml(t, occ) {
  const source = t.manuel_nom
    ? `<p class="mini">📖 Source : <b>${h(t.manuel_nom)}</b>${t.page_source ? ` — page ${t.page_source}` : ""}
       ${t.numero_fiche ? ` — fiche N° ${h(t.numero_fiche)}` : ""}
       ${t.manuel_id ? `<button class="petit" onclick="voirManuel(${t.manuel_id}, ${t.page_source || 1})">📖 Voir dans le manuel</button>` : ""}</p>`
    : "";
  return `${t.consigne_securite ? `<div class="encadre-securite"><b>⚠️ Consigne de sécurité</b>
      <div>${h(t.consigne_securite)}</div></div>` : ""}
    <div class="tableau-boite"><table><tbody>
      <tr><th>Machine</th><td>${h(t.machine_nom || "")}</td><th>Type</th><td>${h(t.type_maintenance || "—")}</td></tr>
      <tr><th>Fréquence</th><td>${h(libelleFrequence(t))}</td><th>Durée prévue</th><td>${minutes(t.duree_prevue)}</td></tr>
      <tr><th>État machine requis</th><td>${h(t.etat_machine_requis || "selon manuel")}</td>
          <th>Personnel</th><td>${h(t.personnel || "selon manuel")}</td></tr>
      <tr><th>Matériel</th><td>${h(t.materiel || "selon manuel")}</td>
          <th>EPI</th><td>${h(t.epi || "selon manuel")}</td></tr>
      ${occ ? `<tr><th>Date prévue</th><td>${frDate(occ.date_prevue)} ${h(occ.heure_prevue || "")}</td>
        <th>Intervenant</th><td>${h(occ.intervenant_nom || "—")}</td></tr>` : ""}
    </tbody></table></div>
    ${source}
    <h4>Instructions / procédure</h4>
    <div class="carte mono" style="white-space:pre-wrap">${h(t.instructions || "—")}</div>
    <h4>Checklist générée</h4>
    <div class="carte">${(t.checklist || t.etapes || []).map((c, i) =>
      `<div>☐ ${i + 1}. ${h(c.description)}${c.mesure_nom ? ` <span class="mini">(mesure ${h(c.mesure_nom)}
        ${c.mesure_min ?? ""}${c.mesure_max ? "–" + c.mesure_max : ""} ${h(c.mesure_unite || "")}
        ${c.mesure_limite ? ", limite " + c.mesure_limite : ""})</span>` : ""}</div>`).join("")
      || "—"}</div>`;
}

function voirManuel(manuelId, page) {
  window.open(`/api/manuels/${manuelId}/fichier#page=${page || 1}`, "_blank");
}

async function modaleAffectation(planningId) {
  const occ = (await api("/api/planning?debut=1900-01-01")).find(o => o.id === planningId);
  const fond = ouvrirModale("Affectation de l'intervention", `
    <p class="mini">${h(occ.machine_nom)} — ${h(occ.tache_nom)}</p>
    <div class="ligne-champs">
      ${champ("Intervenant", "intervenant_id", occ.intervenant_id || "", "select", listeIntervenants())}
      ${champ("Date prévue", "date_prevue", occ.date_prevue, "date")}
      ${champ("Heure prévue", "heure_prevue", occ.heure_prevue || "08:00", "time")}
    </div>`, [
    { texte: "Annuler" },
    { texte: "Enregistrer", classe: "principal", action: async f => {
      const d = donneesFormulaire(f);
      await api(`/api/planning/${planningId}/affecter`, { json: {
        intervenant_id: d.intervenant_id ? parseInt(d.intervenant_id) : null,
        date_prevue: d.date_prevue, heure_prevue: d.heure_prevue } });
      notifier("Intervention affectée", "succes");
      fermerModales(); router();
    } },
  ]);
  return fond;
}

async function modaleUrgence() {
  ouvrirModale("🔴 Intervention urgente / corrective", `
    <div class="ligne-champs">
      ${champ("Machine", "machine_id", "", "select", listeMachines())}
      ${champ("Type", "categorie", "urgente", "select", [["urgente", "Urgente"], ["corrective", "Corrective (panne)"]])}
      ${champ("Titre / panne", "titre", "", "text")}
      ${champ("Priorité", "priorite", "critique", "select",
        [["critique", "Critique"], ["haute", "Haute"], ["moyenne", "Moyenne"],
         ["faible", "Faible"]])}
      ${champ("Intervenant", "intervenant_id", "", "select", listeIntervenants())}
      ${champ("Date d'intervention", "date_prevue", aujourdhui(), "date")}
      ${champ("Description / diagnostic (une étape par ligne)", "description", "", "textarea")}
    </div>`, [
    { texte: "Annuler" },
    { texte: "Créer l'intervention", classe: "principal danger", action: async f => {
      const d = donneesFormulaire(f);
      if (!d.machine_id) { notifier("Sélectionnez une machine", "erreur"); return false; }
      await api("/api/planning/urgente", { json: {
        machine_id: parseInt(d.machine_id), titre: d.titre || "Intervention urgente",
        description: d.description || "", priorite: d.priorite, categorie: d.categorie,
        intervenant_id: d.intervenant_id ? parseInt(d.intervenant_id) : null,
        date_prevue: d.date_prevue } });
      notifier("Intervention urgente créée", "succes");
      location.hash = "/aujourdhui"; router();
    } },
  ]);
}

// --------------------------------------------------------------------------
// Alertes
// --------------------------------------------------------------------------
async function pageAlertes() {
  const alertes = await api("/api/alertes");
  const groupe = (titre, filtre) => {
    const liste = alertes.filter(filtre);
    return `<div class="carte"><h3>${titre} (${liste.length})</h3>
      ${liste.length ? liste.map(a => `<div class="alerte-ligne">
        <span class="icone">${a.icone}</span><span style="flex:1">${h(a.message)}</span>
        <span class="mini">${h(a.machine || "")}${a.tache ? " — " + h(a.tache) : ""}
        ${a.date_prevue ? " — " + frDate(a.date_prevue) : ""}</span>
        ${a.planning_id ? `<button class="petit principal"
          onclick="demarrerIntervention(${a.planning_id})">▶ Réaliser</button>` : ""}
      </div>`).join("") : '<div class="vide">Aucune alerte</div>'}</div>`;
  };
  $("#page").innerHTML = `
    <h2 class="titre-page">Alertes</h2>
    <p class="description">Échéances calendaires, seuils de compteurs et anomalies non résolues</p>
    ${groupe("📅 Alertes calendrier", a => a.type === "calendrier")}
    ${groupe("🔢 Alertes compteur", a => a.type === "compteur")}
    ${groupe("⚠️ Alertes anomalies", a => a.type === "anomalie")}`;
}

// --------------------------------------------------------------------------
// Machines
// --------------------------------------------------------------------------
async function pageMachines() {
  const machines = await api("/api/machines");
  CACHE.machines = machines;
  $("#page").innerHTML = `
    <h2 class="titre-page">Machines</h2>
    <p class="description">Parc machines, compteurs et documentation associée</p>
    <div class="barre-actions"><button class="principal" onclick="modaleMachine()">➕ Nouvelle machine</button></div>
    <div class="grille k3">${machines.map(m => `
      <div class="carte">
        <div style="display:flex;justify-content:space-between;align-items:flex-start">
          <div><h3 style="margin-bottom:2px">${h(m.nom)}</h3>
            <div class="mini">${h(m.marque || "")} ${h(m.modele || "")} ${m.reference ? "— " + h(m.reference) : ""}</div>
          </div>${etiquetteMachine(m.etat)}</div>
        <p class="mini">${h(m.site || "")} ${m.atelier ? "— " + h(m.atelier) : ""}
           ${m.ligne_production ? "— " + h(m.ligne_production) : ""}</p>
        <p>🧾 ${m.nb_taches} tâche(s) · 📚 ${m.nb_manuels} manuel(s) ·
           ⚠️ ${m.nb_anomalies} anomalie(s)</p>
        ${m.compteurs.length ? `<div class="mini">${m.compteurs.map(c =>
          `${h(c.nom)} : <b>${c.valeur_actuelle}</b> ${h(c.unite)}
           <button class="petit" onclick="modaleReleve(${c.id}, '${h(c.nom)}', ${c.valeur_actuelle})">✏️</button>`)
          .join(" · ")}</div>` : '<div class="mini">Aucun compteur</div>'}
        <div class="barre-actions" style="margin-top:12px">
          <button class="petit" onclick="modaleMachine(${m.id})">✏️ Modifier</button>
          <button class="petit" onclick="modaleCompteur(${m.id})">🔢 Compteur</button>
          <button class="petit" onclick="location.hash='/taches?machine_id=${m.id}'">🧾 Tâches</button>
          <button class="petit" onclick="location.hash='/manuels?machine_id=${m.id}'">📚 Manuels</button>
          <button class="petit" onclick="window.open('/api/export/machine/${m.id}')">📄 Fiche PDF</button>
        </div>
      </div>`).join("") || '<div class="carte vide">Aucune machine enregistrée</div>'}</div>`;
}

async function modaleMachine(id) {
  const m = id ? await api(`/api/machines/${id}`) : {};
  ouvrirModale(id ? "Modifier la machine" : "Nouvelle machine", `
    <div class="ligne-champs">
      ${champ("Nom de la machine *", "nom", m.nom || "")}
      ${champ("Code machine", "code", m.code || "")}
      ${champ("Désignation", "designation", m.designation || "")}
      ${champ("Référence", "reference", m.reference || "")}
      ${champ("Fabricant", "fabricant", m.fabricant || "")}
      ${champ("Marque", "marque", m.marque || "")}
      ${champ("Modèle", "modele", m.modele || "")}
      ${champ("Numéro de série", "numero_serie", m.numero_serie || "")}
      ${champ("Numéro interne", "numero_interne", m.numero_interne || "")}
      ${champ("Site", "site", m.site || "")}
      ${champ("Atelier", "atelier", m.atelier || "")}
      ${champ("Ligne de production", "ligne_production", m.ligne_production || "")}
      ${champ("Localisation précise", "localisation", m.localisation || "")}
      ${champ("Criticité", "criticite", m.criticite || "moyenne", "select",
        Object.entries(CRITICITES).map(([k, v]) => [k, v[0] + " " + v[1]]))}
      ${champ("Date de mise en service", "date_mise_en_service", m.date_mise_en_service || "", "date")}
      ${champ("État", "etat", m.etat || "en_service", "select", Object.entries(ETATS_MACHINE)
        .map(([k, v]) => [k, v[0] + " " + v[1]]))}
      ${champ("Commentaire", "commentaire", m.commentaire || "", "textarea")}
    </div>`, [
    { texte: "Annuler" },
    id ? { texte: "🗑️ Supprimer", classe: "danger", action: async () => {
      if (!confirm("Supprimer cette machine et toutes ses données ?")) return false;
      await api(`/api/machines/${id}`, { method: "DELETE" });
      notifier("Machine supprimée"); await rafraichirCache(); router();
    } } : { texte: " ", classe: "cache" },
    { texte: "Enregistrer", classe: "principal", action: async f => {
      const d = donneesFormulaire(f);
      if (!d.nom) { notifier("Le nom est obligatoire", "erreur"); return false; }
      if (id) await api(`/api/machines/${id}`, { method: "PUT", json: d });
      else await api("/api/machines", { json: d });
      notifier("Machine enregistrée", "succes");
      await rafraichirCache(); router();
    } },
  ]);
}

function modaleCompteur(machineId) {
  ouvrirModale("Nouveau compteur machine", `
    <div class="ligne-champs">
      ${champ("Nom du compteur", "nom", "Heures de fonctionnement")}
      ${champ("Unité", "unite", "h", "select",
        [["h", "Heures (h)"], ["m", "Mètres produits (m)"], ["cycles", "Cycles"],
         ["coupes", "Coupes"], ["autre", "Autre"]])}
      ${champ("Valeur actuelle", "valeur_actuelle", 0, "number")}
    </div>`, [
    { texte: "Annuler" },
    { texte: "Créer", classe: "principal", action: async f => {
      await api(`/api/machines/${machineId}/compteurs`, { json: donneesFormulaire(f) });
      notifier("Compteur créé", "succes"); await rafraichirCache(); router();
    } },
  ]);
}

function modaleReleve(compteurId, nom, valeur) {
  ouvrirModale(`Relevé — ${nom}`, `
    <div class="ligne-champs">${champ("Valeur actuelle du compteur", "valeur", valeur, "number")}</div>
    <p class="mini">Le logiciel recalcule automatiquement les prochaines échéances liées à ce compteur.</p>`, [
    { texte: "Annuler" },
    { texte: "Enregistrer", classe: "principal", action: async f => {
      const r = await api(`/api/compteurs/${compteurId}/releve`, { json: donneesFormulaire(f) });
      notifier("Relevé enregistré", "succes");
      (r.alertes || []).forEach(a => notifier(a.icone + " " + a.message));
      await rafraichirCache(); router();
    } },
  ]);
}

// --------------------------------------------------------------------------
// Manuels + analyse
// --------------------------------------------------------------------------
async function pageManuels(params) {
  const machineId = params && params.get("machine_id");
  const manuels = await api("/api/manuels" + (machineId ? `?machine_id=${machineId}` : ""));
  $("#page").innerHTML = `
    <h2 class="titre-page">Bibliothèque des manuels</h2>
    <p class="description">Importez le manuel d'une machine, puis lancez l'analyse automatique
      pour en extraire les opérations de maintenance.</p>
    <div class="barre-actions">
      <button class="principal" onclick="modaleImportManuel()">📥 Importer un manuel PDF</button>
    </div>
    <div class="tableau-boite"><table><thead><tr>
      <th>Manuel</th><th>Machine</th><th>Fabricant</th><th>Version</th><th>Pages</th>
      <th>Tâches</th><th>Import</th><th>Actions</th></tr></thead><tbody>
      ${manuels.map(m => `<tr>
        <td><b>${h(m.nom)}</b><div class="mini">${h(m.numero_document || "")} ${h(m.langue || "")}</div></td>
        <td>${h(m.machine_nom || "—")}</td><td>${h(m.fabricant || "—")}</td>
        <td>${h(m.version || "")} ${m.actif ? etiquette("Active", "et-vert") : etiquette("Archivée", "et-gris")}</td>
        <td>${m.nb_pages || "?"}</td><td>${m.nb_taches}</td>
        <td class="mini">${frDate(m.date_import)}<br>${h(m.importe_par_nom || "")}</td>
        <td style="white-space:nowrap">
          <button class="petit" onclick="voirManuel(${m.id},1)">📖 Ouvrir</button>
          <button class="petit principal" onclick="analyserManuel(${m.id})">🔍 Analyser</button>
          ${m.actif ? "" : `<button class="petit" onclick="activerManuel(${m.id})">✅ Activer V</button>`}
          <button class="petit danger" onclick="supprimerManuel(${m.id})">🗑️</button>
        </td></tr>`).join("") ||
        '<tr><td colspan="8" class="vide">Aucun manuel importé</td></tr>'}
    </tbody></table></div>`;
}

function modaleImportManuel() {
  ouvrirModale("Importer un manuel de maintenance (PDF)", `
    <div class="ligne-champs">
      <div style="grid-column:1/-1"><label>Fichier PDF *</label>
        <input type="file" name="fichier" accept="application/pdf"></div>
      ${champ("Machine concernée", "machine_id", "", "select",
        [["", "— aucune —"]].concat(listeMachines()))}
      ${champ("Nom du manuel", "nom", "")}
      ${champ("Fabricant", "fabricant", "")}
      ${champ("Version", "version", "V1")}
      ${champ("Date du document", "date_document", "", "date")}
      ${champ("Numéro du document", "numero_document", "")}
      ${champ("Langue", "langue", "fr", "select", [["fr", "Français"], ["en", "Anglais"],
        ["it", "Italien"], ["de", "Allemand"], ["es", "Espagnol"]])}
    </div>
    <p class="mini">Le fichier original est conservé dans la bibliothèque : chaque tâche extraite
      restera reliée à sa page source.</p>`, [
    { texte: "Annuler" },
    { texte: "Importer", classe: "principal", action: async f => {
      const input = $("[name=fichier]", f);
      if (!input.files.length) { notifier("Sélectionnez un fichier PDF", "erreur"); return false; }
      const donnees = new FormData();
      donnees.append("fichier", input.files[0]);
      $$("[name]", f).forEach(el => {
        if (el.name !== "fichier" && el.value) donnees.append(el.name, el.value);
      });
      const r = await api("/api/manuels", { method: "POST", body: donnees });
      notifier("Manuel importé", "succes");
      fermerModales();
      await pageManuels(new URLSearchParams());
      if (confirm("Lancer l'analyse automatique du manuel maintenant ?")) analyserManuel(r.id);
    } },
  ]);
}

async function activerManuel(id) {
  await api(`/api/manuels/${id}/activer`, { method: "POST" });
  notifier("Version activée", "succes"); router();
}
async function supprimerManuel(id) {
  if (!confirm("Supprimer ce manuel ? Les tâches déjà créées sont conservées.")) return;
  await api(`/api/manuels/${id}`, { method: "DELETE" });
  notifier("Manuel supprimé"); router();
}

let PROPOSITIONS = [];
const NOMS_LANGUES = { fr: "français", it: "italien", en: "anglais", de: "allemand",
  es: "espagnol", pt: "portugais", nl: "néerlandais" };

async function analyserManuel(manuelId, langue = "fr") {
  const fond = ouvrirModale("🔍 Analyse du manuel en cours…",
    '<div class="chargement">Extraction du texte, détection des fiches et des fréquences…<br>'
    + 'Sur un gros manuel (plusieurs centaines de pages), comptez quelques minutes.</div>',
    [], true);
  let resultat;
  try {
    resultat = await api(`/api/manuels/${manuelId}/analyser?langue=${langue}`, { method: "POST" });
  }
  catch (e) { fond.remove(); return; }
  fond.remove();
  PROPOSITIONS = resultat.taches;
  const manuel = (await api("/api/manuels")).find(m => m.id === manuelId);
  const machineOptions = [["", "— choisir —"]].concat(listeMachines());
  const diag = resultat.diagnostic || {};
  const aucune = resultat.nb_taches === 0;
  const bloc_diag = aucune ? `<div class="encadre-securite">
      <b>⚠️ Aucune opération de maintenance n'a été détectée dans ce manuel.</b>
      <ul style="margin:8px 0 0 18px">
        <li>Pages analysées : ${resultat.nb_pages} — texte extrait :
            ${diag.caracteres_extraits || 0} caractères
            ${diag.pages_sans_texte ? ` — pages sans texte : ${diag.pages_sans_texte}` : ""}</li>
        ${diag.pdf_scanne ? `<li><b>${h(diag.message)}</b></li>` : `<li>Le texte a bien été lu,
          mais aucune fiche numérotée (« Maintenance N° … ») ni périodicité
          (« tous les 7 jours », « toutes les 500 heures »…) n'a été reconnue :
          la mise en page de ce manuel est différente.</li>`}
        <li>Vous pouvez <b>créer les tâches manuellement</b> (menu Tâches → « Ajouter une tâche »)
          en conservant le manuel comme source, ou m'envoyer ce manuel pour adapter l'analyse.</li>
      </ul></div>` : "";
  const conseil = !aucune && diag.message ? `<div class="encadre-securite">
      <b>ℹ️ ${h(diag.message)}</b></div>` : "";
  ouvrirModale(`Tâches détectées — ${resultat.nb_taches} proposition(s)`, `
    ${bloc_diag}${conseil}
    ${diag.bilingue ? `<div class="encadre-securite">
      🌍 <b>Manuel multilingue</b> — langues présentes :
      ${(diag.langues_presentes || []).map(l => h(NOMS_LANGUES[l] || l)).join(", ")}.
      Version exploitée : <b>${h(NOMS_LANGUES[diag.langue_retenue] || diag.langue_retenue)}</b>.
      ${(diag.langues_presentes || []).filter(l => l !== diag.langue_retenue).map(l =>
        `<button class="petit" onclick="fermerModales();analyserManuel(${manuelId}, '${l}')">
           Analyser la version ${h(NOMS_LANGUES[l] || l)}</button>`).join(" ")}
      </div>` : ""}
    <p class="mini">Analyse de ${resultat.nb_pages} page(s) — langue détectée :
      <b>${h(resultat.langue || "—")}</b> — mise(s) en page reconnue(s) :
      ${h((resultat.methodes || [resultat.methode]).join(" + "))}
      ${diag.nb_fiches_detectees != null ? ` — ${diag.nb_fiches_detectees} fiche(s) repérée(s)` : ""}
      ${resultat.nb_a_verifier ? ` — <b>${resultat.nb_a_verifier} périodicité(s) à vérifier</b>` : ""}.
      <b>L'IA est un assistant d'extraction : rien n'est publié sans votre validation.</b></p>
    <p class="mini">Étapes suivantes : <b>1.</b> enregistrer les tâches →
      <b>2.</b> les valider (elles ne sont planifiées qu'une fois validées) →
      <b>3.</b> le planning et les checklists sont générés automatiquement.</p>
    <div class="ligne-champs">
      ${champ("Machine cible", "machine_id", manuel.machine_id || "", "select", machineOptions)}
    </div>
    <div class="barre-actions">
      <button class="petit" onclick="$$('.case-tache').forEach(c=>c.checked=true)">Tout cocher</button>
      <button class="petit" onclick="$$('.case-tache').forEach(c=>c.checked=false)">Tout décocher</button>
    </div>
    <div class="tableau-boite" style="max-height:52vh"><table><thead><tr>
      <th>✓</th><th>N°</th><th>Tâche</th><th>Type</th><th>Fréquence</th><th>Durée</th>
      <th>Étapes</th><th>Confiance</th><th>Source</th></tr></thead><tbody>
      ${PROPOSITIONS.map((t, i) => `<tr>
        <td><input type="checkbox" class="case-tache" data-index="${i}" checked></td>
        <td>${h(t.numero_fiche || "—")}</td>
        <td><input type="text" class="nom-tache" data-index="${i}" value="${h(t.nom)}"
             style="margin:0;min-width:230px"></td>
        <td>${h(t.type_maintenance || "—")}</td>
        <td><input type="text" class="freq-tache" data-index="${i}"
             value="${h(t.frequence_texte || t.frequence_libelle || "")}"
             title="Périodicité lue dans le manuel — corrigez-la si nécessaire&#10;(ex. : toutes les 500 heures, tous les 6 mois, hebdomadaire)"
             style="margin:0;min-width:150px${t.avertissement ? ";border-color:#d98324;background:#fffaf2" : ""}">
          <div class="mini">${h(t.frequence_libelle || "—")}
            ${t.avertissement ? `<span class="etiquette et-orange" title="${h(t.avertissement)}">⚠️ à vérifier</span>` : ""}</div></td>
        <td>${t.duree_prevue ? t.duree_prevue + " min" : "—"}</td>
        <td>${(t.etapes || []).length}</td>
        <td>${Math.round(t.confiance * 100)} %</td>
        <td>${t.page_source ? `<span class="source-lien"
             onclick="voirManuel(${manuelId}, ${t.page_source})">Page ${t.page_source}</span>` : "—"}</td>
      </tr>`).join("") || '<tr><td colspan="9" class="vide">Aucune opération détectée. Vous pouvez créer les tâches manuellement.</td></tr>'}
    </tbody></table></div>`, [
    { texte: "Annuler" },
    { texte: "Enregistrer les tâches sélectionnées", classe: "principal", action: async f => {
      const machineId = parseInt($("[name=machine_id]", f).value);
      if (!machineId) { notifier("Sélectionnez la machine cible", "erreur"); return false; }
      const choisies = [];
      $$(".case-tache", f).forEach(c => {
        if (!c.checked) return;
        const idx = parseInt(c.dataset.index);
        const t = Object.assign({}, PROPOSITIONS[idx]);
        const nom = $(`.nom-tache[data-index="${idx}"]`, f);
        if (nom) t.nom = nom.value;
        const freq = $(`.freq-tache[data-index="${idx}"]`, f);
        // Périodicité corrigée par l'agent des méthodes : elle est réinterprétée côté serveur
        if (freq && freq.value.trim() && freq.value.trim() !== (t.frequence_texte || "").trim())
          t.frequence_saisie = freq.value.trim();
        choisies.push(t);
      });
      if (!choisies.length) { notifier("Aucune tâche sélectionnée", "erreur"); return false; }
      const r = await api(`/api/manuels/${manuelId}/taches`,
        { json: { machine_id: machineId, taches: choisies } });
      fermerModales();
      if (confirm(`${r.nb} tâche(s) enregistrée(s).\n\n`
          + "Voulez-vous les VALIDER et GÉNÉRER LE PLANNING immédiatement ?\n"
          + "(OK = validation et planification automatiques — "
          + "Annuler = les vérifier une par une dans le menu Tâches)")) {
        const v = await api("/api/taches/valider", { json: { ids: r.ids, planifier: true } });
        notifier(`${v.validees} tâche(s) validée(s) — ${v.planifiees} intervention(s) planifiée(s)`,
          "succes");
        location.hash = "/planning";
      } else {
        notifier(`${r.nb} tâche(s) en attente de validation`, "succes");
        location.hash = `/taches?statut=proposee&machine_id=${machineId}`;
      }
      router();
    } },
  ], true);
}

// --------------------------------------------------------------------------
// Tâches
// --------------------------------------------------------------------------
async function pageTaches(params) {
  const machineId = params && params.get("machine_id");
  const statut = (params && params.get("statut")) || "";
  let url = "/api/taches?1=1";
  if (machineId) url += `&machine_id=${machineId}`;
  if (statut) url += `&statut=${statut}`;
  const taches = await api(url);
  const enAttente = taches.filter(t => t.statut === "proposee");
  $("#page").innerHTML = `
    <h2 class="titre-page">Tâches de maintenance</h2>
    <p class="description">Validation des tâches extraites des manuels et gestion des fiches de maintenance</p>
    ${enAttente.length ? `<div class="encadre-securite">
      <b>⏳ ${enAttente.length} tâche(s) en attente de validation.</b>
      Tant qu'une tâche n'est pas validée, elle n'apparaît pas dans le planning.
      <div class="barre-actions" style="margin:10px 0 0">
        <button class="principal succes" onclick="validerTout([${enAttente.map(t => t.id).join(",")}])">
          ✅ Valider et planifier ces ${enAttente.length} tâche(s)</button>
      </div></div>` : ""}
    <div class="filtres">
      <div><label>Machine</label><select id="filtre-machine">
        <option value="">Toutes</option>${listeMachines().map(([id, nom]) =>
          `<option value="${id}" ${String(machineId) === String(id) ? "selected" : ""}>${h(nom)}</option>`).join("")}
      </select></div>
      <div><label>Statut</label><select id="filtre-statut">
        ${[["", "Tous"], ["proposee", "Proposées (à valider)"], ["validee", "Validées"],
           ["refusee", "Refusées"]].map(([v, t]) =>
          `<option value="${v}" ${statut === v ? "selected" : ""}>${t}</option>`).join("")}
      </select></div>
      <button onclick="filtrerTaches()">Filtrer</button>
      <span style="flex:1"></span>
      <button class="principal" onclick="modaleTache()">➕ Ajouter une tâche manuellement</button>
      <button class="succes" onclick="validerSelection()">✅ Valider la sélection</button>
      <button onclick="fusionnerSelection()">🔗 Fusionner</button>
    </div>
    <div class="tableau-boite"><table><thead><tr>
      <th>✓</th><th>ID</th><th>N°</th><th>Tâche</th><th>Machine</th><th>Type</th>
      <th>Fréquence</th><th>Durée</th><th>Statut</th><th>Source</th><th>Actions</th>
    </tr></thead><tbody>
    ${taches.map(t => `<tr>
      <td><input type="checkbox" class="case-t" value="${t.id}"></td>
      <td>${t.id}</td><td>${h(t.numero_fiche || "—")}</td>
      <td><b>${h(t.nom)}</b></td><td>${h(t.machine_nom || "")}</td>
      <td>${h(t.type_maintenance || "—")}</td><td>${h(libelleFrequence(t))}</td>
      <td>${minutes(t.duree_prevue)}</td>
      <td>${etiquette({ proposee: "À valider", validee: "Validée", refusee: "Refusée",
        archivee: "Archivée" }[t.statut] || t.statut,
        { proposee: "et-jaune", validee: "et-vert", refusee: "et-rouge" }[t.statut] || "et-gris")}</td>
      <td>${t.manuel_id ? `<span class="source-lien" onclick="voirManuel(${t.manuel_id}, ${t.page_source || 1})">
        Page ${t.page_source || "?"}</span>` : "—"}</td>
      <td style="white-space:nowrap">
        <button class="petit" onclick="voirTache(${t.id})">👁️</button>
        <button class="petit" onclick="modaleTache(${t.id})">✏️</button>
        <button class="petit" onclick="window.open('/api/export/checklist/${t.id}')">🖨️</button>
        <button class="petit danger" onclick="supprimerTache(${t.id})">🗑️</button>
      </td></tr>`).join("") || '<tr><td colspan="11" class="vide">Aucune tâche</td></tr>'}
    </tbody></table></div>`;
}

function filtrerTaches() {
  const m = $("#filtre-machine").value, s = $("#filtre-statut").value;
  location.hash = `/taches?machine_id=${m}&statut=${s}`;
}
function selectionTaches() {
  return $$(".case-t").filter(c => c.checked).map(c => parseInt(c.value));
}
async function validerTout(ids) {
  if (!ids.length) return;
  const r = await api("/api/taches/valider", { json: { ids, planifier: true } });
  notifier(`${r.validees} tâche(s) validée(s) — ${r.planifiees} intervention(s) planifiée(s)`,
    "succes");
  router();
}

async function validerSelection() {
  const ids = selectionTaches();
  if (!ids.length) { notifier("Sélectionnez au moins une tâche", "erreur"); return; }
  const r = await api("/api/taches/valider", { json: { ids, planifier: true } });
  notifier(`${r.validees} tâche(s) validée(s), ${r.planifiees} planifiée(s)`, "succes");
  router();
}
async function fusionnerSelection() {
  const ids = selectionTaches();
  if (ids.length < 2) { notifier("Sélectionnez au moins deux tâches à fusionner", "erreur"); return; }
  if (!confirm(`Fusionner ${ids.length} tâches dans la tâche ${ids[0]} ?`)) return;
  await api("/api/taches/fusionner", { json: { cible_id: ids[0], sources: ids.slice(1) } });
  notifier("Tâches fusionnées", "succes"); router();
}
async function supprimerTache(id) {
  if (!confirm("Supprimer cette tâche ?")) return;
  await api(`/api/taches/${id}`, { method: "DELETE" });
  notifier("Tâche supprimée"); router();
}
async function voirTache(id) {
  const t = await api(`/api/taches/${id}`);
  ouvrirModale(`Fiche de maintenance N° ${t.numero_fiche || t.id}`, ficheTacheHtml(t), [
    { texte: "🖨️ Checklist PDF", action: () => { window.open(`/api/export/checklist/${id}`); return false; } },
    { texte: "✏️ Modifier", action: () => modaleTache(id) },
    { texte: t.statut === "validee" ? "Déjà validée" : "✅ Valider", classe: "succes",
      action: async () => {
        await api("/api/taches/valider", { json: { ids: [id], planifier: true } });
        notifier("Tâche validée et planifiée", "succes"); router();
      } },
    { texte: "Fermer" },
  ], true);
}

async function modaleTache(id) {
  const t = id ? await api(`/api/taches/${id}`) : {};
  const etapes = (t.etapes || []).map(e => e.description).join("\n");
  ouvrirModale(id ? `Modifier la tâche N° ${t.numero_fiche || id}` : "Nouvelle tâche de maintenance", `
    <div class="ligne-champs">
      ${champ("Machine *", "machine_id", t.machine_id || "", "select", listeMachines())}
      ${champ("Numéro de fiche", "numero_fiche", t.numero_fiche || "")}
      ${champ("Nom de la tâche *", "nom", t.nom || "")}
      ${champ("Type de maintenance", "type_maintenance", t.type_maintenance || "")}
      ${champ("Type de fréquence", "frequence_type", t.frequence_type || "calendaire", "select",
        [["calendaire", "Calendaire"], ["compteur", "Compteur machine"],
         ["conditionnelle", "Conditionnelle"], ["ponctuelle", "Ponctuelle"]])}
      ${champ("Valeur de fréquence", "frequence_valeur", t.frequence_valeur ?? "", "number")}
      ${champ("Unité", "frequence_unite", t.frequence_unite || "jours", "select",
        [["jours", "Jours"], ["mois", "Mois"], ["heures", "Heures de fonctionnement"],
         ["metres", "Mètres produits"], ["cycles", "Cycles"], ["coupes", "Coupes"]])}
      ${champ("Condition de déclenchement", "condition_declenchement", t.condition_declenchement || "")}
      ${champ("Durée prévue (min)", "duree_prevue", t.duree_prevue ?? "", "number")}
      ${champ("Priorité", "priorite", t.priorite || "normale", "select",
        [["basse", "Basse"], ["normale", "Normale"], ["haute", "Haute"], ["critique", "Critique"]])}
      ${champ("État machine requis", "etat_machine_requis", t.etat_machine_requis || "")}
      ${champ("Personnel nécessaire", "personnel", t.personnel || "")}
      ${champ("Matériel", "materiel", t.materiel || "")}
      ${champ("EPI", "epi", t.epi || "")}
      ${champ("Instructions / procédure", "instructions", t.instructions || "", "textarea")}
      ${champ("Consigne de sécurité (affichée avant intervention)", "consigne_securite",
        t.consigne_securite || "", "textarea")}
      ${champ("Étapes de la checklist (une par ligne)", "etapes_texte", etapes, "textarea")}
    </div>`, [
    { texte: "Annuler" },
    { texte: "Enregistrer", classe: "principal", action: async f => {
      const d = donneesFormulaire(f);
      const listeEtapes = (d.etapes_texte || "").split("\n").map(s => s.trim()).filter(Boolean);
      delete d.etapes_texte;
      d.machine_id = parseInt(d.machine_id);
      d.securite_obligatoire = d.consigne_securite ? 1 : 0;
      d.etapes = listeEtapes;
      if (!d.nom || !d.machine_id) { notifier("Machine et nom obligatoires", "erreur"); return false; }
      if (id) await api(`/api/taches/${id}`, { method: "PUT", json: d });
      else { d.statut = "validee"; d.origine = "manuelle"; await api("/api/taches", { json: d }); }
      notifier("Tâche enregistrée", "succes"); fermerModales(); router();
    } },
  ], true);
}

// --------------------------------------------------------------------------
// Interventions (exécution de la checklist)
// --------------------------------------------------------------------------
async function pageInterventions() {
  const [encours, planifiees, historique] = await Promise.all([
    api("/api/planning?statut=en_cours"),
    api(`/api/planning?statut=planifiee&fin=${aujourdhui()}`),
    api("/api/historique"),
  ]);
  $("#page").innerHTML = `
    <h2 class="titre-page">Interventions</h2>
    <p class="description">Réalisation des maintenances et validation des checklists</p>
    <div class="barre-actions">
      <button onclick="modaleUrgence()">🔴 Intervention urgente</button>
    </div>
    <div class="carte"><h3>🟡 Interventions en cours (${encours.length})</h3>
      ${tableauOccurrences(encours)}</div>
    <div class="carte"><h3>À réaliser (${planifiees.length})</h3>${tableauOccurrences(planifiees)}</div>
    <div class="carte"><h3>Dernières interventions</h3>${tableauHistorique(historique.slice(0, 15))}</div>`;
}

async function demarrerIntervention(planningId) {
  const r = await api("/api/interventions/demarrer", { json: { planning_id: planningId } });
  ouvrirIntervention(r.id);
}

async function ouvrirIntervention(interventionId) {
  const i = await api(`/api/interventions/${interventionId}`);
  const etats = [["realisee", "☑ Réalisée"], ["anomalie", "⚠️ Avec anomalie"],
    ["non_realisee", "☐ Non réalisée"]];
  const html = `
    ${i.consigne_securite ? `<div class="encadre-securite">
      <b>⚠️ Consigne de sécurité — lire avant intervention</b>
      <div style="white-space:pre-wrap">${h(i.consigne_securite)}</div>
      <label style="margin-top:8px"><input type="checkbox" id="consigne-lue"
        ${i.consigne_lue ? "checked" : ""}> J'ai lu et compris la consigne</label></div>` : ""}
    <div class="tableau-boite" style="margin-bottom:12px"><table><tbody>
      <tr><th>Machine</th><td>${h(i.machine_nom)}</td><th>Maintenance</th>
          <td>N° ${h(i.numero_fiche || "")} — ${h(i.tache_nom || "")}</td></tr>
      <tr><th>Intervenant</th><td>${h(i.intervenant_nom || "")}</td>
          <th>Début</th><td>${h(i.heure_debut || "")}</td></tr>
      <tr><th>Matériel</th><td>${h(i.materiel || "selon manuel")}</td>
          <th>EPI</th><td>${h(i.epi || "selon manuel")}</td></tr>
    </tbody></table></div>
    <h4>Checklist</h4>
    <div id="checklist-zone">${i.checklist.map(c => `
      <div class="etape-check" data-id="${c.id}">
        <div class="num">${c.ordre}</div>
        <div class="corps">
          <div>${h(c.description)}</div>
          ${c.mesure_nom ? `<div class="mini" style="margin-top:5px"
              data-min="${c.mesure_min ?? ""}" data-max="${c.mesure_max ?? ""}"
              data-limite="${c.mesure_limite ?? ""}" data-limite-type="${c.mesure_limite_type || "min"}">
            Mesure : <b>${h(c.mesure_nom)}</b>
            ${c.mesure_min != null ? ` — référence ${c.mesure_min}${c.mesure_max != null ? "–" + c.mesure_max : ""} ${h(c.mesure_unite || "")}` : ""}
            ${c.mesure_limite != null ? ` — limite ${c.mesure_limite_type === "max" ? "maxi" : "mini"} ${c.mesure_limite} ${h(c.mesure_unite || "")}` : ""}
            <span class="mini" style="opacity:.7">(seuils issus du manuel)</span>
            <input type="number" step="0.01" class="valeur-mesuree" placeholder="valeur mesurée"
              value="${c.valeur_mesuree ?? ""}" style="max-width:170px;display:inline-block;margin:4px 0 0">
            <span class="evaluation-mesure"></span>
            </div>` : ""}
          <input type="text" class="commentaire-etape" placeholder="Commentaire (facultatif)"
            value="${h(c.commentaire || "")}" style="margin:6px 0 0">
        </div>
        <div class="etats">${etats.map(([v, t]) =>
          `<button class="petit btn-etat ${c.etat === v ? "actif-" + (v === "realisee" ? "realisee"
            : v === "anomalie" ? "anomalie" : "non") : ""}" data-etat="${v}">${t}</button>`).join("")}
        </div>
      </div>`).join("")}</div>
    <div class="ligne-champs" style="margin-top:10px">
      ${champ("Compteur machine (relevé)", "valeur_compteur", i.valeur_compteur ?? "", "number")}
      ${champ("Heure de fin", "heure_fin", i.heure_fin || new Date().toTimeString().slice(0, 5), "time")}
      ${champ("Résultat global", "resultat", i.resultat || "", "select",
        [["", "Automatique selon la checklist"], ["conforme", "✅ Conforme"],
         ["conforme_observation", "⚠️ Conforme avec observation"],
         ["non_conforme", "❌ Non conforme"], ["non_realisee", "❌ Non réalisée"]])}
      ${champ("Signature (nom de l'intervenant)", "signature", i.signature || UTILISATEUR.nom)}
      ${champ("Observations", "observations", i.observations || "", "textarea")}
    </div>
    <div class="barre-actions">
      <label class="bouton">📷 Ajouter une photo
        <input type="file" id="photo-intervention" accept="image/*" style="display:none"></label>
      <span id="photos-liste" class="mini">${i.photos.map(p => h(p.nom)).join(", ")}</span>
      <button onclick="modaleAnomalie(${i.machine_id}, ${i.tache_id || "null"}, ${i.id})">
        ⚠️ Déclarer une anomalie</button>
    </div>`;
  const fond = ouvrirModale(`🛠️ Intervention — ${i.tache_nom || ""}`, html, [
    { texte: "Fermer" },
    { texte: "💾 Enregistrer sans clôturer", action: async f => {
      await enregistrerIntervention(i.id, f, false); return false;
    } },
    { texte: "✅ Terminer l'intervention", classe: "principal succes", action: async f => {
      const r = await enregistrerIntervention(i.id, f, true);
      if (r) {
        notifier(`Intervention clôturée (${r.resultat})` +
          (r.prochaine_occurrence ? " — prochaine échéance planifiée" : ""), "succes");
        fermerModales(); router();
      }
      return false;
    } },
  ], true);

  // Évaluation immédiate des mesures par rapport aux seuils du manuel
  $$(".valeur-mesuree", fond).forEach(input => {
    const bloc = input.closest("[data-limite-type]");
    const badge = $(".evaluation-mesure", bloc);
    const nombre = (v) => (v === "" || v == null ? null : parseFloat(v));
    const evaluer = () => {
      const valeur = nombre(input.value);
      const min = nombre(bloc.dataset.min), max = nombre(bloc.dataset.max);
      const limite = nombre(bloc.dataset.limite), type = bloc.dataset.limiteType;
      if (valeur == null || isNaN(valeur)) { badge.textContent = ""; return; }
      let texte = "", couleur = "";
      if (limite != null && ((type === "max" && valeur > limite) ||
                             (type !== "max" && valeur < limite))) {
        texte = " ⛔ hors limite"; couleur = "#c0392b";
      } else if (min != null && max != null && (valeur < min || valeur > max)) {
        texte = " ⚠️ hors plage de référence"; couleur = "#e67e22";
      } else {
        texte = " ✅ conforme"; couleur = "#27ae60";
      }
      badge.textContent = texte;
      badge.style.color = couleur;
      badge.style.fontWeight = "600";
      // Bascule automatique de l'état de l'étape en cas de dépassement de limite
      if (texte.includes("hors limite")) {
        const parent = input.closest(".etape-check");
        const btn = $$(".btn-etat", parent).find(b => b.dataset.etat === "anomalie");
        if (btn && !$$(".btn-etat", parent).some(b => b.className.includes("actif-"))) btn.click();
      }
    };
    input.oninput = evaluer;
    evaluer();
  });

  $$(".btn-etat", fond).forEach(btn => {
    btn.onclick = () => {
      const parent = btn.closest(".etape-check");
      $$(".btn-etat", parent).forEach(b =>
        b.className = b.className.replace(/actif-\w+/g, "").trim());
      const v = btn.dataset.etat;
      btn.classList.add(v === "realisee" ? "actif-realisee"
        : v === "anomalie" ? "actif-anomalie" : "actif-non");
    };
  });
  const inputPhoto = $("#photo-intervention", fond);
  if (inputPhoto) inputPhoto.onchange = async () => {
    if (!inputPhoto.files.length) return;
    const fd = new FormData(); fd.append("fichier", inputPhoto.files[0]);
    const r = await api(`/api/interventions/${i.id}/photo`, { method: "POST", body: fd });
    $("#photos-liste", fond).textContent += " " + r.fichier;
    notifier("Photo ajoutée", "succes");
  };
}

async function enregistrerIntervention(id, fond, cloturer) {
  const checklist = $$(".etape-check", fond).map(el => {
    const actif = $$(".btn-etat", el).find(b => b.className.includes("actif-"));
    const mesure = $(".valeur-mesuree", el);
    return {
      id: parseInt(el.dataset.id),
      etat: actif ? actif.dataset.etat : "non_realisee",
      valeur_mesuree: mesure && mesure.value !== "" ? parseFloat(mesure.value) : null,
      commentaire: $(".commentaire-etape", el).value || null,
    };
  });
  const d = donneesFormulaire($(".corps-modale", fond));
  const consigne = $("#consigne-lue", fond);
  if (consigne && !consigne.checked && cloturer) {
    notifier("Vous devez confirmer la lecture de la consigne de sécurité", "erreur");
    return null;
  }
  const donnees = {
    checklist, observations: d.observations, signature: d.signature,
    valeur_compteur: d.valeur_compteur, heure_fin: cloturer ? d.heure_fin : null,
    resultat: cloturer ? (d.resultat || null) : null,
    consigne_lue: consigne ? consigne.checked : true,
  };
  if (!cloturer) {
    await api(`/api/interventions/${id}/enregistrer`, { json: donnees });
    notifier("Progression enregistrée", "succes");
    return null;
  }
  return api(`/api/interventions/${id}/cloturer`, { json: donnees });
}

// --------------------------------------------------------------------------
// Anomalies
// --------------------------------------------------------------------------
async function pageAnomalies() {
  const anomalies = await api("/api/anomalies");
  const gravites = { critique: ["🔴 Critique", "et-rouge"], haute: ["🟠 Haute", "et-orange"],
    moyenne: ["🟡 Moyenne", "et-jaune"], faible: ["🟢 Faible", "et-vert"] };
  const etats = { ouverte: ["Ouverte", "et-rouge"], en_cours: ["En cours", "et-jaune"],
    resolue: ["Résolue", "et-vert"] };
  $("#page").innerHTML = `
    <h2 class="titre-page">Anomalies</h2>
    <p class="description">Suivi des anomalies détectées et des actions correctives</p>
    <div class="barre-actions">
      <button class="principal" onclick="modaleAnomalie()">➕ Nouvelle anomalie</button>
      <button onclick="window.open('/api/export/anomalies')">📄 Exporter PDF</button>
    </div>
    <div class="tableau-boite"><table><thead><tr>
      <th>Date</th><th>Machine</th><th>Composant</th><th>Description</th><th>Gravité</th>
      <th>Action corrective</th><th>Responsable</th><th>État</th><th></th></tr></thead><tbody>
      ${anomalies.map(a => `<tr>
        <td>${frDate(a.date_detection)}</td><td>${h(a.machine_nom)}</td>
        <td>${h(a.composant || "—")}</td><td>${h(a.description)}</td>
        <td>${etiquette(...(gravites[a.gravite] || [a.gravite, "et-gris"]))}</td>
        <td>${h(a.action_corrective || "—")}</td><td>${h(a.responsable_nom || "—")}</td>
        <td>${etiquette(...(etats[a.etat] || [a.etat, "et-gris"]))}</td>
        <td><button class="petit" onclick="modaleAnomalie(null,null,null,${a.id})">✏️</button></td>
      </tr>`).join("") || '<tr><td colspan="9" class="vide">Aucune anomalie</td></tr>'}
    </tbody></table></div>`;
}

async function modaleAnomalie(machineId, tacheId, interventionId, anomalieId) {
  let a = {};
  if (anomalieId) a = (await api("/api/anomalies")).find(x => x.id === anomalieId) || {};
  const fond = ouvrirModale(anomalieId ? "Modifier l'anomalie" : "⚠️ Nouvelle anomalie", `
    <div class="ligne-champs">
      ${champ("Machine", "machine_id", a.machine_id || machineId || "", "select", listeMachines())}
      ${champ("Composant", "composant", a.composant || "")}
      ${champ("Gravité", "gravite", a.gravite || "moyenne", "select",
        [["critique", "🔴 Critique"], ["haute", "🟠 Haute"], ["moyenne", "🟡 Moyenne"],
         ["faible", "🟢 Faible"]])}
      ${champ("État", "etat", a.etat || "ouverte", "select",
        [["ouverte", "Ouverte"], ["en_cours", "En cours"], ["resolue", "Résolue"]])}
      ${champ("Responsable", "responsable_id", a.responsable_id || "", "select", listeIntervenants())}
      ${champ("Description", "description", a.description || "", "textarea")}
      ${champ("Action corrective", "action_corrective", a.action_corrective || "", "textarea")}
    </div>
    ${anomalieId ? `<div class="barre-actions"><label class="bouton">📷 Ajouter une photo
      <input type="file" id="photo-anomalie" accept="image/*" style="display:none"></label>
      <span class="mini">${(a.photos || []).map(p => h(p.nom)).join(", ")}</span></div>` : ""}`, [
    { texte: "Annuler" },
    { texte: "Enregistrer", classe: "principal", action: async f => {
      const d = donneesFormulaire(f);
      d.machine_id = parseInt(d.machine_id);
      d.responsable_id = d.responsable_id ? parseInt(d.responsable_id) : null;
      if (!d.machine_id || !d.description) {
        notifier("Machine et description obligatoires", "erreur"); return false;
      }
      if (anomalieId) await api(`/api/anomalies/${anomalieId}`, { method: "PUT", json: d });
      else {
        d.tache_id = tacheId || null; d.intervention_id = interventionId || null;
        await api("/api/anomalies", { json: d });
      }
      notifier("Anomalie enregistrée", "succes");
      if (location.hash.startsWith("#/anomalies")) router();
    } },
  ]);
  const input = $("#photo-anomalie", fond);
  if (input) input.onchange = async () => {
    const fd = new FormData(); fd.append("fichier", input.files[0]);
    await api(`/api/anomalies/${anomalieId}/photo`, { method: "POST", body: fd });
    notifier("Photo ajoutée", "succes");
  };
}

// --------------------------------------------------------------------------
// Historique
// --------------------------------------------------------------------------
function tableauHistorique(liste) {
  if (!liste.length) return '<div class="vide">Aucune intervention enregistrée</div>';
  return `<div class="tableau-boite"><table><thead><tr>
    <th>Date</th><th>N°</th><th>Machine</th><th>Tâche</th><th>Intervenant</th><th>Durée</th>
    <th>Résultat</th><th>Observation</th><th>Validée</th><th></th></tr></thead><tbody>
    ${liste.map(i => `<tr>
      <td>${frDate(i.date_intervention)}</td><td>${h(i.numero_fiche || "")}</td>
      <td>${h(i.machine_nom || "")}</td><td>${h(i.tache_nom || "")}</td>
      <td>${h(i.intervenant_nom || "")}</td><td>${minutes(i.duree_reelle)}</td>
      <td>${etiquette(...(RESULTATS[i.resultat] || ["En cours", "et-jaune"]))}</td>
      <td>${h((i.observations || "").slice(0, 70))}</td>
      <td>${i.valide_responsable ? "✅" : (UTILISATEUR.role !== "intervenant"
        ? `<button class="petit" onclick="validerIntervention(${i.id})">Valider</button>` : "—")}</td>
      <td><button class="petit" onclick="ouvrirIntervention(${i.id})">👁️</button>
        <button class="petit" onclick="window.open('/api/export/intervention/${i.id}')">📄</button></td>
    </tr>`).join("")}</tbody></table></div>`;
}

async function validerIntervention(id) {
  await api(`/api/interventions/${id}/valider`, { method: "POST" });
  notifier("Intervention validée par le responsable", "succes"); router();
}

async function pageHistorique(params) {
  const machineId = params && params.get("machine_id");
  const liste = await api("/api/historique" + (machineId ? `?machine_id=${machineId}` : ""));
  $("#page").innerHTML = `
    <h2 class="titre-page">Historique des interventions</h2>
    <p class="description">Toutes les interventions réalisées sont conservées, même après création
      d'une nouvelle échéance.</p>
    <div class="filtres">
      <div><label>Machine</label><select id="filtre-machine-hist">
        <option value="">Toutes</option>${listeMachines().map(([id, nom]) =>
          `<option value="${id}" ${String(machineId) === String(id) ? "selected" : ""}>${h(nom)}</option>`).join("")}
      </select></div>
      <button onclick="location.hash='/historique?machine_id='+$('#filtre-machine-hist').value">Filtrer</button>
      <button onclick="window.open('/api/export/historique${machineId ? "?machine_id=" + machineId : ""}')">📄 Exporter PDF</button>
    </div>
    ${tableauHistorique(liste)}`;
}

// --------------------------------------------------------------------------
// Rapports & statistiques
// --------------------------------------------------------------------------
async function pageRapports() {
  const d = new Date(); d.setDate(d.getDate() - 90);
  const debut = jour(d), fin = aujourdhui();
  const [maint, ano, stats] = await Promise.all([
    api(`/api/rapports/maintenance?debut=${debut}&fin=${fin}`),
    api(`/api/rapports/anomalies?debut=${debut}&fin=${fin}`),
    api(`/api/statistiques?debut=${debut}&fin=${fin}`),
  ]);
  const bloc = (titre, paires) => `<div class="carte"><h3>${titre}</h3>
    <div class="grille k4">${paires.map(([l, v, c]) =>
      `<div class="indicateur ${c || ""}"><div class="valeur">${v}</div>
        <div class="libelle">${l}</div></div>`).join("")}</div></div>`;
  $("#page").innerHTML = `
    <h2 class="titre-page">Rapports & statistiques</h2>
    <p class="description">Période du ${frDate(debut)} au ${frDate(fin)}</p>
    <div class="barre-actions">
      <button class="principal" onclick="window.open('/api/export/rapport?debut=${debut}&fin=${fin}')">
        📄 Exporter le rapport PDF</button>
      <button onclick="window.open('/api/export/historique')">📄 Historique PDF</button>
      <button onclick="window.open('/api/export/anomalies')">📄 Anomalies PDF</button>
    </div>
    ${bloc("Rapport maintenance", [
      ["Planifiées", maint.total_planifiees], ["Réalisées", maint.realisees, "vert"],
      ["Non réalisées", maint.non_realisees, "orange"], ["En retard", maint.en_retard, "rouge"],
      ["Reportées", maint.reportees], ["Annulées", maint.annulees],
      ["Taux de réalisation", maint.taux_realisation + " %", "vert"],
      ["Taux de retard", stats.taux_retard + " %", "rouge"]])}
    ${bloc("Rapport anomalies", [
      ["Total", ano.total], ["Critiques", ano.critiques, "rouge"],
      ["Hautes", ano.hautes, "orange"], ["Moyennes", ano.moyennes, "jaune"],
      ["Faibles", ano.faibles, "vert"],
      ["Ouvertes", ano.ouvertes, "rouge"], ["En cours", ano.en_cours, "jaune"],
      ["Résolues", ano.resolues, "vert"]])}
    ${bloc("Indicateurs", [
      ["Interventions", stats.nb_interventions], ["Temps total", minutes(stats.temps_total_minutes)],
      ["Temps moyen", minutes(Math.round(stats.temps_moyen_minutes))],
      ["Anomalies", stats.nb_anomalies]])}
    <div class="grille k2">
      <div class="carte"><h3>Interventions par machine</h3>
        <table><thead><tr><th>Machine</th><th>Interventions</th><th>Temps</th></tr></thead><tbody>
        ${stats.par_machine.map(m => `<tr><td>${h(m.nom)}</td><td>${m.n}</td>
          <td>${minutes(m.minutes)}</td></tr>`).join("")}</tbody></table>
        <div class="barre-actions" style="margin-top:10px">
          ${CACHE.machines.map(m => `<button class="petit"
            onclick="window.open('/api/export/machine/${m.id}')">📄 ${h(m.nom)}</button>`).join("")}
        </div></div>
      <div class="carte"><h3>Interventions par intervenant</h3>
        <table><thead><tr><th>Intervenant</th><th>Interventions</th><th>Temps total</th>
          <th>Conformes</th></tr></thead><tbody>
        ${stats.par_intervenant.map(u => `<tr><td>${h(u.nom)}</td><td>${u.nb_interventions}</td>
          <td>${minutes(Math.round(u.temps_total))}</td><td>${u.conformes || 0}</td></tr>`).join("")}
        </tbody></table></div>
    </div>`;
}

// --------------------------------------------------------------------------
// Utilisateurs
// --------------------------------------------------------------------------
async function pageUtilisateurs() {
  const utilisateurs = await api("/api/utilisateurs");
  CACHE.utilisateurs = utilisateurs;
  const roles = { administrateur: "Administrateur", responsable: "Responsable maintenance",
    intervenant: "Intervenant" };
  $("#page").innerHTML = `
    <h2 class="titre-page">Utilisateurs</h2>
    <p class="description">Profils : administrateur, responsable maintenance, intervenant</p>
    <div class="barre-actions">
      <button class="principal" onclick="modaleUtilisateur()">➕ Nouvel utilisateur</button></div>
    <div class="tableau-boite"><table><thead><tr>
      <th>Nom</th><th>Identifiant</th><th>Rôle</th><th>Email</th><th>Téléphone</th><th>Actif</th><th></th>
    </tr></thead><tbody>${utilisateurs.map(u => `<tr>
      <td>${h(u.nom)}</td><td class="mono">${h(u.identifiant)}</td>
      <td>${h(roles[u.role] || u.role)}</td><td>${h(u.email || "—")}</td>
      <td>${h(u.telephone || "—")}</td><td>${u.actif ? "✅" : "❌"}</td>
      <td><button class="petit" onclick="modaleUtilisateur(${u.id})">✏️</button></td>
    </tr>`).join("")}</tbody></table></div>`;
}

async function modaleUtilisateur(id) {
  const u = id ? CACHE.utilisateurs.find(x => x.id === id) || {} : {};
  ouvrirModale(id ? "Modifier l'utilisateur" : "Nouvel utilisateur", `
    <div class="ligne-champs">
      ${champ("Nom complet *", "nom", u.nom || "")}
      ${id ? "" : champ("Identifiant *", "identifiant", "")}
      ${champ("Rôle", "role", u.role || "intervenant", "select",
        [["administrateur", "Administrateur"], ["responsable", "Responsable maintenance"],
         ["intervenant", "Intervenant"]])}
      ${champ("Email", "email", u.email || "")}
      ${champ("Téléphone", "telephone", u.telephone || "")}
      ${champ(id ? "Nouveau mot de passe (facultatif)" : "Mot de passe *", "mot_de_passe", "", "password")}
    </div>`, [
    { texte: "Annuler" },
    id ? { texte: "Désactiver", classe: "danger", action: async () => {
      await api(`/api/utilisateurs/${id}`, { method: "DELETE" });
      notifier("Utilisateur désactivé"); await rafraichirCache(); router();
    } } : { texte: " " },
    { texte: "Enregistrer", classe: "principal", action: async f => {
      const d = donneesFormulaire(f);
      if (id) await api(`/api/utilisateurs/${id}`, { method: "PUT", json: d });
      else await api("/api/utilisateurs", { json: d });
      notifier("Utilisateur enregistré", "succes"); await rafraichirCache(); router();
    } },
  ]);
}

// --------------------------------------------------------------------------
// Paramètres & sauvegardes
// --------------------------------------------------------------------------
async function pageParametres() {
  const [params, sauvegardes, version] = await Promise.all([
    api("/api/parametres"), api("/api/sauvegardes").catch(() => []), api("/api/version"),
  ]);
  $("#page").innerHTML = `
    <h2 class="titre-page">Paramètres & sauvegarde</h2>
    <p class="description">${h(version.application)} ${h(version.version)} — fonctionnement 100 % local, hors ligne</p>
    <div class="grille k2">
      <div class="carte"><h3>Paramètres généraux</h3>
        <div id="zone-parametres" class="ligne-champs">
          ${champ("Société", "societe", params.societe || "")}
          ${champ("Alerte : jours d'avance", "alerte_jours_avance", params.alerte_jours_avance || 7, "number")}
          ${champ("Alerte compteur : marge", "alerte_compteur_avance", params.alerte_compteur_avance || 50, "number")}
          ${champ("Sauvegarde automatique", "sauvegarde_auto", params.sauvegarde_auto || "quotidienne",
            "select", [["quotidienne", "Quotidienne"], ["hebdomadaire", "Hebdomadaire"],
              ["desactivee", "Désactivée"]])}
        </div>
        <button class="principal" onclick="enregistrerParametres()">💾 Enregistrer</button>
      </div>
      <div class="carte"><h3>💾 Sauvegardes</h3>
        <p class="mini">Base de données, manuels, photos et documents.</p>
        <div class="barre-actions">
          <button class="principal" onclick="sauvegarderMaintenant()">💾 Sauvegarder maintenant</button>
        </div>
        <div class="tableau-boite"><table><thead><tr><th>Fichier</th><th>Date</th><th>Taille</th><th></th>
        </tr></thead><tbody>${sauvegardes.map(s => `<tr><td class="mono">${h(s.nom)}</td>
          <td>${h(s.date)}</td><td>${s.taille_ko} Ko</td>
          <td><button class="petit danger" onclick="restaurer('${h(s.nom)}')">♻️ Restaurer</button></td>
        </tr>`).join("") || '<tr><td colspan="4" class="vide">Aucune sauvegarde</td></tr>'}
        </tbody></table></div>
      </div>
    </div>`;
}

async function enregistrerParametres() {
  await api("/api/parametres", { method: "PUT", json: donneesFormulaire($("#zone-parametres")) });
  notifier("Paramètres enregistrés", "succes");
}
async function sauvegarderMaintenant() {
  const r = await api("/api/sauvegardes", { method: "POST" });
  notifier("Sauvegarde créée : " + r.fichier, "succes"); router();
}
async function restaurer(nom) {
  if (!confirm(`Restaurer la sauvegarde ${nom} ? Les données actuelles seront remplacées.`)) return;
  await api("/api/sauvegardes/restaurer", { json: { nom } });
  notifier("Sauvegarde restaurée", "succes"); await rafraichirCache(); router();
}

// --------------------------------------------------------------------------
// Recherche globale
// --------------------------------------------------------------------------
$("#bouton-recherche").onclick = lancerRecherche;
$("#champ-recherche").addEventListener("keydown", e => { if (e.key === "Enter") lancerRecherche(); });
function lancerRecherche() {
  const q = $("#champ-recherche").value.trim();
  if (q.length < 2) return notifier("Saisissez au moins 2 caractères", "erreur");
  location.hash = "/recherche?q=" + encodeURIComponent(q);
}

async function pageRecherche(params) {
  const q = params.get("q") || "";
  const r = await api("/api/recherche?q=" + encodeURIComponent(q));
  const section = (titre, liste, colonnes, lien) => `<div class="carte"><h3>${titre} (${liste.length})</h3>
    ${liste.length ? `<div class="tableau-boite"><table><thead><tr>
      ${colonnes.map(c => `<th>${c[0]}</th>`).join("")}</tr></thead><tbody>
      ${liste.map(o => `<tr ${lien ? `style="cursor:pointer" onclick="${lien(o)}"` : ""}>
        ${colonnes.map(c => `<td>${h(c[1](o))}</td>`).join("")}</tr>`).join("")}
      </tbody></table></div>` : '<div class="vide">Aucun résultat</div>'}</div>`;
  $("#page").innerHTML = `
    <h2 class="titre-page">Résultats de recherche</h2>
    <p class="description">Recherche : « ${h(q)} »</p>
    ${section("🏭 Machines", r.machines, [["Nom", o => o.nom], ["Référence", o => o.reference],
      ["Marque", o => o.marque], ["État", o => o.etat]], o => `location.hash='/machines'`)}
    ${section("🧾 Tâches", r.taches, [["ID", o => o.id], ["N°", o => o.numero_fiche],
      ["Nom", o => o.nom], ["Machine", o => o.machine_nom], ["Statut", o => o.statut]],
      o => `voirTache(${o.id})`)}
    ${section("📚 Manuels", r.manuels, [["Nom", o => o.nom], ["Fabricant", o => o.fabricant],
      ["Version", o => o.version]], o => `voirManuel(${o.id},1)`)}
    ${section("🛠️ Interventions", r.interventions, [["Date", o => frDate(o.date_intervention)],
      ["Machine", o => o.machine_nom], ["Tâche", o => o.tache_nom],
      ["Intervenant", o => o.intervenant_nom], ["Résultat", o => o.resultat]],
      o => `ouvrirIntervention(${o.id})`)}
    ${section("⚠️ Anomalies", r.anomalies, [["Machine", o => o.machine_nom],
      ["Description", o => o.description], ["Gravité", o => o.gravite], ["État", o => o.etat]])}`;
}

// --------------------------------------------------------------------------
// Démarrage : session déjà ouverte ?
// --------------------------------------------------------------------------
(async function init() {
  remplirSelecteursLangue();
  I18N.definir(I18N.langue());
  I18N.traduire(document.body);
  try {
    UTILISATEUR = await api("/api/moi");
    demarrer();
  } catch (e) {
    $("#ecran-connexion").style.display = "flex";
  }
})();

// ==========================================================================
// BUREAU DES MÉTHODES
// ==========================================================================

// §5 : quatre niveaux de criticité machine
const CRITICITES = {
  critique: ["🔴", "Critique"], haute: ["🟠", "Haute"],
  moyenne: ["🟡", "Moyenne"], faible: ["🟢", "Faible"],
};
const NIVEAUX_CHARGE = { surcharge: "🔴", elevee: "🟠", normale: "🟢" };
const COMPETENCES = ["mecanique", "electrique", "hydraulique", "pneumatique",
  "automatisme", "instrumentation", "autre"];

function etiquetteCriticite(c) {
  const [i, t] = CRITICITES[c] || CRITICITES.moyenne;
  return `<span class="etiquette crit-${c || "moyenne"}">${i} ${t}</span>`;
}

// --------------------------------------------------------------------------
// Arrêts machine (§18)
// --------------------------------------------------------------------------
async function pageArrets(params) {
  const arrets = await api("/api/arrets");
  const futurs = arrets.filter(a => a.date_arret >= aujourdhui());
  const passes = arrets.filter(a => a.date_arret < aujourdhui());
  const ligne = a => `<tr>
    <td><b>${frDate(a.date_arret)}</b></td>
    <td>${h(a.heure_debut)} – ${h(a.heure_fin)}<div class="mini">${h(a.duree_disponible_texte)} disponibles</div></td>
    <td>${h(a.machine_code ? a.machine_code + " " : "")}${h(a.machine_nom)}</td>
    <td>${h(a.libelle || "Arrêt")}<div class="mini">${h(a.type_arret)}</div></td>
    <td>${a.nb_taches ? `${a.nb_taches} gamme(s)` : "—"}</td>
    <td class="actions">
      <button class="petit principal" onclick="pagePreparerArret(${a.id})">🔧 Préparer</button>
      <button class="petit" onclick="modaleArret(${a.id})">✏️</button>
      <button class="petit danger" onclick="supprimerArret(${a.id})">🗑️</button>
    </td></tr>`;

  $("#page").innerHTML = `
    <h2 class="titre-page">Arrêts machine</h2>
    <p class="description">Déclarez les fenêtres d'arrêt puis préparez les travaux qui
      peuvent y être réalisés (§18 du cahier des charges).</p>
    <div class="barre-actions">
      <button class="principal" onclick="modaleArret()">➕ Déclarer un arrêt</button>
    </div>
    <div class="carte"><h3>Arrêts à venir (${futurs.length})</h3>
      ${futurs.length ? `<div class="tableau-boite"><table><thead><tr>
        <th>Date</th><th>Créneau</th><th>Machine</th><th>Libellé</th><th>Travaux</th><th></th>
        </tr></thead><tbody>${futurs.map(ligne).join("")}</tbody></table></div>`
      : '<div class="vide">Aucun arrêt planifié</div>'}</div>
    ${passes.length ? `<div class="carte"><h3>Arrêts passés (${passes.length})</h3>
      <div class="tableau-boite"><table><tbody>${passes.slice(0, 10).map(ligne).join("")}
      </tbody></table></div></div>` : ""}`;
}

function modaleArret(arretId) {
  const charger = async () => arretId
    ? await api(`/api/arrets/${arretId}`) : {};
  charger().then(a => {
    ouvrirModale(arretId ? "Modifier l'arrêt" : "Déclarer un arrêt machine", `
      <div class="ligne-champs">
        ${champ("Machine", "machine_id", a.machine_id || "", "select", listeMachines())}
        ${champ("Libellé", "libelle", a.libelle || "Arrêt hebdomadaire")}
        ${champ("Date de l'arrêt", "date_arret", a.date_arret || aujourdhui(), "date")}
        ${champ("Heure de début", "heure_debut", a.heure_debut || "08:00", "time")}
        ${champ("Heure de fin", "heure_fin", a.heure_fin || "14:00", "time")}
        ${champ("Type", "type_arret", a.type_arret || "planifie", "select",
          [["planifie", "Planifié"], ["hebdomadaire", "Hebdomadaire"],
           ["production", "Arrêt de production"], ["exceptionnel", "Exceptionnel"]])}
        ${champ("Commentaire", "commentaire", a.commentaire || "", "textarea")}
      </div>`, [
      { texte: "Annuler" },
      { texte: "Enregistrer", classe: "principal", action: async f => {
        const d = donneesFormulaire(f);
        if (!d.machine_id) { notifier("Sélectionnez une machine", "erreur"); return false; }
        d.machine_id = parseInt(d.machine_id);
        if (arretId) await api(`/api/arrets/${arretId}`, { method: "PUT", json: d });
        else await api("/api/arrets", { json: d });
        notifier("Arrêt enregistré", "succes");
        fermerModales(); router();
      } },
    ]);
  });
}

async function supprimerArret(id) {
  if (!confirm("Supprimer cet arrêt ? Les travaux rattachés redeviennent libres.")) return;
  await api(`/api/arrets/${id}`, { method: "DELETE" });
  notifier("Arrêt supprimé", "succes"); router();
}

/** Écran de préparation : quelles gammes tiennent dans la fenêtre d'arrêt. */
async function pagePreparerArret(arretId) {
  const d = await api(`/api/arrets/${arretId}/taches-realisables`);
  const a = d.arret;
  const taux = d.charge_pourcent;
  $("#page").innerHTML = `
    <h2 class="titre-page">Préparation de l'arrêt — ${h(a.machine_nom)}</h2>
    <p class="description">${h(a.libelle || "Arrêt")} du ${frDate(a.date_arret)},
      ${h(a.heure_debut)} → ${h(a.heure_fin)} — <b>${h(d.duree_disponible_texte)} disponibles</b></p>
    <div class="grille k4" style="margin-bottom:14px">
      <div class="indicateur bleu"><div class="valeur">${h(d.duree_disponible_texte)}</div>
        <div class="libelle">Temps disponible</div></div>
      <div class="indicateur ${taux > 100 ? "rouge" : taux > 85 ? "orange" : "vert"}">
        <div class="valeur">${h(d.total_retenu_texte)}</div>
        <div class="libelle">Travaux retenus (${taux} %)</div></div>
      <div class="indicateur jaune"><div class="valeur">${d.taches.length}</div>
        <div class="libelle">Gammes candidates</div></div>
      <div class="indicateur vert"><div class="valeur">${h(d.total_propose_texte)}</div>
        <div class="libelle">Proposition automatique</div></div>
    </div>
    <div class="barre-actions">
      <button class="principal" onclick="validerSelectionArret(${arretId})">
        ✅ Rattacher la sélection à l'arrêt</button>
      <button onclick="creerOTdepuisArret(${arretId})">📋 Créer l'ordre de travail</button>
      <button onclick="location.hash='/arrets'">← Retour aux arrêts</button>
    </div>
    <div class="carte">
      <h3>Gammes réalisables pendant cet arrêt</h3>
      <p class="mini">Les cases pré-cochées correspondent à la proposition automatique
        (les plus urgentes d'abord, dans la limite du temps disponible).</p>
      <div class="tableau-boite"><table><thead><tr>
        <th></th><th>Gamme</th><th>Opération</th><th>Échéance</th><th>Durée</th>
        <th>Compétence</th><th>Priorité</th>
      </tr></thead><tbody>${d.taches.map(t => `<tr class="${t.en_retard ? "ligne-retard" : ""}">
        <td><input type="checkbox" class="sel-tache" value="${t.planning_id}"
             ${t.deja_dans_arret || t.tient_dans_arret ? "checked" : ""}></td>
        <td><b>${h(t.code_gamme || "")}</b></td>
        <td>${h(t.nom)}${t.deja_dans_arret ? ' <span class="etiquette et-vert">déjà retenue</span>' : ""}</td>
        <td>${frDate(t.date_prevue)}${t.en_retard ? ' <span class="etiquette et-rouge">en retard</span>' : ""}</td>
        <td>${h(t.duree_texte)}</td>
        <td>${h(t.competence || "—")}</td>
        <td>${h(t.priorite)}</td>
      </tr>`).join("") || '<tr><td colspan="7" class="vide">Aucune gamme planifiée pour cette machine</td></tr>'}
      </tbody></table></div>
      <div class="mini" style="margin-top:8px" id="cumul-selection"></div>
    </div>`;
  const recalculer = () => {
    const ids = selectionArret();
    const total = d.taches.filter(t => ids.includes(t.planning_id))
      .reduce((s, t) => s + t.duree, 0);
    const dispo = d.duree_disponible;
    $("#cumul-selection").innerHTML =
      `Sélection : <b>${Math.floor(total / 60)} h ${String(total % 60).padStart(2, "0")}</b>
       sur ${h(d.duree_disponible_texte)} disponibles
       ${total > dispo ? '<span class="etiquette et-rouge">dépassement de la fenêtre</span>' : ""}`;
  };
  $$(".sel-tache").forEach(c => c.onchange = recalculer);
  recalculer();
}

const selectionArret = () =>
  $$(".sel-tache").filter(c => c.checked).map(c => parseInt(c.value));

async function validerSelectionArret(arretId) {
  const ids = selectionArret();
  if (!ids.length) { notifier("Sélectionnez au moins une gamme", "erreur"); return; }
  await api(`/api/arrets/${arretId}/affecter`, { json: { planning_ids: ids } });
  notifier(`${ids.length} gamme(s) rattachée(s) à l'arrêt`, "succes");
  pagePreparerArret(arretId);
}

async function creerOTdepuisArret(arretId) {
  const ids = selectionArret();
  if (!ids.length) { notifier("Sélectionnez au moins une gamme", "erreur"); return; }
  ouvrirModale("Créer l'ordre de travail", `
    <p class="mini">${ids.length} gamme(s) sélectionnée(s)</p>
    <div class="ligne-champs">
      ${champ("Responsable / intervenant", "responsable_id", "", "select", listeIntervenants())}
      ${champ("Priorité", "priorite", "normale", "select",
        [["critique", "Critique"], ["haute", "Haute"], ["normale", "Normale"], ["basse", "Basse"]])}
      ${champ("Commentaire", "commentaire", "", "textarea")}
    </div>`, [
    { texte: "Annuler" },
    { texte: "Créer l'OT", classe: "principal", action: async f => {
      const d = donneesFormulaire(f);
      const ot = await api("/api/ordres-travail", { json: {
        planning_ids: ids, arret_id: arretId,
        responsable_id: d.responsable_id ? parseInt(d.responsable_id) : null,
        priorite: d.priorite, commentaire: d.commentaire } });
      notifier(`Ordre de travail ${ot.numero} créé`, "succes");
      fermerModales();
      location.hash = "/ordres-travail";
    } },
  ]);
}

// --------------------------------------------------------------------------
// Ordres de travail (§19, §24)
// --------------------------------------------------------------------------
async function pageOrdresTravail(params) {
  const statut = params && params.get("statut") || "";
  const liste = await api("/api/ordres-travail" + (statut ? `?statut=${statut}` : ""));
  const etats = { ouvert: ["📋", "Ouvert", "et-bleu"], en_cours: ["🔧", "En cours", "et-orange"],
    termine: ["✅", "Terminé", "et-vert"], annule: ["❌", "Annulé", "et-gris"] };
  $("#page").innerHTML = `
    <h2 class="titre-page">Ordres de travail</h2>
    <p class="description">Regroupement des gammes en un ordre unique, imprimable pour l'atelier.</p>
    <div class="barre-actions">
      ${[["", "Tous"], ["ouvert", "Ouverts"], ["en_cours", "En cours"], ["termine", "Terminés"]]
        .map(([v, t]) => `<button class="${statut === v ? "principal" : ""}"
          onclick="location.hash='/ordres-travail${v ? "?statut=" + v : ""}'">${t}</button>`).join("")}
      <button onclick="location.hash='/arrets'">⏸️ Préparer depuis un arrêt</button>
    </div>
    <div class="carte">${liste.length ? `<div class="tableau-boite"><table><thead><tr>
      <th>N° OT</th><th>Date</th><th>Machine</th><th>Travaux</th><th>Durée estimée</th>
      <th>Responsable</th><th>État</th><th></th></tr></thead><tbody>
      ${liste.map(o => { const [i, t, c] = etats[o.statut] || etats.ouvert; return `<tr>
        <td><b>${h(o.numero)}</b></td><td>${frDate(o.date_prevue)}<div class="mini">
          ${h(o.heure_debut || "")} – ${h(o.heure_fin || "")}</div></td>
        <td>${h(o.machine_code ? o.machine_code + " " : "")}${h(o.machine_nom)}</td>
        <td>${o.nb_taches} gamme(s)</td><td>${h(o.duree_estimee_texte)}</td>
        <td>${h(o.responsable_nom || "—")}</td>
        <td><span class="etiquette ${c}">${i} ${t}</span></td>
        <td class="actions">
          <button class="petit principal" onclick="voirOT(${o.id})">Ouvrir</button>
          <button class="petit" onclick="window.open('/api/export/ordre-travail/${o.id}','_blank')">🖨️</button>
        </td></tr>`; }).join("")}</tbody></table></div>`
      : '<div class="vide">Aucun ordre de travail. Préparez un arrêt machine pour en créer un.</div>'}
    </div>`;
}

async function voirOT(otId) {
  const ot = await api(`/api/ordres-travail/${otId}`);
  $("#page").innerHTML = `
    <h2 class="titre-page">${h(ot.numero)}</h2>
    <p class="description">${h(ot.machine_code ? ot.machine_code + " — " : "")}${h(ot.machine_nom)}
      ${etiquetteCriticite(ot.criticite)}</p>
    <div class="barre-actions">
      <button class="principal" onclick="window.open('/api/export/ordre-travail/${ot.id}','_blank')">
        🖨️ Imprimer l'ordre de travail</button>
      <button onclick="modaleModifierOT(${ot.id})">✏️ Modifier</button>
      <button class="danger" onclick="supprimerOT(${ot.id})">🗑️ Supprimer</button>
      <button onclick="location.hash='/ordres-travail'">← Retour</button>
    </div>
    <div class="carte"><table class="fiche"><tbody>
      <tr><th>Date</th><td>${frDate(ot.date_prevue)}</td>
          <th>Horaire</th><td>${h(ot.heure_debut || "")} – ${h(ot.heure_fin || "")}</td></tr>
      <tr><th>Responsable</th><td>${h(ot.responsable_nom || "à désigner")}</td>
          <th>Priorité</th><td>${h(ot.priorite)}</td></tr>
      <tr><th>Arrêt machine</th><td>${h(ot.arret_libelle || "—")}</td>
          <th>Durée estimée</th><td><b>${h(ot.duree_totale_texte)}</b></td></tr>
      <tr><th>Nature des travaux</th><td colspan="3">${h((ot.types_travaux || []).join(", ") || "—")}</td></tr>
    </tbody></table></div>
    <div class="carte"><h3>Travaux (${ot.lignes.length})</h3>
      <div class="tableau-boite"><table><thead><tr>
        <th>Gamme</th><th>Opération</th><th>Type</th><th>Durée</th><th>État machine requis</th>
        <th>EPI</th><th>Intervenant</th><th>Statut</th></tr></thead><tbody>
      ${ot.lignes.map(l => `<tr>
        <td><b>${h(l.code_gamme || "")}</b></td><td>${h(l.nom)}</td>
        <td>${h(l.type_maintenance || "")}</td><td>${h(l.duree_texte)}</td>
        <td class="mini">${h(l.etat_machine_requis || "—")}</td>
        <td class="mini">${h(l.epi || "—")}</td>
        <td>${h(l.intervenant_nom || "—")}</td>
        <td>${etiquettePlanning(l.statut)}</td></tr>`).join("")}
      <tr><td colspan="3"><b>Total</b></td><td><b>${h(ot.duree_totale_texte)}</b></td>
        <td colspan="4"></td></tr></tbody></table></div></div>`;
}

function modaleModifierOT(otId) {
  api(`/api/ordres-travail/${otId}`).then(ot => {
    ouvrirModale(`Modifier ${ot.numero}`, `
      <div class="ligne-champs">
        ${champ("Date prévue", "date_prevue", ot.date_prevue, "date")}
        ${champ("Heure de début", "heure_debut", ot.heure_debut || "08:00", "time")}
        ${champ("Heure de fin", "heure_fin", ot.heure_fin || "", "time")}
        ${champ("Responsable", "responsable_id", ot.responsable_id || "", "select", listeIntervenants())}
        ${champ("Priorité", "priorite", ot.priorite, "select",
          [["critique", "Critique"], ["haute", "Haute"], ["normale", "Normale"], ["basse", "Basse"]])}
        ${champ("Statut", "statut", ot.statut, "select",
          [["ouvert", "Ouvert"], ["en_cours", "En cours"], ["termine", "Terminé"], ["annule", "Annulé"]])}
        ${champ("Commentaire", "commentaire", ot.commentaire || "", "textarea")}
      </div>`, [
      { texte: "Annuler" },
      { texte: "Enregistrer", classe: "principal", action: async f => {
        const d = donneesFormulaire(f);
        if (d.responsable_id) d.responsable_id = parseInt(d.responsable_id);
        await api(`/api/ordres-travail/${otId}`, { method: "PUT", json: d });
        notifier("Ordre de travail mis à jour", "succes");
        fermerModales(); voirOT(otId);
      } },
    ]);
  });
}

async function supprimerOT(otId) {
  if (!confirm("Supprimer cet ordre de travail ? Les gammes restent planifiées.")) return;
  await api(`/api/ordres-travail/${otId}`, { method: "DELETE" });
  notifier("Ordre de travail supprimé", "succes");
  location.hash = "/ordres-travail";
}

// --------------------------------------------------------------------------
// Charge des intervenants (§20) et compétences (§21)
// --------------------------------------------------------------------------
async function pageCharge(params) {
  const debut = (params && params.get("debut")) || aujourdhui();
  const d = await api(`/api/charge?debut=${debut}&jours=7`);
  const jourCourt = iso => {
    const j = new Date(iso + "T00:00:00");
    return ["DIM", "LUN", "MAR", "MER", "JEU", "VEN", "SAM"][j.getDay()] + " " + iso.slice(8, 10);
  };
  const decaler = n => {
    const j = new Date(debut + "T00:00:00"); j.setDate(j.getDate() + n);
    location.hash = `/charge?debut=${j.toISOString().slice(0, 10)}`;
  };
  window._decalerCharge = decaler;

  $("#page").innerHTML = `
    <h2 class="titre-page">Charge des intervenants</h2>
    <p class="description">Capacité de référence : ${Math.round(d.capacite_jour / 60)} h par jour et
      par personne. 🔴 surcharge · 🟠 charge élevée · 🟢 charge normale</p>
    <div class="barre-actions">
      <button onclick="_decalerCharge(-7)">← Semaine précédente</button>
      <button onclick="location.hash='/charge'">Aujourd'hui</button>
      <button onclick="_decalerCharge(7)">Semaine suivante →</button>
    </div>
    <div class="carte"><div class="tableau-boite"><table><thead><tr>
      <th>Intervenant</th>${d.dates.map(j => `<th>${jourCourt(j)}</th>`).join("")}
      <th>Total</th><th>Taux</th></tr></thead><tbody>
      ${d.intervenants.map(u => `<tr>
        <td><b>${h(u.nom)}</b><div class="mini">${h(u.role)}</div></td>
        ${u.jours.map(j => `<td class="charge-${j.niveau}">
          ${NIVEAUX_CHARGE[j.niveau]} ${j.minutes ? h(j.texte) : "—"}</td>`).join("")}
        <td><b>${h(u.total_texte)}</b></td>
        <td>${u.taux} %</td></tr>`).join("")}
      <tr><td><i>Non affecté</i></td>
        ${d.non_affecte.map(j => `<td class="${j.minutes ? "charge-elevee" : ""}">
          ${j.minutes ? h(j.texte) : "—"}</td>`).join("")}
        <td colspan="2">${d.total_non_affecte ? "à répartir" : ""}</td></tr>
    </tbody></table></div></div>
    <div class="carte"><h3>Compétences</h3>
      <p class="mini">Les compétences servent à proposer les bons intervenants pour chaque gamme.</p>
      <div id="zone-competences">Chargement…</div></div>`;

  const lignes = await Promise.all(d.intervenants.map(async u => {
    const comps = await api(`/api/utilisateurs/${u.intervenant_id}/competences`);
    return `<tr><td><b>${h(u.nom)}</b></td>
      <td>${comps.length ? comps.map(c =>
        `<span class="etiquette et-bleu">${h(c.competence)} (${h(c.niveau)})</span>`).join(" ")
        : '<span class="mini">aucune compétence renseignée</span>'}</td>
      <td class="actions"><button class="petit" onclick="modaleCompetences(${u.intervenant_id},
        '${h(u.nom).replace(/'/g, "\\'")}')">✏️ Modifier</button></td></tr>`;
  }));
  $("#zone-competences").innerHTML =
    `<div class="tableau-boite"><table><tbody>${lignes.join("")}</tbody></table></div>`;
}

async function modaleCompetences(utilisateurId, nom) {
  const actuelles = await api(`/api/utilisateurs/${utilisateurId}/competences`);
  const parNom = Object.fromEntries(actuelles.map(c => [c.competence, c.niveau]));
  ouvrirModale(`Compétences — ${nom}`, `
    <div>${COMPETENCES.map(c => `
      <div class="ligne-competence" style="display:flex;gap:10px;align-items:center;margin:4px 0">
        <label style="flex:1"><input type="checkbox" class="comp-case" value="${c}"
          ${parNom[c] ? "checked" : ""}> ${c}</label>
        <select class="comp-niveau" data-comp="${c}">
          ${["debutant", "confirme", "expert"].map(n =>
            `<option value="${n}" ${parNom[c] === n ? "selected" : ""}>${n}</option>`).join("")}
        </select>
      </div>`).join("")}</div>`, [
    { texte: "Annuler" },
    { texte: "Enregistrer", classe: "principal", action: async () => {
      const competences = $$(".comp-case").filter(c => c.checked).map(c => ({
        competence: c.value,
        niveau: $(`.comp-niveau[data-comp="${c.value}"]`).value }));
      await api(`/api/utilisateurs/${utilisateurId}/competences`,
        { method: "PUT", json: { competences } });
      notifier("Compétences enregistrées", "succes");
      fermerModales(); router();
    } },
  ]);
}

// --------------------------------------------------------------------------
// Plan annuel (§23)
// --------------------------------------------------------------------------
async function pagePlanAnnuel(params) {
  const annee = parseInt((params && params.get("annee")) || new Date().getFullYear());
  const d = await api(`/api/plan-annuel?annee=${annee}`);
  const cellule = c => {
    const classes = ["intensite-0", "intensite-1", "intensite-2", "intensite-3"];
    return `<td class="${classes[c.intensite]}" title="${c.nb} intervention(s) — ${h(c.texte)}">
      ${c.nb ? `<b>${c.nb}</b>` : ""}</td>`;
  };
  $("#page").innerHTML = `
    <h2 class="titre-page">Plan annuel de maintenance ${annee}</h2>
    <p class="description">Répartition mensuelle des interventions planifiées — permet de repérer
      les périodes surchargées.</p>
    <div class="barre-actions">
      <button onclick="location.hash='/plan-annuel?annee=${annee - 1}'">← ${annee - 1}</button>
      <button onclick="location.hash='/plan-annuel?annee=${annee + 1}'">${annee + 1} →</button>
      <button onclick="window.print()">🖨️ Imprimer</button>
    </div>
    <div class="carte"><div class="tableau-boite"><table class="plan-annuel"><thead><tr>
      <th>Machine</th>${d.mois.map(m => `<th>${m}</th>`).join("")}<th>Total</th></tr></thead>
      <tbody>${d.machines.map(m => `<tr>
        <td><b>${h(m.machine_code ? m.machine_code + " " : "")}${h(m.machine_nom)}</b>
          <div class="mini">${etiquetteCriticite(m.criticite)}</div></td>
        ${m.mois.map(cellule).join("")}
        <td><b>${m.total}</b><div class="mini">${h(m.total_texte)}</div></td></tr>`).join("")
      || `<tr><td colspan="14" class="vide">Aucune intervention planifiée en ${annee}</td></tr>`}
      </tbody>
      <tfoot><tr><th>Charge mensuelle</th>
        ${d.charge_mensuelle.map(c => `<th class="${c.surcharge ? "charge-surcharge" : ""}">
          ${c.nb || ""}<div class="mini">${c.minutes ? h(c.texte) : ""}</div></th>`).join("")}
        <th></th></tr></tfoot>
    </table></div></div>`;
}

// --------------------------------------------------------------------------
// KPI et écarts de temps (§31, §35)
// --------------------------------------------------------------------------
async function pageKPI(params) {
  const k = await api("/api/kpi");
  const e = await api("/api/ecarts-temps");
  const p = k.preventif;
  const carte = (classe, valeur, libelle) => `
    <div class="indicateur ${classe}"><div class="valeur">${valeur}</div>
      <div class="libelle">${libelle}</div></div>`;
  $("#page").innerHTML = `
    <h2 class="titre-page">KPI & écarts</h2>
    <p class="description">Période analysée : du ${frDate(k.debut)} au ${frDate(k.fin)}</p>

    <h3>Maintenance préventive</h3>
    <div class="grille k4" style="margin-bottom:16px">
      ${carte("vert", p.taux_realisation + " %", "Taux de réalisation")}
      ${carte("rouge", p.taux_retard + " %", "Taux de retard")}
      ${carte("bleu", p.prevues, "Tâches prévues")}
      ${carte("vert", p.realisees, "Tâches réalisées")}
      ${carte("orange", p.reportees, "Reportées")}
      ${carte("rouge", p.en_retard, "En retard")}
      ${carte("jaune", p.a_planifier, "À planifier")}
      ${carte("bleu", k.preventif_vs_correctif.part_preventif + " %", "Part du préventif")}
    </div>

    <h3>Temps prévu / temps réel</h3>
    <div class="grille k4" style="margin-bottom:16px">
      ${carte("bleu", h(k.temps.prevu_texte), "Temps prévu")}
      ${carte("orange", h(k.temps.reel_texte), "Temps réel")}
      ${carte(k.temps.ecart > 0 ? "rouge" : "vert",
        (k.temps.ecart >= 0 ? "+" : "−") + Math.abs(k.temps.ecart) + " min", "Écart total")}
      ${carte(k.temps.ecart_pourcent > 0 ? "rouge" : "vert", k.temps.ecart_pourcent + " %", "Écart relatif")}
    </div>
    ${e.par_gamme.length ? `<div class="carte">
      <h3>Gammes à revoir (§32 optimisation du plan)</h3>
      <div class="tableau-boite"><table><thead><tr>
        <th>Gamme</th><th>Opération</th><th>Machine</th><th>Prévu</th><th>Réel moyen</th>
        <th>Écart</th><th>Interventions</th><th>Recommandation</th></tr></thead><tbody>
      ${e.par_gamme.map(g => `<tr>
        <td><b>${h(g.code_gamme || "")}</b></td><td>${h(g.nom)}</td><td>${h(g.machine_nom)}</td>
        <td>${h(g.duree_prevue_texte)}</td><td>${h(g.moyenne_reelle_texte)}</td>
        <td class="${g.ecart_moyen > 0 ? "et-rouge" : "et-vert"}">
          ${g.ecart_moyen >= 0 ? "+" : "−"}${Math.abs(g.ecart_moyen)} min (${g.ecart_pourcent} %)</td>
        <td>${g.nb}</td>
        <td>${g.recommandation ? `<button class="petit principal"
             onclick="appliquerTempsStandard(${g.tache_id}, ${g.moyenne_reelle})">
             ⚙️ ${h(g.recommandation)}</button>` : "—"}</td></tr>`).join("")}
      </tbody></table></div></div>` : ""}

    <h3>Anomalies</h3>
    <div class="grille k4" style="margin-bottom:16px">
      ${carte("bleu", k.anomalies.total, "Total sur la période")}
      ${carte("rouge", k.anomalies.critiques, "Critiques ouvertes")}
      ${carte("orange", k.anomalies.ouvertes, "Ouvertes")}
      ${carte("vert", k.anomalies.resolues, "Résolues")}
    </div>

    <div class="carte"><h3>Par machine</h3>
      <div class="tableau-boite"><table><thead><tr>
        <th>Machine</th><th>Criticité</th><th>Interventions</th><th>Pannes</th>
        <th>Temps d'arrêt</th></tr></thead><tbody>
      ${k.machines.map(m => `<tr><td>${h(m.code ? m.code + " " : "")}${h(m.nom)}</td>
        <td>${etiquetteCriticite(m.criticite)}</td><td>${m.nb_interventions}</td>
        <td>${m.nb_pannes}</td><td>${h(m.temps_arret_texte)}</td></tr>`).join("")}
      </tbody></table></div></div>`;
}

async function appliquerTempsStandard(tacheId, minutes) {
  if (!confirm(`Retenir ${minutes} min comme durée interne pour cette gamme ?\n`
    + "La durée constructeur reste conservée séparément.")) return;
  await api(`/api/taches/${tacheId}`, { method: "PUT", json: {
    duree_interne: minutes,
    justification: "Ajustement d'après l'écart constaté entre temps prévu et temps réel" } });
  notifier("Durée interne mise à jour", "succes");
  router();
}

// ==========================================================================
// ESPACE TECHNICIEN (§22, §23, §26, §36, §51)
// ==========================================================================

const MOTIFS_NON_REALISATION = [
  ["machine_indisponible", "Machine indisponible"],
  ["piece_indisponible", "Pièce indisponible"],
  ["manque_de_temps", "Manque de temps"],
  ["probleme_securite", "Problème de sécurité"],
  ["panne", "Panne"],
  ["acces_impossible", "Accès impossible"],
  ["autre", "Autre"],
];

const STATUTS_OT = {
  ouvert: ["📋", "Ouvert", "et-bleu"], en_cours: ["🔧", "En cours", "et-orange"],
  termine: ["✅", "Terminé", "et-vert"], annule: ["❌", "Annulé", "et-gris"],
};

async function pageMonEspace() {
  const d = await api("/api/mon-espace");
  const i = d.indicateurs;
  const carte = (classe, valeur, libelle, lien) => `
    <div class="indicateur ${classe} ${lien ? "cliquable" : ""}"
      ${lien ? `onclick="location.hash='${lien}'"` : ""}>
      <div class="valeur">${valeur}</div><div class="libelle">${libelle}</div></div>`;

  $("#page").innerHTML = `
    <h2 class="titre-page">Bonjour ${h(UTILISATEUR.nom)}</h2>
    <p class="description">Vos travaux du ${frDate(aujourdhui())}</p>
    <div class="grille k4" style="margin-bottom:16px">
      ${carte("orange", i.aujourdhui, "🔔 À réaliser aujourd'hui", "/mes-interventions")}
      ${carte("bleu", i.en_cours, "🔧 En cours", "/mes-interventions")}
      ${carte("vert", i.terminees, "✅ Terminées aujourd'hui", "/mon-historique")}
      ${carte("rouge", i.en_retard, "⏰ En retard", "/mon-planning")}
      ${carte("jaune", i.cette_semaine, "📅 Cette semaine", "/mon-planning")}
      ${carte("rouge", i.anomalies_ouvertes, "⚠️ Mes anomalies ouvertes", "/mes-anomalies")}
    </div>

    <div class="carte"><h3>Mes ordres de travail (${d.ordres_travail.length})</h3>
      ${d.ordres_travail.length ? d.ordres_travail.map(o => `
        <div class="carte-ot">
          <div class="corps">
            <div class="titre-ot"><b>${h(o.numero)}</b> — ${h(o.machine_nom)}
              ${etiquetteCriticite(o.criticite)}</div>
            <div class="mini">${frDate(o.date_prevue)} · ${h(o.heure_debut || "")}–${h(o.heure_fin || "")}
              · ${o.nb_taches} tâche(s) · ${h(o.duree_estimee_texte)}
              ${o.localisation ? " · " + h(o.localisation) : ""}</div>
            <div class="barre-avancement"><div style="width:${o.avancement}%"></div></div>
          </div>
          <button class="principal" onclick="ouvrirMonOT(${o.id})">OUVRIR</button>
        </div>`).join("")
      : '<div class="vide">Aucun ordre de travail en cours ne vous est attribué</div>'}
    </div>

    ${d.retards.length ? `<div class="carte"><h3>⏰ En retard (${d.retards.length})</h3>
      <div class="tableau-boite"><table><tbody>${d.retards.map(r => `<tr>
        <td>${frDate(r.date_prevue)}</td><td><b>${h(r.code_gamme || "")}</b></td>
        <td>${h(r.tache_nom)}</td><td>${h(r.machine_nom)}</td>
        <td class="actions"><button class="petit principal"
          onclick="demarrerDepuisPlanning(${r.id})">Démarrer</button></td></tr>`).join("")}
      </tbody></table></div></div>` : ""}

    ${d.anomalies.length ? `<div class="carte"><h3>⚠️ Mes anomalies ouvertes</h3>
      <div class="tableau-boite"><table><tbody>${d.anomalies.map(a => `<tr>
        <td>${frDate(a.date_detection)}</td><td>${h(a.machine_nom)}</td>
        <td>${h(a.composant || "")}</td><td>${h(a.description)}</td>
        <td>${etiquetteGravite(a.gravite)}</td></tr>`).join("")}
      </tbody></table></div></div>` : ""}`;
}

function etiquetteGravite(g) {
  const gravites = { critique: ["🔴", "Critique", "et-rouge"], haute: ["🟠", "Haute", "et-orange"],
    moyenne: ["🟡", "Moyenne", "et-jaune"], faible: ["🟢", "Faible", "et-vert"] };
  const [i, t, c] = gravites[g] || ["⚪", g || "—", "et-gris"];
  return `<span class="etiquette ${c}">${i} ${t}</span>`;
}

async function pageMesInterventions(params) {
  const tous = params && params.get("tous") === "1";
  const liste = await api(`/api/mes-interventions${tous ? "?tous=true" : ""}`);
  $("#page").innerHTML = `
    <h2 class="titre-page">Mes interventions</h2>
    <p class="description">Les ordres de travail que le bureau des méthodes vous a attribués
      apparaissent ici automatiquement.</p>
    <div class="barre-actions">
      <button class="${tous ? "" : "principal"}" onclick="location.hash='/mes-interventions'">En cours</button>
      <button class="${tous ? "principal" : ""}" onclick="location.hash='/mes-interventions?tous=1'">Tous</button>
    </div>
    ${liste.length ? liste.map(o => { const [ic, tx, cl] = STATUTS_OT[o.statut] || STATUTS_OT.ouvert;
      return `<div class="carte carte-ot">
        <div class="corps">
          <div class="titre-ot"><b>${h(o.numero)}</b> — ${h(o.machine_code ? o.machine_code + " " : "")}${h(o.machine_nom)}
            <span class="etiquette ${cl}">${ic} ${tx}</span> ${etiquetteCriticite(o.criticite)}</div>
          <div class="mini">${frDate(o.date_prevue)} · ${h(o.heure_debut || "")}–${h(o.heure_fin || "")}
            · ${o.nb_taches} tâche(s) · durée estimée ${h(o.duree_estimee_texte)}
            ${o.atelier ? " · " + h(o.atelier) : ""}${o.localisation ? " · " + h(o.localisation) : ""}</div>
          <div class="barre-avancement"><div style="width:${o.avancement}%"></div></div>
          <div class="mini">${o.nb_realisees}/${o.nb_taches} tâche(s) terminée(s)</div>
        </div>
        <div class="actions-ot">
          <button class="principal" onclick="ouvrirMonOT(${o.id})">OUVRIR</button>
          <button class="petit" onclick="window.open('/api/export/ordre-travail/${o.id}','_blank')">🖨️</button>
        </div>
      </div>`; }).join("")
    : '<div class="carte"><div class="vide">Aucun ordre de travail ne vous est attribué</div></div>'}`;
}

/** Vue technicien d'un OT : machine, sécurité, gammes et checklists (§24). */
async function ouvrirMonOT(otId) {
  const ot = await api(`/api/ordres-travail/${otId}`);
  const securites = ot.lignes.filter(l => l.consigne_securite || l.epi);
  $("#page").innerHTML = `
    <h2 class="titre-page">${h(ot.numero)}</h2>
    <p class="description">${h(ot.machine_code ? ot.machine_code + " — " : "")}${h(ot.machine_nom)}
      ${etiquetteCriticite(ot.criticite)} · ${frDate(ot.date_prevue)}
      · ${h(ot.heure_debut || "")}–${h(ot.heure_fin || "")}</p>

    ${securites.length ? `<div class="carte encadre-securite">
      <h3>🦺 Sécurité — à lire avant de commencer</h3>
      ${securites.map(l => `<div style="margin-bottom:6px">
        <b>${h(l.code_gamme || "")}</b> ${l.epi ? `— <b>EPI :</b> ${h(l.epi)}` : ""}
        ${l.etat_machine_requis ? `— <b>État machine :</b> ${h(l.etat_machine_requis)}` : ""}
        ${l.consigne_securite ? `<div class="mini">${h(l.consigne_securite)}</div>` : ""}
      </div>`).join("")}</div>` : ""}

    <div class="carte"><h3>Travaux à réaliser (${ot.lignes.length})</h3>
      <div class="tableau-boite"><table><thead><tr>
        <th>Gamme</th><th>Opération</th><th>Durée</th><th>Matériel</th><th>Statut</th><th></th>
      </tr></thead><tbody>${ot.lignes.map(l => `<tr>
        <td><b>${h(l.code_gamme || "")}</b></td>
        <td>${h(l.nom)}<div class="mini">${h(l.type_maintenance || "")}</div></td>
        <td>${h(l.duree_texte)}</td>
        <td class="mini">${h(l.materiel || "—")}</td>
        <td>${etiquettePlanning(l.statut)}</td>
        <td class="actions">
          ${l.statut === "realisee" ? "✅"
            : `<button class="petit principal" onclick="demarrerDepuisPlanning(${l.planning_id})">
                 ▶️ Réaliser</button>
               <button class="petit danger" onclick="modaleNonRealisee(${l.planning_id})">
                 ⛔ Non réalisée</button>`}
        </td></tr>`).join("")}</tbody></table></div>
    </div>
    <div class="barre-actions">
      <button onclick="window.open('/api/export/ordre-travail/${ot.id}','_blank')">🖨️ Imprimer</button>
      <button onclick="location.hash='/mes-interventions'">← Retour à mes interventions</button>
    </div>`;
}

async function demarrerDepuisPlanning(planningId) {
  try {
    const r = await api("/api/interventions/demarrer", { json: { planning_id: planningId } });
    location.hash = `/interventions?id=${r.id}`;
  } catch (e) { /* notification déjà affichée */ }
}

/** §26 : motif normalisé + commentaire obligatoire. */
function modaleNonRealisee(planningId) {
  ouvrirModale("⛔ Tâche non réalisée", `
    <p class="mini">Indiquez pourquoi la tâche n'a pas pu être réalisée. Le bureau des
      méthodes en sera informé et pourra la replanifier.</p>
    <div class="ligne-champs">
      ${champ("Motif", "motif", "machine_indisponible", "select", MOTIFS_NON_REALISATION)}
      ${champ("Commentaire (obligatoire)", "commentaire", "", "textarea")}
    </div>`, [
    { texte: "Annuler" },
    { texte: "Enregistrer", classe: "principal danger", action: async f => {
      const d = donneesFormulaire(f);
      if (!d.commentaire || d.commentaire.trim().length < 3) {
        notifier("Le commentaire est obligatoire", "erreur"); return false;
      }
      await api(`/api/planning/${planningId}/non-realisee`, { json: {
        motif: d.motif, commentaire: d.commentaire } });
      notifier("Tâche déclarée non réalisée — le bureau des méthodes est informé", "succes");
      fermerModales(); router();
    } },
  ]);
}

async function pageMonPlanning() {
  const liste = await api("/api/mon-planning");
  $("#page").innerHTML = `
    <h2 class="titre-page">Mon planning</h2>
    <p class="description">Vos interventions des 30 prochains jours</p>
    <div class="carte">${liste.length ? `<div class="tableau-boite"><table><thead><tr>
      <th>Date</th><th>Heure</th><th>OT</th><th>Gamme</th><th>Opération</th><th>Machine</th>
      <th>Durée</th><th>Statut</th><th></th></tr></thead><tbody>
      ${liste.map(o => `<tr class="${o.date_prevue < aujourdhui() && o.statut === "planifiee" ? "ligne-retard" : ""}">
        <td>${frDate(o.date_prevue)}</td><td>${h(o.heure_prevue || "")}</td>
        <td>${h(o.numero_ot || "—")}</td><td><b>${h(o.code_gamme || "")}</b></td>
        <td>${h(o.tache_nom)}</td>
        <td>${h(o.machine_nom)}${o.localisation ? `<div class="mini">${h(o.localisation)}</div>` : ""}</td>
        <td>${h(o.duree_texte)}</td><td>${etiquettePlanning(o.statut)}</td>
        <td class="actions">${["planifiee", "en_attente", "en_cours"].includes(o.statut) ? `
          <button class="petit principal" onclick="demarrerDepuisPlanning(${o.id})">▶️</button>
          <button class="petit danger" onclick="modaleNonRealisee(${o.id})">⛔</button>` : ""}
        </td></tr>`).join("")}</tbody></table></div>`
      : '<div class="vide">Aucune intervention planifiée</div>'}</div>`;
}

async function pageMesAnomalies() {
  const liste = await api("/api/mes-anomalies");
  $("#page").innerHTML = `
    <h2 class="titre-page">Mes anomalies</h2>
    <p class="description">Anomalies que vous avez déclarées</p>
    <div class="barre-actions">
      <button class="principal danger" onclick="modaleAnomalie()">⚠️ Déclarer une anomalie</button>
    </div>
    <div class="carte">${liste.length ? `<div class="tableau-boite"><table><thead><tr>
      <th>Date</th><th>Machine</th><th>Composant</th><th>Description</th><th>Gravité</th>
      <th>État</th></tr></thead><tbody>
      ${liste.map(a => `<tr><td>${frDate(a.date_detection)}</td>
        <td>${h(a.machine_nom)}</td><td>${h(a.composant || "")}</td>
        <td>${h(a.description)}</td><td>${etiquetteGravite(a.gravite)}</td>
        <td>${h(a.etat)}</td></tr>`).join("")}</tbody></table></div>`
      : '<div class="vide">Aucune anomalie déclarée</div>'}</div>`;
}

async function pageMonHistorique() {
  const liste = await api("/api/mon-historique");
  const resultats = { conforme: ["✅", "Conforme", "et-vert"],
    conforme_observation: ["⚠️", "Avec observation", "et-orange"],
    non_conforme: ["❌", "Non conforme", "et-rouge"],
    non_realisee: ["⛔", "Non réalisée", "et-gris"] };
  $("#page").innerHTML = `
    <h2 class="titre-page">Mon historique</h2>
    <p class="description">Vos interventions terminées</p>
    <div class="carte">${liste.length ? `<div class="tableau-boite"><table><thead><tr>
      <th>Date</th><th>OT</th><th>Gamme</th><th>Opération</th><th>Machine</th>
      <th>Durée réelle</th><th>Résultat</th></tr></thead><tbody>
      ${liste.map(i => { const [ic, tx, cl] = resultats[i.resultat] || ["", i.resultat || "", "et-gris"];
        return `<tr><td>${frDate(i.date_intervention)}</td><td>${h(i.numero_ot || "—")}</td>
        <td><b>${h(i.code_gamme || "")}</b></td><td>${h(i.tache_nom || "")}</td>
        <td>${h(i.machine_nom)}</td><td>${minutes(i.duree_reelle)}</td>
        <td><span class="etiquette ${cl}">${ic} ${tx}</span></td></tr>`; }).join("")}
      </tbody></table></div>` : '<div class="vide">Aucune intervention terminée</div>'}</div>`;
}

// ==========================================================================
// NOTIFICATIONS (§34) et JOURNAL D'AUDIT (§42)
// ==========================================================================

let TIMER_NOTIFICATIONS = null;

async function rafraichirNotifications() {
  if (!UTILISATEUR) return;
  try {
    const d = await api("/api/notifications?non_lues=true");
    const badge = $("#badge-notifications");
    if (!badge) return;
    badge.textContent = d.non_lues;
    badge.style.display = d.non_lues ? "inline-block" : "none";
  } catch (e) { /* silencieux */ }
}

async function ouvrirNotifications() {
  const d = await api("/api/notifications");
  ouvrirModale(`🔔 Notifications (${d.non_lues} non lue(s))`, `
    <div class="liste-notifications">${d.notifications.length ? d.notifications.map(n => `
      <div class="notification-ligne ${n.lue ? "" : "non-lue"} grav-${n.gravite}"
           onclick="allerNotification(${n.id}, '${n.lien || ""}')">
        <div class="icone">${n.icone}</div>
        <div class="corps"><b>${h(n.titre)}</b>
          <div class="mini">${h(n.message || "")}</div>
          <div class="mini">${h(String(n.date_creation).replace("T", " ").slice(0, 16))}</div>
        </div>
      </div>`).join("") : '<div class="vide">Aucune notification</div>'}</div>`, [
    { texte: "Fermer" },
    { texte: "Tout marquer comme lu", classe: "principal", action: async () => {
      await api("/api/notifications/tout-lu", { method: "POST" });
      await rafraichirNotifications();
      fermerModales();
    } },
  ]);
}

async function allerNotification(id, lien) {
  await api(`/api/notifications/${id}/lue`, { method: "POST" });
  await rafraichirNotifications();
  fermerModales();
  if (lien) location.hash = lien;
}

async function pageAudit(params) {
  const type = (params && params.get("type_objet")) || "";
  const lignes = await api("/api/audit" + (type ? `?type_objet=${type}` : ""));
  const types = ["", "tache", "machine", "manuel", "planning", "intervention", "anomalie",
    "ordre_travail", "arret", "utilisateur"];
  $("#page").innerHTML = `
    <h2 class="titre-page">Journal d'audit</h2>
    <p class="description">Toutes les actions importantes sont tracées : qui, quand, quoi,
      ancienne et nouvelle valeur (§42).</p>
    <div class="barre-actions">${types.map(t =>
      `<button class="${type === t ? "principal" : ""}"
        onclick="location.hash='/audit${t ? "?type_objet=" + t : ""}'">${t || "Tout"}</button>`).join("")}
    </div>
    <div class="carte"><div class="tableau-boite"><table><thead><tr>
      <th>Date et heure</th><th>Utilisateur</th><th>Objet</th><th>N°</th><th>Action</th>
      <th>Détail</th></tr></thead><tbody>
      ${lignes.map(l => `<tr>
        <td>${h(String(l.date_evenement).replace("T", " ").slice(0, 19))}</td>
        <td>${h(l.utilisateur_nom || "système")}</td>
        <td>${h(l.type_objet)}</td><td>${l.objet_id || ""}</td>
        <td><span class="etiquette et-bleu">${h(l.action)}</span></td>
        <td class="mini">${h(l.details || "")}</td></tr>`).join("")
      || '<tr><td colspan="6" class="vide">Aucune trace</td></tr>'}
    </tbody></table></div></div>`;
}
