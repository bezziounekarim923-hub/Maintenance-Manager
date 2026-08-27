# 🟢 Démarrage rapide — en 7 étapes

Ce document répond à une seule question : **« Qu'est-ce que je dois faire, dans quel ordre ? »**

> 💡 Dans l'application, le **tableau de bord** affiche en haut un bandeau bleu
> **« Que dois-je faire maintenant ? »** qui vous indique automatiquement l'étape en cours
> et le bouton à cliquer. Si vous êtes perdu, revenez toujours au tableau de bord.

---

## Se connecter

| Profil | Identifiant | Mot de passe | Ce qu'il peut faire |
|---|---|---|---|
| Administrateur | `admin` | `admin` | Tout, y compris les utilisateurs et les sauvegardes |
| Responsable maintenance | `karim` | `1234` | Machines, manuels, validation des tâches, planning, affectation |
| Intervenant | `ahmed` | `1234` | Voir son planning, remplir les checklists, signaler les anomalies |
| Intervenant | `sofia` | `1234` | Idem |

⚠️ Changez ces mots de passe après installation (menu **Utilisateurs**).

---

## Étape 1 — Créer la machine

Menu **Machines** → bouton **➕ Nouvelle machine**.
Remplissez au minimum : **nom** (ex. « Terminal TR4 »), référence, marque, modèle, site, atelier.
→ Enregistrer.

Si la machine possède un compteur (heures, mètres, cycles, coupes), ouvrez la fiche machine
et ajoutez-le : **Compteurs → Ajouter** (ex. « Heures de fonctionnement », unité `h`, valeur actuelle).
C'est indispensable pour les tâches du type « toutes les 1500 heures ».

## Étape 2 — Importer le manuel PDF

Menu **Manuels** → **📚 Importer un manuel**.
Choisissez le fichier PDF, **sélectionnez la machine**, donnez un nom et la version (V1).
→ Enregistrer. Le PDF d'origine est conservé tel quel dans l'application.

## Étape 3 — Analyser le manuel

Dans la liste des manuels, cliquez sur **🔍 Analyser** (ou acceptez la proposition
d'analyse affichée juste après l'import).

L'application lit le PDF et propose des tâches. Elle affiche aussi un **diagnostic** :
nombre de pages, caractères lus, méthode utilisée (fiches / tableau / paragraphes).
Si le PDF est un **scan** (photo de pages), aucun texte ne peut être lu : l'application
vous le dit clairement et il faut alors saisir les tâches à la main.

## Étape 4 — Valider les tâches ⚠️ étape la plus importante

Les tâches extraites sont des **propositions**, statut « proposée ».
**Tant qu'elles ne sont pas validées, elles n'apparaissent NI dans le planning NI dans les checklists.**
C'est voulu : l'analyse automatique n'est jamais l'autorité technique, vous l'êtes.

Menu **Tâches** → filtre **Proposées** :
- **Voir dans le manuel** : ouvre le PDF à la page d'origine pour vérifier ;
- **Modifier** : corriger le libellé, la fréquence, la durée, les EPI, les étapes, les seuils ;
- **Supprimer** : écarter une proposition inutile ;
- cocher les tâches puis **✅ Valider et planifier ces N tâche(s)**.

## Étape 5 — Le planning

Menu **Planning** : chaque tâche validée reçoit sa prochaine échéance
(date pour les fréquences calendaires, seuil de compteur pour les fréquences en heures/mètres).
Vues jour / semaine / mois / année.

> Si le planning est vide : c'est presque toujours parce que les tâches sont restées
> au statut « proposée » (étape 4 non faite), ou parce que la tâche est « conditionnelle »
> (ex. « après anomalie »), qui par nature ne se planifie pas toute seule.

## Étape 6 — Affecter l'intervenant

Dans le **Planning**, cliquez sur une ligne → **Affecter** →
choisissez l'**intervenant** dans la liste et l'heure prévue → Enregistrer.
Le nom apparaît alors dans le planning, sur la checklist imprimée et dans l'historique.

Pour ajouter une personne : menu **Utilisateurs** → **➕ Nouvel utilisateur** →
nom, identifiant, mot de passe, rôle **Intervenant**.

## Étape 7 — Réaliser l'intervention

Menu **Aujourd'hui** (ou Planning) → **Démarrer l'intervention** :
1. lire les consignes de sécurité et cocher « J'ai lu et compris » si demandé ;
2. cocher chaque étape : ✅ réalisée / ⚠️ avec anomalie / ⬜ non réalisée ;
3. saisir les **mesures** : l'application indique aussitôt ✅ conforme, ⚠️ hors plage
   ou ⛔ hors limite (seuils issus du manuel, jamais inventés) ;
4. relever le compteur machine, ajouter photos, observations et **signature** ;
5. **Clôturer** : l'intervention part dans l'historique et la **prochaine échéance est créée
   automatiquement**.

