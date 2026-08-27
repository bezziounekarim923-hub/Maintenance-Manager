# 🔧 Maintenance Manager

**Logiciel de gestion et de suivi de la maintenance préventive des machines industrielles.**

Importez le manuel PDF d'une machine, laissez le logiciel **analyser le document et extraire les
opérations de maintenance**, validez-les, et obtenez automatiquement un planning, des checklists
imprimables, des alertes, un historique et des rapports.

```
CHARGEMENT DU MANUEL → ANALYSE → TÂCHES DÉTECTÉES → VALIDATION → PLANNING
      → CHECKLISTS → INTERVENTIONS → HISTORIQUE → RAPPORTS
```

---

## 🟢 Par où commencer ?

Lisez **[docs/DEMARRAGE_RAPIDE.md](docs/DEMARRAGE_RAPIDE.md)** : le parcours complet en 7 étapes
(machine → manuel → analyse → **validation** → planning → affectation → intervention).
Dans l'application, le tableau de bord affiche en permanence un bandeau
« Que dois-je faire maintenant ? » qui indique l'étape en cours.

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Démarrage rapide](#démarrage-rapide)
- [Comptes et rôles](#comptes-et-rôles)
- [Architecture](#architecture)
- [Analyse des manuels](#analyse-des-manuels)
- [Construction de l'installateur Windows](#construction-de-linstallateur-windows)
- [Tests](#tests)
- [Documentation](#documentation)

---

## Fonctionnalités

### V1 (livrée)

| Domaine | Détail |
|---|---|
| 🏭 Machines | Fiche complète (référence, marque, modèle, n° série, site, atelier, ligne, mise en service), 5 états (🟢 en service, 🟡 maintenance, 🟠 arrêt planifié, 🔴 en panne, ⚫ hors service), photo, compteurs configurables |
| 📚 Manuels | Bibliothèque PDF, conservation du fichier original, métadonnées (fabricant, version, n° document, langue), gestion des **versions** (V1/V2 avec activation) |
| 🔍 Analyse | Extraction du texte page par page, détection des fiches de maintenance, extraction des champs (fréquence, type, état machine, matériel, EPI, personnel/durée, procédure, sécurité), détection des mesures et seuils. Étiquettes et périodicités reconnues en **FR / EN / IT / DE / ES**, avec diagnostic explicite si le PDF est scanné |
| 🧾 Tâches | Écran de validation « tâches détectées » (accepter / modifier / supprimer / fusionner / ajouter manuellement), **traçabilité de la source** (manuel, page, n° de fiche) et bouton « 📖 Voir dans le manuel » |
| ⏱️ Fréquences | Calendaires (quotidien → annuel, tous les X jours/mois), **compteurs** (heures, mètres, cycles, coupes), conditionnelles (après anomalie / panne / selon état / mesure), ponctuelles |
| 🔢 Compteurs | Relevés horodatés, calcul automatique de la prochaine échéance (ex. 1 500 h, dernière à 7 500 h, compteur 8 450 h → prochaine à 9 000 h) et estimation de la date d'atteinte |
| 📅 Planning | Génération automatique, vues mois / année / liste, affectation des intervenants, date et heure prévues |
| ✅ Checklists | Générées depuis la procédure du manuel, exécution étape par étape (☐ non réalisée / ☑ réalisée / ⚠️ anomalie), saisie des **mesures** avec évaluation automatique par rapport aux seuils du manuel |
| 🛠️ Interventions | Heure début/fin, durée réelle, compteur, résultat (conforme / non conforme / avec observation), observations, photos, signature, validation du responsable |
| ⚠️ Anomalies | Déclaration (composant, description, gravité 🔴🟠🟡, photo, action corrective, responsable), suivi ouverte / en cours / résolue |
| 🔔 Alertes | 🔴 en retard, 🟠 aujourd'hui, 🟡 dans 3 jours, 🔵 dans 7 jours, alertes compteur (« dans 50 heures »), anomalies critiques non résolues |
| 📊 Tableau de bord | Retards, jour, semaine, réalisées, anomalies ouvertes, état du parc, tâches à valider |
| 🖨️ Impression / PDF | Checklist individuelle, **impression groupée** (toutes les maintenances d'une période), planning, historique, anomalies, rapport, fiche machine, rapport d'intervention |
| 🗂️ Historique | Conservé intégralement : la création d'une nouvelle échéance n'écrase jamais le passé |
| 📈 Rapports | Maintenance, anomalies, machine, intervenant + statistiques (taux de réalisation, taux de retard, temps total/moyen, interventions par machine et par technicien) |
| 🔎 Recherche | Recherche globale : machine, n° de maintenance, description, intervenant, date, anomalie, manuel, référence |
| 🌍 Langues | Interface en **français, anglais et arabe** (droite à gauche), au choix de l'utilisateur, mémorisée sur le poste |
| 👥 Utilisateurs | Administrateur / Responsable maintenance / Intervenant, avec droits différenciés |
| 🔴 Urgences | Création d'une intervention urgente ou **corrective** (panne → diagnostic → intervention → validation → historique) |
| 💾 Sauvegarde | Manuelle et automatique (quotidienne/hebdomadaire) : base, manuels, photos, documents dans une archive ZIP, restauration en un clic |
| 🔒 Hors ligne | 100 % local : SQLite + fichiers sur le poste, aucune connexion Internet requise |

### Évolutions prévues (V2)

Stock de pièces détachées, notifications e-mail, application mobile/tablette, synchronisation
réseau, analyse IA avancée (LLM local ou distant) et prédiction de pannes. Le pipeline d'analyse
est déjà isolé dans `app/manuals/analyzer.py` pour être remplacé/complété sans toucher au reste.

---

## Démarrage rapide

### Windows — installation la plus simple

1. Installez **Python 3.11+** en cochant *« Add python.exe to PATH »* (<https://www.python.org/downloads/>)
2. Téléchargez le projet (**Code → Download ZIP**) et décompressez-le, ex. `C:\MaintenanceManager`
3. **Double-cliquez sur `Installer_Windows.bat`** : installation, raccourci Bureau, données de
   démonstration facultatives, puis lancement automatique
4. Connexion : **admin / admin**

### Windows — installateur autonome (postes de l'atelier)

```
build_tools\construire_windows.bat   →   dist\Setup_MaintenanceManager.exe
Setup_MaintenanceManager.exe → Installation → Raccourci bureau → Lancer l'application
```

Sur le poste final : aucun prérequis, ni Python, ni Visual Studio, ni bibliothèque.

👉 Procédure détaillée et dépannage : [`docs/INSTALLATION.md`](docs/INSTALLATION.md)

### Depuis les sources (développement)

```bash
python -m venv .venv
source .venv/bin/activate           # Windows : .venv\Scripts\activate
pip install -r requirements.txt

python -m outils.generer_manuel_exemple   # manuel PDF de test (MASTER 400.0)
python -m outils.generer_manuels_test     # 4 manuels de test (tableau, fiches, anglais, scanné)
python -m outils.donnees_demo             # jeu de démonstration (facultatif)

python main.py                            # lance l'application
```

L'application ouvre une fenêtre native (si `pywebview` est installé) ou le navigateur par défaut
sur `http://127.0.0.1:8000`.

Options utiles :

```bash
python main.py --navigateur          # forcer le navigateur
python main.py --serveur --host 0.0.0.0 --port 8000   # mode serveur local d'entreprise
```

---

## Comptes et rôles

| Compte par défaut | Rôle | Droits |
|---|---|---|
| `admin` / `admin` | Administrateur | Accès complet : machines, utilisateurs, manuels, paramètres, tâches, rapports, sauvegardes |
| — | Responsable maintenance | Machines, manuels, validation des tâches, planning, affectation, rapports, anomalies |
| — | Intervenant | Ses interventions, instructions, checklists, observations, photos, anomalies, validation de son intervention |

> ⚠️ Modifiez le mot de passe `admin` dès la première utilisation (menu **Utilisateurs**).
> Le jeu de démonstration crée aussi `karim/1234` (responsable) et `ahmed/1234`, `sofia/1234`
> (intervenants).

---

## Architecture

```
Maintenance-Manager/
├── app/
│   ├── api/serveur.py        API locale FastAPI (REST) + service de l'interface
│   ├── ui/static/            Interface en français (HTML/CSS/JS, sans dépendance externe)
│   ├── database/             schema.sql, accès SQLite, sécurité (PBKDF2), sauvegardes
│   ├── manuals/              analyzer.py (pipeline d'analyse PDF) + service (bibliothèque)
│   ├── maintenance/          frequences.py (normalisation/calculs), taches.py
│   ├── planning/             planificateur.py (échéances calendaires et compteurs)
│   ├── checklists/           interventions.py (checklists, exécution, clôture, mesures)
│   ├── alerts/               alertes.py (calendrier, compteurs, anomalies, tableau de bord)
│   ├── anomalies/            service.py
│   └── reports/              rapports.py (statistiques) + pdf_export.py (ReportLab)
├── build_tools/              PyInstaller (.spec), Inno Setup (.iss), construire_windows.bat
├── docs/                     Cahier des charges, guide utilisateur, architecture, exemples
├── outils/                   Générateur de manuel d'exemple, jeu de démonstration
├── tests/                    Tests unitaires + test de bout en bout
├── data/                     Données locales (base, manuels, photos, exports, sauvegardes)
└── main.py                   Point d'entrée de l'application de bureau
```

- **Base de données** : SQLite (`data/maintenance.db`) — tables `utilisateurs`, `machines`,
  `manuels`, `compteurs`, `releves_compteur`, `taches`, `etapes`, `planning`, `interventions`,
  `checklist_resultats`, `anomalies`, `pieces_jointes`, `historique`, `parametres`.
- **Documents** : les PDF originaux sont conservés dans `data/manuels`, les photos dans
  `data/photos`, les exports dans `data/exports`.
- **Emplacement des données** : modifiable via la variable d'environnement `MM_DATA_DIR`
  (l'installateur Windows la place dans `%APPDATA%\MaintenanceManager`).

---

## Analyse des manuels

```
PDF → extraction du texte (pdfplumber) → détection des fiches (« Maintenance N° 47 »)
    → extraction des champs (fréquence, type, état machine, matériel, EPI, personnel/durée,
      procédure, sécurité) → normalisation des fréquences → découpage en étapes de checklist
    → détection des mesures et seuils → VALIDATION HUMAINE → base de données
```

**Règle fondamentale** : l'analyse est un **assistant d'extraction**, jamais l'autorité technique.
Aucune tâche n'est publiée automatiquement : elle est enregistrée avec le statut *proposée*,
accompagnée de sa page source et d'un indice de confiance, et le responsable doit l'accepter,
la modifier, la fusionner ou la supprimer. Les seuils de mesure ne sont jamais inventés : ils
proviennent du manuel ou sont saisis manuellement.

Si le manuel ne contient pas de fiches numérotées, un mode de secours détecte les paragraphes
comportant une périodicité (« tous les 7 jours », « toutes les 500 heures », « trimestriel »…).

---

## Construction de l'installateur Windows

```bat
build_tools\construire_windows.bat
```

1. crée l'environnement virtuel et installe les dépendances ;
2. compile l'exécutable autonome avec **PyInstaller** → `dist\MaintenanceManager\MaintenanceManager.exe` ;
3. génère l'installateur avec **Inno Setup 6** → `dist\Setup_MaintenanceManager.exe`
   (raccourci bureau, menu Démarrer, désinstallation, données dans `%APPDATA%`).

---

## Tests

```bash
python -m pytest -q
```

Les tests couvrent la normalisation des fréquences, l'analyse du manuel d'exemple (fiches,
durées, mesures, fréquences compteur et conditionnelles), les droits d'accès et un **parcours
complet** : machine → manuel → analyse → validation → planning → checklist → intervention →
anomalie → historique → rapports → exports PDF → sauvegarde.

---

## Documentation

- [`docs/INSTALLATION.md`](docs/INSTALLATION.md) — installation pas à pas sur PC Windows
- [`docs/CAHIER_DES_CHARGES.md`](docs/CAHIER_DES_CHARGES.md) — cahier des charges de référence
- [`docs/GUIDE_UTILISATEUR.md`](docs/GUIDE_UTILISATEUR.md) — mode d'emploi en français
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — architecture technique, base de données, API
- [`docs/exemples/manuel_master_400.pdf`](docs/exemples/) — manuel de test généré par `outils/generer_manuel_exemple.py`
- `docs/exemples/plan_maintenance_tableau.pdf`, `manuel_fiches_bruit.pdf`, `manuel_anglais.pdf`,
  `manuel_scanne.pdf` — jeux d'essai de l'analyseur générés par `outils/generer_manuels_test.py`
  (plan en tableau, fiches avec en-têtes/pieds de page répétés, manuel anglais, PDF scanné sans texte)
