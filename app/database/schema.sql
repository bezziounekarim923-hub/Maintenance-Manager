-- Schéma de la base de données Maintenance Manager (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS utilisateurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    identifiant TEXT NOT NULL UNIQUE,
    mot_de_passe TEXT NOT NULL,          -- hash pbkdf2
    role TEXT NOT NULL DEFAULT 'intervenant', -- administrateur | responsable | intervenant
    email TEXT,
    telephone TEXT,
    matricule TEXT,
    service TEXT,
    atelier TEXT,
    habilitations TEXT,
    disponibilite TEXT NOT NULL DEFAULT 'disponible', -- disponible|absent|conge|formation
    actif INTEGER NOT NULL DEFAULT 1,
    date_creation TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS machines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL,
    reference TEXT,
    marque TEXT,
    modele TEXT,
    numero_serie TEXT,
    numero_interne TEXT,
    site TEXT,
    atelier TEXT,
    ligne_production TEXT,
    code TEXT,                           -- code machine (ex: M001)
    designation TEXT,
    localisation TEXT,
    fabricant TEXT,
    criticite TEXT NOT NULL DEFAULT 'moyenne', -- §5 : critique|haute|moyenne|faible
    date_mise_en_service TEXT,
    etat TEXT NOT NULL DEFAULT 'en_service', -- en_service|maintenance|arret_planifie|en_panne|hors_service
    photo TEXT,
    commentaire TEXT,
    actif INTEGER NOT NULL DEFAULT 1,    -- suppression logique (§43)
    date_creation TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS manuels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER REFERENCES machines(id) ON DELETE SET NULL,
    nom TEXT NOT NULL,
    fabricant TEXT,
    version TEXT,
    date_document TEXT,
    numero_document TEXT,
    langue TEXT DEFAULT 'fr',
    fichier TEXT NOT NULL,               -- chemin relatif dans data/manuels
    nb_pages INTEGER,
    actif INTEGER NOT NULL DEFAULT 1,    -- version active pour la génération des tâches
    date_import TEXT NOT NULL DEFAULT (datetime('now')),
    importe_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS compteurs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    nom TEXT NOT NULL,                   -- Heures de fonctionnement, Mètres produits...
    unite TEXT NOT NULL,                 -- h, m, cycles, coupes
    valeur_actuelle REAL NOT NULL DEFAULT 0,
    date_maj TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS releves_compteur (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    compteur_id INTEGER NOT NULL REFERENCES compteurs(id) ON DELETE CASCADE,
    valeur REAL NOT NULL,
    date_releve TEXT NOT NULL DEFAULT (datetime('now')),
    utilisateur_id INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL
);

-- Tâches de maintenance (préventive ou corrective)
CREATE TABLE IF NOT EXISTS taches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    manuel_id INTEGER REFERENCES manuels(id) ON DELETE SET NULL,
    numero_fiche TEXT,                   -- N° de maintenance dans le manuel (ex: 47)
    code_gamme TEXT,                     -- code de la gamme de maintenance (ex: GM-0047)
    nom TEXT NOT NULL,
    type_maintenance TEXT,               -- Nettoyage, Contrôle, Graissage, Remplacement...
    categorie TEXT NOT NULL DEFAULT 'preventive', -- preventive | corrective | urgente
    -- Fréquence
    frequence_type TEXT NOT NULL DEFAULT 'calendaire', -- calendaire|compteur|conditionnelle|ponctuelle
    frequence_valeur REAL,               -- 7, 30, 1500 ...
    frequence_unite TEXT,                -- jours|mois|heures|metres|cycles|coupes
    frequence_texte TEXT,                -- texte brut issu du manuel
    condition_declenchement TEXT,        -- après anomalie / selon état / selon mesure
    compteur_id INTEGER REFERENCES compteurs(id) ON DELETE SET NULL,
    duree_prevue INTEGER,                -- minutes (donnée constructeur)
    nb_intervenants INTEGER NOT NULL DEFAULT 1,
    competence TEXT,                     -- mecanique|electrique|hydraulique|pneumatique|automatisme|instrumentation|autre
    -- Règle interne de l'entreprise (distincte de la recommandation constructeur, cf. §41)
    frequence_interne_valeur REAL,
    frequence_interne_unite TEXT,
    duree_interne INTEGER,               -- minutes retenues par le bureau des méthodes
    jour_prefere TEXT,                   -- lundi|mardi|... : jour d'arrêt hebdomadaire
    regle_interne TEXT,                  -- description de la règle interne
    justification TEXT,                  -- justification d'une modification / suppression
    etat_machine_requis TEXT,
    materiel TEXT,
    epi TEXT,
    personnel TEXT,
    instructions TEXT,
    consigne_securite TEXT,
    securite_obligatoire INTEGER NOT NULL DEFAULT 0,
    priorite TEXT NOT NULL DEFAULT 'normale', -- basse|normale|haute|critique
    page_source INTEGER,
    statut TEXT NOT NULL DEFAULT 'proposee', -- proposee|validee|refusee|archivee
    origine TEXT NOT NULL DEFAULT 'manuelle', -- extraction|manuelle
    derniere_execution TEXT,
    derniere_valeur_compteur REAL,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    validee_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    date_validation TEXT
);

