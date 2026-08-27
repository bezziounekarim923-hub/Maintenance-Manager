# Architecture technique — Maintenance Manager V1

## 1. Choix techniques

| Élément | Choix | Justification |
|---|---|---|
| Langage | Python 3.11+ | Écosystème PDF/PDF-génération mature, packaging Windows via PyInstaller |
| Moteur applicatif | FastAPI + Uvicorn en local (127.0.0.1) | API claire, testable, réutilisable pour une future version réseau/mobile |
| Interface | HTML/CSS/JavaScript natif servi localement, affiché dans une fenêtre pywebview | Interface moderne et responsive, aucune dépendance JS externe (fonctionne hors ligne) |
| Base de données | SQLite (`data/maintenance.db`, mode WAL) | Mono-fichier, sans serveur, sauvegardable, adapté au poste ou au serveur local |
| Analyse PDF | pdfplumber (+ pdfminer) | Extraction texte et tableaux page par page, 100 % local |
| Génération PDF | ReportLab | Checklists, planning, historique, rapports imprimables |
| Distribution | PyInstaller + Inno Setup | `Setup.exe` autonome, sans Python côté utilisateur |

Aucune connexion Internet n'est nécessaire : toutes les données restent sur le poste
(`MM_DATA_DIR`, par défaut `data/`, `%APPDATA%\MaintenanceManager` après installation).

## 2. Modules

```
app/
├── config.py                 chemins, version, variables d'environnement
├── database/
│   ├── schema.sql            schéma complet (16 tables)
│   ├── db.py                 connexion, requêtes, journalisation (historique)
│   ├── securite.py           hachage PBKDF2-SHA256, matrice des droits par rôle
│   └── sauvegarde.py         archives ZIP, restauration, sauvegarde auto
├── manuals/
│   ├── analyzer.py           pipeline d'analyse (indépendant de la base)
│   └── service.py            bibliothèque, versions, création des propositions
├── maintenance/
│   ├── frequences.py         normalisation et calcul des échéances
│   └── taches.py             CRUD tâches, étapes, validation, fusion
├── planning/planificateur.py planification, replanification, affectation, urgences
├── checklists/interventions.py génération checklist, exécution, mesures, clôture
├── alerts/alertes.py         alertes calendrier/compteur/anomalies, tableau de bord
├── anomalies/service.py      anomalies et actions correctives
├── reports/
│   ├── rapports.py           rapports et statistiques, recherche globale
│   └── pdf_export.py         exports PDF (ReportLab)
├── api/serveur.py            routes REST + authentification par session
└── ui/static/                index.html, app.js, style.css
```

## 3. Modèle de données (résumé)

```
utilisateurs ──< interventions >── machines ──< compteurs ──< releves_compteur
                     │                 │
                     │                 ├──< manuels (versions, actif)
                     │                 │        │
                     │                 └──< taches >── etapes (mesures : min/max/limite)
                     │                          │
                     │                          └──< planning (date, heure, seuil compteur)
                     ├──< checklist_resultats
                     ├──< anomalies
                     └──< pieces_jointes (photos, documents)
historique   parametres
```

Points clés :

- `taches.statut` = `proposee | validee | refusee | archivee` → **aucune tâche extraite n'est
  active sans validation humaine** ;
- `taches.manuel_id` + `page_source` + `numero_fiche` assurent la **traçabilité de la source** ;
- `planning` porte les occurrences (une échéance en cours par tâche) ; les interventions
  historisées sont conservées indépendamment → l'historique n'est jamais perdu ;
