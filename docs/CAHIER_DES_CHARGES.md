# Cahier des charges — Maintenance Manager V1.0

Document de référence du projet et **matrice de conformité** de la version livrée.

- Projet : application de maintenance préventive assistée par analyse des manuels machines
- Langue : français — Plateforme cible : Windows — Type : application de bureau installable
- Fonctionnement : local / hors ligne (SQLite + fichiers)

## Principe général

```
MANUEL MACHINE → IMPORTATION PDF → ANALYSE DU DOCUMENT → EXTRACTION DES TÂCHES
   → VALIDATION RESPONSABLE → PLANNING DE MAINTENANCE
        ├── CHECKLIST → INTERVENTION → VALIDATION TECHNICIEN
        │        ├── CONFORME → HISTORIQUE
        │        └── ANOMALIE → ACTION CORRECTIVE
        └── ALERTES → RETARD / ÉCHÉANCE
```

## Matrice de conformité

| § | Exigence | État | Où |
|---|---|---|---|
| 4 | Gestion des machines (identité, site, atelier, ligne, mise en service, photo, compteurs, 5 états) | ✅ | `app/api/serveur.py`, écran *Machines* |
| 5 | Bibliothèque des manuels, conservation du fichier original, ouverture du PDF | ✅ | `app/manuals/service.py`, écran *Manuels* |
| 6 | Analyse automatique du manuel (n° de maintenance, fréquence, type, état machine, équipement, EPI, personnel/durée, instructions) | ✅ | `app/manuals/analyzer.py` |
| 7 | Extraction des tâches structurées | ✅ | `analyzer.TacheProposee`, `manuals/service.enregistrer_propositions` |
| 8 | Types de fréquence : calendaire, compteur, conditionnelle, ponctuelle | ✅ | `app/maintenance/frequences.py` |
| 9 | Compteurs machine, relevés, calcul de la prochaine échéance | ✅ | tables `compteurs`/`releves_compteur`, `planificateur` |
| 10 | Écran de validation des tâches détectées (accepter, modifier, supprimer, fusionner, ajouter, voir la source) | ✅ | écran *Tâches détectées* + *Tâches* |
| 11 | Traçabilité de la source (manuel, page, fiche) + « 📖 Voir dans le manuel » | ✅ | `taches.manuel_id/page_source/numero_fiche` |
| 12 | Fiche de maintenance détaillée | ✅ | modale *Fiche de maintenance* |
| 13 | Génération automatique des checklists | ✅ | `app/checklists/interventions.generer_checklist` |
| 14 | Validation par l'intervenant (non réalisée / réalisée / avec anomalie, résultat final) | ✅ | écran *Intervention* |
| 15 | Informations d'intervention (dates, heures, durée réelle, compteur, résultat, observations, anomalies, photos, signature, validation responsable) | ✅ | table `interventions` |
| 16 | Gestion des anomalies (composant, description, gravité, photo, action corrective, responsable, état) | ✅ | `app/anomalies/service.py` |
| 17 | Mesures et valeurs techniques, seuils issus du manuel uniquement | ✅ | `etapes.mesure_*`, `evaluer_mesure` |
| 18 | Alertes calendrier, compteur, anomalies | ✅ | `app/alerts/alertes.py` |
| 19 | Tableau de bord | ✅ | écran *Tableau de bord* |
| 20 | Calendrier (jour/semaine/mois/année) | ✅ | écran *Calendrier* (mois, année, liste, jour via *Maintenance du jour*) |
| 21 | Affectation des intervenants (date, heure) | ✅ | `planificateur.affecter` |
| 22 | Profils administrateur / responsable / intervenant | ✅ | `app/database/securite.py` |
| 23 | Impression checklist individuelle et groupée | ✅ | `pdf_export.exporter_checklist(s)` |
| 24 | Export PDF (checklist, planning, historique, rapport, anomalies, fiches machine) | ✅ | `app/reports/pdf_export.py` |
| 25 | Historique complet et inaltérable par les nouvelles échéances | ✅ | table `interventions` + `historique` |
| 26 | Rapports maintenance / anomalies / machine / intervenant | ✅ | `app/reports/rapports.py` |
| 27 | Statistiques (taux, temps, répartitions) | ✅ | `rapports.statistiques` |
| 28 | Recherche globale | ✅ | `rapports.recherche_globale` |
| 29 | Photos et pièces jointes | ✅ | table `pieces_jointes` |
| 30 | Versions des manuels (V1/V2, activation, conservation de l'historique) | ✅ | `manuals/service.activer_version` |
| 31 | Consignes de sécurité + case « J'ai lu et compris » | ✅ | `taches.consigne_securite`, écran *Intervention* |
| 32 | Fonction « maintenance urgente » | ✅ | `planificateur.creer_intervention_urgente` |
| 33 | Maintenance corrective (panne → … → historique) | ✅ | catégorie `corrective` |
| 34 | Pièces de rechange (stock) | ⏭️ V2 | prévu, non implémenté |
| 35 | Base de données (16 tables minimum) | ✅ | `app/database/schema.sql` |
| 36 | Sauvegarde manuelle et automatique (quotidienne/hebdomadaire) | ✅ | `app/database/sauvegarde.py` |
| 37 | Fonctionnement hors ligne | ✅ | tout local ; analyse IA distante possible en option future |
| 38 | Installateur Windows sans prérequis | ✅ | `build_tools/` (PyInstaller + Inno Setup) |
| 39 | Interface française, simple, professionnelle, accès rapide aux fonctions clés | ✅ | `app/ui/static/` |
| 40 | Architecture recommandée (Python, SQLite, PDF, pipeline d'analyse) | ✅ | voir `docs/ARCHITECTURE.md` |
| 41 | L'IA est un assistant d'extraction, jamais l'autorité technique | ✅ | statut `proposee` obligatoire + page source + indice de confiance |
| 42 | Exemple de fonctionnement complet (étapes 1 à 15) | ✅ | couvert par `tests/test_parcours_complet.py` |
| 43 | Priorité de développement V1 / V1.1 | ✅ | V1 **et** V1.1 (anomalies, photos, signature, compteurs, mesures, rapports, statistiques) livrées |
| 44 | Résultat attendu : charger un manuel → tâches → planning → checklists → interventions → historique → rapports | ✅ | parcours complet opérationnel |

Légende : ✅ livré en V1 — ⏭️ prévu en V2.

## Reste à faire (V2)

1. Stock de pièces détachées et alerte « stock insuffisant ».
2. Notifications e-mail et application mobile/tablette (API REST déjà disponible).
3. Synchronisation réseau multi-postes.
4. Analyse IA avancée (LLM local ou distant) et analyse automatique des images.
5. Prédiction des pannes à partir de l'historique et des compteurs.