CREATE TABLE IF NOT EXISTS etapes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tache_id INTEGER NOT NULL REFERENCES taches(id) ON DELETE CASCADE,
    ordre INTEGER NOT NULL DEFAULT 1,
    description TEXT NOT NULL,
    mesure_nom TEXT,                     -- ex: Rugosité
    mesure_unite TEXT,                   -- µm
    mesure_min REAL,
    mesure_max REAL,
    mesure_limite REAL,
    mesure_limite_type TEXT DEFAULT 'min'   -- min : valeur >= limite ; max : valeur <= limite
);

-- Planning : occurrences planifiées d'une tâche
CREATE TABLE IF NOT EXISTS planning (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tache_id INTEGER NOT NULL REFERENCES taches(id) ON DELETE CASCADE,
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    date_prevue TEXT NOT NULL,           -- YYYY-MM-DD
    heure_prevue TEXT DEFAULT '08:00',
    intervenant_id INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    seuil_compteur REAL,                 -- échéance compteur si fréquence compteur
    date_initiale TEXT,                  -- date d'origine conservée en cas de report (§27)
    motif_report TEXT,
    reporte_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    date_report TEXT,
    arret_id INTEGER REFERENCES arrets(id) ON DELETE SET NULL,
    ordre_travail_id INTEGER REFERENCES ordres_travail(id) ON DELETE SET NULL,
    statut TEXT NOT NULL DEFAULT 'planifiee',
    -- brouillon|planifiee|en_attente|en_cours|realisee|non_realisee|reportee|annulee|bloquee
    motif_non_realisation TEXT,          -- machine_indisponible|piece_indisponible|...
    commentaire_non_realisation TEXT,
    priorite TEXT NOT NULL DEFAULT 'normale',
    commentaire TEXT,
    date_creation TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS interventions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    planning_id INTEGER REFERENCES planning(id) ON DELETE SET NULL,
    tache_id INTEGER REFERENCES taches(id) ON DELETE SET NULL,
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    intervenant_id INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    date_intervention TEXT NOT NULL,
    heure_debut TEXT,
    heure_fin TEXT,
    duree_reelle INTEGER,                -- minutes
    valeur_compteur REAL,
    resultat TEXT,                       -- conforme|non_conforme|conforme_observation|non_realisee
    motif_non_realisation TEXT,
    commentaire_non_realisation TEXT,
    observations TEXT,
    signature TEXT,
    consigne_lue INTEGER NOT NULL DEFAULT 0,
    valide_responsable INTEGER NOT NULL DEFAULT 0,
    validee_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    date_validation TEXT,
    date_creation TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS checklist_resultats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    intervention_id INTEGER NOT NULL REFERENCES interventions(id) ON DELETE CASCADE,
    etape_id INTEGER REFERENCES etapes(id) ON DELETE SET NULL,
    ordre INTEGER NOT NULL DEFAULT 1,
    description TEXT NOT NULL,
    etat TEXT NOT NULL DEFAULT 'non_realisee', -- non_realisee|realisee|anomalie
    motif_non_realisation TEXT,
    date_validation TEXT,                -- horodatage de la validation de l'étape (§25)
    validee_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    valeur_mesuree REAL,
    resultat_mesure TEXT,                -- ok|hors_limite
    commentaire TEXT
);

CREATE TABLE IF NOT EXISTS anomalies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    tache_id INTEGER REFERENCES taches(id) ON DELETE SET NULL,
    intervention_id INTEGER REFERENCES interventions(id) ON DELETE SET NULL,
    composant TEXT,
    description TEXT NOT NULL,
    gravite TEXT NOT NULL DEFAULT 'mineure', -- critique|majeure|mineure
    action_corrective TEXT,
    responsable_id INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    etat TEXT NOT NULL DEFAULT 'ouverte', -- ouverte|en_cours|resolue
    date_detection TEXT NOT NULL DEFAULT (datetime('now')),
    date_resolution TEXT,
    declaree_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS pieces_jointes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_parent TEXT NOT NULL,           -- intervention|anomalie|machine
    parent_id INTEGER NOT NULL,
    type_fichier TEXT NOT NULL DEFAULT 'photo', -- photo|document
    categorie TEXT NOT NULL DEFAULT 'autre',    -- avant|apres|anomalie|autre
    nom TEXT NOT NULL,
    fichier TEXT NOT NULL,
    date_ajout TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS historique (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date_evenement TEXT NOT NULL DEFAULT (datetime('now')),
    utilisateur_id INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    type_objet TEXT NOT NULL,
    objet_id INTEGER,
    action TEXT NOT NULL,
    details TEXT
);

