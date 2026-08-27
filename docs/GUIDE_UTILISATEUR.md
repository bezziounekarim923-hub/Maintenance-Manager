# Guide utilisateur — Maintenance Manager

Version 1.0 — interface en français, fonctionnement 100 % local (hors ligne).

---

## 1. Connexion

Au lancement, l'application demande un identifiant et un mot de passe.

- Compte initial : **admin / admin** (à modifier immédiatement dans *Utilisateurs*).
- Trois profils : **Administrateur**, **Responsable maintenance**, **Intervenant**.
  Le menu s'adapte automatiquement aux droits du profil connecté.

---

## 1 bis. Choisir la langue de l'interface

En haut à droite de l'écran (et sur l'écran de connexion) se trouve un **sélecteur de langue** :

| Choix | Effet |
|---|---|
| 🇫🇷 Français | Toute l'interface en français (langue par défaut) |
| 🇬🇧 English | Toute l'interface en anglais |
| 🇩🇿 العربية | Toute l'interface en arabe, avec affichage **de droite à gauche** |

Le choix est mémorisé sur le poste : à la prochaine ouverture, le logiciel s'affiche
directement dans la langue choisie. Les documents PDF générés (checklists, rapports) restent
pour l'instant en français.

---

## 2. Créer une machine

*Menu* **🏭 Machines → ➕ Nouvelle machine**

Renseignez : nom, référence, marque, modèle, n° de série, n° interne, site, atelier, ligne de
production, date de mise en service et état (🟢 en service, 🟡 maintenance, 🟠 arrêt planifié,
🔴 en panne, ⚫ hors service).

**Compteurs** : bouton **🔢 Compteur** pour ajouter *Heures de fonctionnement*, *Mètres produits*,
*Cycles*, *Coupes*… Le bouton ✏️ à côté d'un compteur permet de saisir un nouveau relevé ; les
échéances liées sont recalculées automatiquement.

---

## 3. Importer un manuel

*Menu* **📚 Manuels → 📥 Importer un manuel PDF**

Indiquez la machine concernée, le fabricant, la version, la date, le numéro du document et la
langue. Le fichier original est conservé dans la bibliothèque ; il reste consultable à tout moment
avec **📖 Ouvrir**.

---

## 4. Analyser le manuel et valider les tâches

1. Cliquez sur **🔍 Analyser** en face du manuel.
2. Le logiciel affiche la liste **« Tâches détectées »** :

   | ✓ | N° | Tâche | Fréquence | Durée | Étapes | Confiance | Source |
   |---|----|-------|-----------|-------|--------|-----------|--------|
   | ☑ | 47 | Nettoyage des rouleaux de coupe | Hebdomadaire (7 jours) | 15 min | 5 | 99 % | Page 2 |

3. Vous pouvez **décocher**, **renommer**, puis **enregistrer les tâches sélectionnées**.
   Un clic sur *Page X* ouvre le PDF **directement à la page source**.
4. Le logiciel demande alors : **« Voulez-vous les VALIDER et GÉNÉRER LE PLANNING
   immédiatement ? »**
   - **OK** → les tâches sont validées et le planning est créé tout de suite ;
   - **Annuler** → les tâches restent au statut *« à valider »* et **rien n'est planifié**
     tant que vous ne les avez pas approuvées dans le menu **🧾 Tâches**.

> ⚠️ **Important** : une tâche non validée n'apparaît jamais dans le planning. Le menu
> *Tâches* affiche un bandeau « ⏳ X tâche(s) en attente de validation » avec un bouton
> **✅ Valider et planifier**.

### Si aucune tâche n'est détectée

Le logiciel affiche un diagnostic : nombre de pages, quantité de texte lu et cause probable.

| Cause | Solution |
|---|---|
| **Manuel scanné** (images, 0 caractère lu) | Le PDF ne contient pas de texte : faites-le passer par un outil de reconnaissance de caractères (OCR), ou saisissez les tâches manuellement |
| Mise en page inhabituelle (pas de fiches numérotées ni de périodicité reconnue) | Créez les tâches manuellement (**🧾 Tâches → ➕ Ajouter une tâche**) en gardant le manuel comme source, ou transmettez le manuel pour que l'analyse soit adaptée |
| Manuel en anglais / italien / allemand / espagnol | Pris en charge : les étiquettes (*frequency, interval, tools, safety…*) et les périodicités (*weekly, every 500 operating hours…*) sont reconnues |

*Menu* **🧾 Tâches** : cochez les tâches puis **✅ Valider la sélection** — le planning est généré
automatiquement. Vous pouvez aussi **✏️ modifier** une fiche, **🔗 fusionner** plusieurs tâches,
en **➕ ajouter manuellement** une ou la **🗑️ supprimer**.

> L'analyse automatique est une aide : le responsable reste l'autorité technique.

---

## 5. Planifier et affecter