Une anomalie constatée se déclare en un clic (composant, gravité, action corrective, photo)
et remonte dans les alertes du tableau de bord.

---

## Les questions les plus fréquentes

**« Je ne trouve rien dans les tâches à planifier »**
→ Tableau de bord : le bandeau bleu vous dit à quelle étape vous en êtes.
Neuf fois sur dix, il reste des tâches « proposées » à valider (étape 4).

**« Mon manuel est importé mais rien n'est extrait »**
→ Ouvrez le diagnostic affiché après l'analyse : si `PDF scanné` est indiqué,
le fichier ne contient que des images, il n'y a pas de texte à lire.

**« Les dates d'un compteur sont fausses »**
→ Vérifiez que la machine a bien un compteur avec la bonne unité (`h`, `m`, `cycles`, `coupes`)
et que vous saisissez régulièrement les relevés (fiche machine → Compteurs → Relevé).

**« Comment imprimer ? »**
→ Checklist individuelle depuis la tâche ou l'intervention ; checklists de la semaine
depuis le tableau de bord ; planning, historique, anomalies, rapports et fiche machine
depuis chaque écran, bouton **🖨️ / Export PDF**.

---

# 🏭 Le parcours du bureau des méthodes

Les 7 étapes ci-dessus décrivent le circuit court. Voici le circuit complet de
**préparation** attendu par le cahier des charges : le logiciel n'est pas une simple
application de checklist, la checklist n'arrive qu'à la fin.

```
Manuel constructeur → Extraction → Validation → Gammes (GM-xxxx) → Plan de maintenance
   → Planification → Arrêt machine → Ordre de travail → Checklist intervenant
   → Réalisation → Anomalies / mesures → Historique → KPI → Amélioration du plan
```

## A. Gammes de maintenance (GM-xxxx)

Chaque tâche validée devient une **gamme** identifiée : `GM-0047` reprend le n° de fiche
du manuel (`GM-I0012` pour une gamme créée en interne). La gamme porte la traçabilité
complète : manuel source, page, n° de fiche.

**Donnée constructeur ≠ règle interne.** Dans la fiche d'une gamme :
- la **fréquence** et la **durée constructeur** restent affichées telles qu'extraites du manuel ;
- la **fréquence interne**, la **durée retenue**, le **jour de réalisation préféré** et la
  **règle interne** enregistrent la décision de l'entreprise, avec **justification**.
Toute modification est journalisée (qui, quand, ancienne → nouvelle valeur).

## B. Arrêts machine — menu ⏸️ Arrêts machine

1. **Déclarer un arrêt** : machine, date, créneau (ex. 08:00 → 14:00), type.
2. Bouton **🔧 Préparer** : le logiciel liste les gammes réalisables, les trie par urgence
   et **coche automatiquement** celles qui tiennent dans la fenêtre.
3. Le cumul de la sélection s'affiche en temps réel (ex. « 5 h 15 sur 6 h disponibles »).
4. **Rattacher la sélection à l'arrêt**, puis **Créer l'ordre de travail**.

## C. Ordres de travail — menu 📋 Ordres de travail

Un OT (`OT-2026-00125`) regroupe plusieurs gammes sur un même créneau, avec responsable,
priorité et **durée totale estimée**. Le bouton 🖨️ produit un PDF complet :
en-tête, tableau des travaux, consignes de sécurité et EPI, visas, puis **les checklists
détaillées de chaque gamme**.

## D. Charge des intervenants — menu 👷 Charge

Vue semaine : minutes planifiées par personne et par jour, avec
🔴 surcharge (> 8 h) · 🟠 charge élevée (≥ 6 h 24) · 🟢 normale, ligne « non affecté » et
gestion des **compétences** (mécanique, électrique, hydraulique, pneumatique, automatisme,
instrumentation). Le logiciel propose en priorité les intervenants **compétents et les moins chargés**.

## E. Plan annuel — menu 🗓️ Plan annuel

Grille machines × 12 mois avec intensité de couleur, total par machine et **charge mensuelle**
en pied de tableau (les mois surchargés sont signalés). Imprimable.

## F. KPI & écarts — menu 🎯 KPI & écarts

- Préventif : taux de réalisation, taux de retard, prévues / réalisées / reportées / à planifier,
  part du préventif face au correctif.
- Temps : **temps prévu vs temps réel**, écart total et relatif.
- **Gammes à revoir** : quand l'écart moyen dépasse 25 %, le logiciel propose d'**ajuster la
  durée standard** en un clic (la durée constructeur reste conservée).
- Anomalies et synthèse par machine (interventions, pannes, temps d'arrêt).

## G. Reports — depuis le planning

Une intervention non réalisable se **reporte** avec nouvelle date et **motif obligatoire** ;
la **date initiale est conservée** ainsi que l'auteur du report (menu Planning, historique
des reports disponible via l'API `/api/reports`).