- `etapes.mesure_min/max/limite` proviennent du manuel (ou d'une saisie manuelle) : les seuils
  ne sont jamais inventés par le logiciel ;
- `historique` journalise toutes les actions (import, extraction, validation, clôture…).

## 4. Pipeline d'analyse des manuels

1. **Extraction** : `extraire_texte_pdf` → texte de chaque page (repli sur les tableaux).
2. **Détection des fiches** : expressions régulières sur les en-têtes
   (`Maintenance N° 47`, `Fiche n°…`, `Opération 12`, `N° 284`…).
3. **Extraction des champs** : étiquettes reconnues (fréquence, périodicité, type, état de la
   machine, équipement et matériel, EPI, personnel/durée, instructions/procédure, sécurité),
   valeurs multi-lignes.
4. **Normalisation des fréquences** (`maintenance/frequences.py`) :
   - calendaire : `7 jours`, `tous les 3 mois`, `hebdomadaire`, `trimestriel`, `annuel`…
   - compteur : `1 500 heures`, `20000 mètres`, `5000 coupes`, `cycles`…
   - conditionnelle : `après anomalie`, `en cas de panne`, `selon état`, `selon mesure` ;
   - ponctuelle par défaut.
5. **Découpage en étapes** : listes numérotées, puces, ou découpage par phrases → checklist.
6. **Mesures** : détection `Rugosité de référence : 10–12 µm` + `valeur limite acceptable : 6 µm`.
7. **Score de confiance** et **dédoublonnage**.
8. **Mode de secours** : si moins de deux fiches sont détectées, analyse par paragraphes
   contenant une périodicité.
9. **Validation humaine** puis écriture en base au statut `proposee`.

Le module `analyzer.py` ne dépend ni de la base ni de l'interface : il peut être remplacé par une
analyse IA (locale type Ollama, ou distante) sans modifier le reste de l'application — c'est le
point d'extension prévu pour la V2.

## 5. Sécurité et droits

- Mots de passe : PBKDF2-SHA256, 120 000 itérations, sel aléatoire par utilisateur.
- Session par cookie `HttpOnly` (`SameSite=Lax`) côté serveur local.
- Matrice de droits (`database/securite.py`) :
  - administrateur : toutes les permissions ;
  - responsable : machines, manuels, tâches, planning, interventions, anomalies, rapports,
    compteurs ;
  - intervenant : ses interventions, anomalies, lecture du planning, recherche.

## 6. API REST (extraits)

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/connexion` | authentification |
| GET | `/api/tableau-de-bord` | indicateurs, jour, retards, alertes |
| POST | `/api/manuels` | import d'un manuel PDF (multipart) |
| POST | `/api/manuels/{id}/analyser` | analyse et propositions de tâches |
| POST | `/api/manuels/{id}/taches` | enregistrement des propositions (statut *proposée*) |
| POST | `/api/taches/valider` | validation + planification automatique |
| GET | `/api/planning` | occurrences planifiées (filtres date/machine/intervenant) |
| POST | `/api/interventions/demarrer` | démarrage d'une intervention + checklist |
| POST | `/api/interventions/{id}/cloturer` | clôture, résultat, replanification |
| GET | `/api/export/checklists?debut&fin` | impression groupée PDF |
| GET | `/api/statistiques` | indicateurs de performance |
| POST | `/api/sauvegardes` | sauvegarde manuelle |

Documentation interactive complète : `http://127.0.0.1:8000/api/docs` (application lancée).

## 7. Distribution Windows

```
build_tools/construire_windows.bat
   ├─ pyinstaller build_tools/MaintenanceManager.spec  → dist/MaintenanceManager/*.exe
   └─ ISCC build_tools/installateur.iss                 → dist/Setup_MaintenanceManager.exe
```

L'installateur crée le raccourci bureau, l'entrée du menu Démarrer, la désinstallation et
positionne `MM_DATA_DIR` sur `%APPDATA%\MaintenanceManager` afin de séparer données et programme.

## 8. Évolutions prévues (V2)

- Stock de pièces détachées (`pieces`, `mouvements_stock`) et alerte de stock insuffisant.
- Notifications e-mail, application mobile/tablette (l'API REST est déjà en place).
- Analyse IA avancée : remplacement de `analyzer.py` par un extracteur LLM local, avec le même
  contrat de sortie (`TacheProposee`) et la même validation humaine obligatoire.
- Synchronisation réseau multi-postes (PostgreSQL en option).