*Menu* **📅 Calendrier** : vues **Mois**, **Année**, **Liste**.

- **⚙️ Générer le planning** crée les prochaines échéances de toutes les tâches validées.
- **👤 Affecter** attribue une intervention à un intervenant avec date et heure.
- **📄 Exporter PDF** produit le planning ; **🖨️ Checklists** imprime toutes les checklists de la
  période affichée (impression groupée).

Fréquences prises en charge : calendaires (quotidien, hebdomadaire, mensuel, trimestriel,
semestriel, annuel, tous les X jours/mois), compteur (heures, mètres, cycles, coupes),
conditionnelles (après anomalie, après panne, selon état, selon mesure) et ponctuelles.

Exemple compteur : maintenance tous les 1 500 h, dernière à 7 500 h, compteur actuel 8 450 h →
prochaine échéance **9 000 h**, avec alerte quand il reste moins de 50 h.

---

## 6. Réaliser une intervention

*Menu* **🔔 Maintenance du jour** ou **🛠️ Interventions → ▶ Réaliser**

1. Si une **⚠️ consigne de sécurité** existe, elle s'affiche : cochez *« J'ai lu et compris »*
   (obligatoire pour clôturer).
2. Pour chaque étape : **☑ Réalisée**, **⚠️ Avec anomalie** ou **☐ Non réalisée**, plus un
   commentaire libre.
3. Les étapes de type mesure demandent une valeur (ex. rugosité en µm) : le logiciel la compare
   aux seuils **issus du manuel** et signale un dépassement.
4. Renseignez le relevé de compteur, l'heure de fin, les observations et la signature.
5. **📷 Ajouter une photo** et **⚠️ Déclarer une anomalie** sont accessibles pendant l'intervention.
6. **✅ Terminer l'intervention** : le résultat (conforme / avec observation / non conforme /
   non réalisée) est enregistré, l'historique est complété et **la prochaine échéance est créée
   automatiquement**.

Le bouton **💾 Enregistrer sans clôturer** permet d'interrompre puis de reprendre plus tard.

---

## 7. Anomalies

*Menu* **⚠️ Anomalies**

Chaque anomalie contient : machine, composant, description, gravité (🔴 critique, 🟠 majeure,
🟡 mineure), photo, action corrective, responsable et état (ouverte, en cours, résolue).
Les anomalies critiques non résolues apparaissent dans les alertes et sur le tableau de bord.

---

## 8. Intervention urgente / maintenance corrective

Bouton **🔴 Intervention urgente** (tableau de bord, jour, interventions).
Choisissez *Urgente* ou *Corrective (panne)*, la machine, la priorité, l'intervenant, la date et
la description (une étape par ligne). L'intervention apparaît immédiatement dans le planning du
jour et suit le même cycle : diagnostic → intervention → validation → historique.

---

## 9. Alertes et tableau de bord

- 🔴 Maintenance en retard — 🟠 aujourd'hui — 🟡 dans 3 jours — 🔵 dans 7 jours
- ⚠️ Alertes compteur : « Maintenance N° 3542 dans 50 heures »
- 🔴 Anomalie critique non résolue

Le tableau de bord résume : en retard, aujourd'hui, cette semaine, réalisées, anomalies ouvertes,
tâches à valider et état du parc machines.

---

## 10. Historique, rapports et impression

- **🗂️ Historique** : toutes les interventions (date, n°, machine, tâche, intervenant, durée,
  résultat, observation), validation par le responsable, export PDF. L'historique n'est jamais
  écrasé par la création d'une nouvelle échéance.
- **📈 Rapports & statistiques** : rapport maintenance (planifiées, réalisées, non réalisées, en
  retard, reportées, taux), rapport anomalies (par gravité et état), interventions par machine et
  par intervenant, temps total et moyen.
- **Exports PDF** disponibles : checklist, checklists groupées, planning, historique, anomalies,
  rapport global, fiche machine, rapport d'intervention.

---

## 11. Recherche globale

Barre de recherche en haut de l'écran : machine, n° de maintenance, description, intervenant,
date, anomalie, manuel, référence.

---

## 12. Utilisateurs, paramètres et sauvegarde

*Menu* **👥 Utilisateurs** : création/modification des comptes et des rôles.

*Menu* **⚙️ Paramètres & sauvegarde** :

- société, marge d'alerte en jours, marge d'alerte compteur, fréquence de sauvegarde automatique ;
- **💾 Sauvegarder maintenant** crée une archive ZIP (base + manuels + photos + documents) ;
- **♻️ Restaurer** recharge une sauvegarde existante.

---

## 13. Gestion des versions de manuel

Lorsqu'un fabricant fournit un nouveau manuel : importez-le en version **V2** pour la même
machine. L'ancien manuel et son historique sont conservés ; le bouton **✅ Activer V** désigne la
version de référence pour les prochaines extractions de tâches.
