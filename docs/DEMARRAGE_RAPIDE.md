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