-- Arrêts machine planifiés : fenêtres pendant lesquelles les travaux sont possibles (§18)
CREATE TABLE IF NOT EXISTS arrets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    libelle TEXT,
    date_arret TEXT NOT NULL,            -- YYYY-MM-DD
    heure_debut TEXT NOT NULL DEFAULT '08:00',
    heure_fin TEXT NOT NULL DEFAULT '16:00',
    type_arret TEXT NOT NULL DEFAULT 'planifie', -- planifie|hebdomadaire|production|exceptionnel
    commentaire TEXT,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    cree_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL
);

-- Ordres de travail : regroupement de plusieurs gammes sur un même créneau (§19, §24)
CREATE TABLE IF NOT EXISTS ordres_travail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero TEXT NOT NULL UNIQUE,         -- OT-2026-00125
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    arret_id INTEGER REFERENCES arrets(id) ON DELETE SET NULL,
    date_prevue TEXT NOT NULL,
    heure_debut TEXT DEFAULT '08:00',
    heure_fin TEXT,
    responsable_id INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    priorite TEXT NOT NULL DEFAULT 'normale',
    statut TEXT NOT NULL DEFAULT 'ouvert', -- ouvert|en_cours|termine|annule
    duree_estimee INTEGER,               -- minutes (somme des gammes)
    commentaire TEXT,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    cree_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL
);

-- Compétences des intervenants (§21)
CREATE TABLE IF NOT EXISTS competences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur_id INTEGER NOT NULL REFERENCES utilisateurs(id) ON DELETE CASCADE,
    competence TEXT NOT NULL,
    niveau TEXT NOT NULL DEFAULT 'confirme', -- debutant|confirme|expert
    UNIQUE(utilisateur_id, competence)
);

-- Maintenance corrective : déclaration de panne (§42)
CREATE TABLE IF NOT EXISTS pannes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    machine_id INTEGER NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    description TEXT NOT NULL,
    composant TEXT,
    gravite TEXT NOT NULL DEFAULT 'majeure',
    diagnostic TEXT,
    reparation TEXT,
    arret_production INTEGER NOT NULL DEFAULT 0,   -- minutes d'arrêt
    intervention_id INTEGER REFERENCES interventions(id) ON DELETE SET NULL,
    statut TEXT NOT NULL DEFAULT 'declaree', -- declaree|diagnostic|en_reparation|reparee|validee
    date_declaration TEXT NOT NULL DEFAULT (datetime('now')),
    date_reparation TEXT,
    declaree_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL,
    validee_par INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL
);

-- Pièces de rechange (§43)
CREATE TABLE IF NOT EXISTS pieces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reference TEXT NOT NULL,
    designation TEXT NOT NULL,
    stock REAL NOT NULL DEFAULT 0,
    seuil_minimum REAL NOT NULL DEFAULT 0,
    unite TEXT DEFAULT 'u',
    emplacement TEXT,
    UNIQUE(reference)
);

CREATE TABLE IF NOT EXISTS pieces_taches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tache_id INTEGER NOT NULL REFERENCES taches(id) ON DELETE CASCADE,
    piece_id INTEGER NOT NULL REFERENCES pieces(id) ON DELETE CASCADE,
    quantite REAL NOT NULL DEFAULT 1,
    UNIQUE(tache_id, piece_id)
);

-- Notifications internes (§34) : le bureau des méthodes et les techniciens sont
-- informés dans l'application, sans envoi manuel de fichiers.
CREATE TABLE IF NOT EXISTS notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    destinataire_id INTEGER REFERENCES utilisateurs(id) ON DELETE CASCADE,
    destinataire_role TEXT,              -- diffusion à un rôle entier (ex: responsable)
    type TEXT NOT NULL,                  -- ot_attribue|intervention_terminee|tache_non_realisee|
                                         -- anomalie|anomalie_critique|retard|report
    titre TEXT NOT NULL,
    message TEXT,
    lien TEXT,                           -- route de l'interface (#/ordres-travail)
    objet_type TEXT,
    objet_id INTEGER,
    gravite TEXT NOT NULL DEFAULT 'info', -- info|attention|critique
    lue INTEGER NOT NULL DEFAULT 0,
    date_creation TEXT NOT NULL DEFAULT (datetime('now')),
    date_lecture TEXT,
    emetteur_id INTEGER REFERENCES utilisateurs(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS parametres (
    cle TEXT PRIMARY KEY,
    valeur TEXT
);

CREATE INDEX IF NOT EXISTS idx_planning_date ON planning(date_prevue, statut);
CREATE INDEX IF NOT EXISTS idx_taches_machine ON taches(machine_id, statut);
CREATE INDEX IF NOT EXISTS idx_interventions_machine ON interventions(machine_id, date_intervention);
CREATE INDEX IF NOT EXISTS idx_anomalies_etat ON anomalies(etat, gravite);
CREATE INDEX IF NOT EXISTS idx_arrets_date ON arrets(date_arret, machine_id);
CREATE INDEX IF NOT EXISTS idx_ot_date ON ordres_travail(date_prevue, statut);
CREATE INDEX IF NOT EXISTS idx_notifications ON notifications(destinataire_id, lue);
CREATE INDEX IF NOT EXISTS idx_historique_objet ON historique(type_objet, objet_id);
