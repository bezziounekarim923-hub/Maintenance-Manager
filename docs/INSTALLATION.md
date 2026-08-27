# Installation de Maintenance Manager sur votre PC

Trois méthodes, de la plus simple à la plus « professionnelle ».
Choisissez la **méthode A** si vous voulez juste utiliser le logiciel sur votre PC.

---

## Méthode A — Installation simple (recommandée pour commencer)

### Étape 1 — Installer Python (une seule fois, 3 minutes)

1. Allez sur <https://www.python.org/downloads/>
2. Cliquez sur **Download Python 3.12** (ou plus récent)
3. Lancez le fichier téléchargé
4. ⚠️ **TRÈS IMPORTANT** : cochez la case **« Add python.exe to PATH »** en bas de la première
   fenêtre, puis cliquez sur **Install Now**

### Étape 2 — Récupérer le logiciel

**Option 1 — téléchargement ZIP (le plus simple)**

1. Ouvrez <https://github.com/bezziounekarim923-hub/Maintenance-Manager>
2. Sélectionnez la branche `arena/01a0433f-maintenance-manager` (menu déroulant des branches)
3. Bouton vert **Code → Download ZIP**
4. Décompressez le ZIP, par exemple dans `C:\MaintenanceManager`

**Option 2 — avec Git**

```bat
git clone https://github.com/bezziounekarim923-hub/Maintenance-Manager.git C:\MaintenanceManager
cd C:\MaintenanceManager
git checkout arena/01a0433f-maintenance-manager
```

### Étape 3 — Installer et lancer

Dans le dossier du logiciel, **double-cliquez sur `Installer_Windows.bat`**.

Le script :

1. vérifie que Python est présent ;
2. crée l'environnement et installe les composants (2 à 3 minutes, connexion Internet requise
   **uniquement pour cette étape**) ;
3. crée un raccourci **« Maintenance Manager »** sur votre Bureau ;
4. propose de charger un **jeu de démonstration** (machine MASTER 400.0 + manuel analysé) ;
5. lance l'application.

> Si Windows affiche « Windows a protégé votre ordinateur » : cliquez sur **Informations
> complémentaires → Exécuter quand même** (le fichier n'est pas signé numériquement).

### Étape 4 — Utiliser

- Les fois suivantes : double-cliquez sur le raccourci du Bureau
  (ou sur `Lancer_Maintenance_Manager.bat`).
- Connexion : **admin / admin** → changez le mot de passe dans le menu **👥 Utilisateurs**.
- Le logiciel fonctionne ensuite **100 % hors ligne**.

---

## Méthode B — Créer un vrai installateur `Setup.exe`

À faire une fois sur un PC de développement ; vous obtenez un fichier `Setup.exe` à installer sur
tous les postes de l'atelier, **sans Python ni aucune bibliothèque côté utilisateur**.

### Prérequis (sur le PC qui construit)

- Python 3.11+ (voir méthode A, étape 1)
- **Inno Setup 6** : <https://jrsoftware.org/isdl.php> (facultatif mais nécessaire pour le
  `Setup.exe` ; sans lui, vous obtenez quand même l'exécutable autonome)

### Construction

Double-cliquez sur `build_tools\construire_windows.bat` (ou lancez-le depuis une invite de
commandes). Le script :

1. installe les dépendances + PyInstaller ;
2. compile l'application → `dist\MaintenanceManager\MaintenanceManager.exe` ;
3. génère l'installateur → **`dist\Setup_MaintenanceManager.exe`**

### Installation sur les postes de l'atelier

```
Setup_MaintenanceManager.exe  →  Installation  →  Raccourci bureau  →  Lancer l'application
```

L'installateur crée le raccourci Bureau, l'entrée du menu Démarrer, la désinstallation, et place
les données dans `%APPDATA%\MaintenanceManager` (base, manuels, photos, sauvegardes) — les
données sont ainsi conservées lors des mises à jour du programme.

---

## Méthode C — Installation manuelle (ligne de commande)

```bat
cd C:\MaintenanceManager
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install pywebview

python -m outils.donnees_demo      :: facultatif : données de démonstration
python main.py
```

Sous Linux / macOS :

```bash
./Lancer_Maintenance_Manager.sh
```

---

## Utilisation en réseau local (plusieurs postes)

Le logiciel peut être installé sur **un seul PC « serveur »** de l'atelier, les autres postes
s'y connectant avec un simple navigateur (aucune installation sur les postes clients) :

```bat
:: sur le PC serveur
.venv\Scripts\python.exe main.py --serveur --host 0.0.0.0 --port 8000
```

Puis sur les autres postes du réseau local : `http://ADRESSE-IP-DU-SERVEUR:8000`
(pensez à autoriser le port 8000 dans le pare-feu Windows).

---

## Où sont mes données ?

| Contenu | Emplacement (méthode A) | Emplacement (méthode B) |
|---|---|---|
| Base de données | `data\maintenance.db` | `%APPDATA%\MaintenanceManager\maintenance.db` |
| Manuels PDF originaux | `data\manuels\` | `%APPDATA%\MaintenanceManager\manuels\` |
| Photos et documents | `data\photos\`, `data\documents\` | idem sous `%APPDATA%` |
| Exports PDF générés | `data\exports\` | idem |
| Sauvegardes ZIP | `data\sauvegardes\` | idem |

Vous pouvez changer cet emplacement (ex. un dossier réseau sauvegardé par l'entreprise) avec la
variable d'environnement `MM_DATA_DIR`.

**Sauvegarde** : menu **⚙️ Paramètres & sauvegarde → 💾 Sauvegarder maintenant** crée une archive
ZIP complète (base + manuels + photos + documents). Une sauvegarde automatique quotidienne est
activée par défaut.

---

## Problèmes courants

| Symptôme | Solution |
|---|---|
| « Python n'est pas reconnu… » | Python n'est pas dans le PATH : réinstallez-le en cochant **Add python.exe to PATH** |
| L'installation échoue au téléchargement | Vérifiez la connexion Internet / le proxy de l'entreprise, puis relancez `Installer_Windows.bat` |
| Une fenêtre noire s'ouvre puis se ferme | Lancez `Installer_Windows.bat` pour voir le message d'erreur, ou ouvrez une invite de commandes dans le dossier et tapez `.venv\Scripts\python.exe main.py` |
| La fenêtre du logiciel reste blanche | Lancez `.venv\Scripts\python.exe main.py --navigateur` : l'interface s'ouvrira dans votre navigateur |
| « Le port 8000 est déjà utilisé » | Le logiciel choisit automatiquement le port libre suivant ; sinon : `main.py --port 8080` |
| Mot de passe admin oublié | Restaurez une sauvegarde, ou supprimez `data\maintenance.db` (⚠️ efface les données) |
