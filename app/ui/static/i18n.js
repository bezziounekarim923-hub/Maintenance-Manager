/* Maintenance Manager — internationalisation de l'interface
 *
 * Principe : l'interface est écrite en français (langue de référence) ; les
 * dictionnaires ci-dessous traduisent chaque texte affiché. La traduction est
 * appliquée sur le DOM après chaque rendu, ce qui permet d'ajouter une langue
 * simplement en complétant un dictionnaire.
 *
 * Langues disponibles : français, anglais, arabe (interface de droite à gauche).
 */
"use strict";

const I18N = (function () {

  const EN = {
    // --- Chrome / navigation ---
    "Gestion et suivi de la maintenance préventive des machines": "Preventive machine maintenance management",
    "Identifiant": "Username", "Mot de passe": "Password", "Se connecter": "Sign in",
    "Compte par défaut :": "Default account:", "Déconnexion": "Sign out",
    "Pilotage": "Overview", "Parc & documents": "Assets & documents", "Terrain": "Field",
    "Analyse": "Analysis", "Administration": "Administration", "Chargement…": "Loading…",
    "📊 Tableau de bord": "📊 Dashboard", "🔔 Maintenance du jour": "🔔 Today's maintenance",
    "📅 Calendrier": "📅 Calendar", "⚠️ Alertes": "⚠️ Alerts", "🏭 Machines": "🏭 Machines",
    "📚 Manuels": "📚 Manuals", "🧾 Tâches de maintenance": "🧾 Maintenance tasks",
    "🛠️ Interventions": "🛠️ Work orders", "⚠️ Anomalies": "⚠️ Issues",
    "🗂️ Historique": "🗂️ History", "📈 Rapports & statistiques": "📈 Reports & statistics",
    "👥 Utilisateurs": "👥 Users", "⚙️ Paramètres & sauvegarde": "⚙️ Settings & backup",
    "Langue": "Language",
    "Rechercher machine, N° maintenance, intervenant…": "Search machine, task no., technician…",
    "Administrateur": "Administrator", "Responsable maintenance": "Maintenance manager",
    "Intervenant": "Technician",

    // --- Titres de pages ---
    "Tableau de bord maintenance": "Maintenance dashboard",
    "Maintenance du jour": "Today's maintenance", "Calendrier de maintenance": "Maintenance calendar",
    "Alertes": "Alerts", "Machines": "Machines", "Bibliothèque des manuels": "Manual library",
    "Tâches de maintenance": "Maintenance tasks", "Interventions": "Work orders",
    "Anomalies": "Issues", "Historique des interventions": "Work order history",
    "Rapports & statistiques": "Reports & statistics", "Utilisateurs": "Users",
    "Paramètres & sauvegarde": "Settings & backup", "Résultats de recherche": "Search results",

    // --- Descriptions ---
    "interventions à réaliser": "work orders to perform",
    "Vue d'ensemble au": "Overview as of",
    "Vue mensuelle des interventions planifiées": "Monthly view of scheduled work orders",
    "Vue annuelle des interventions planifiées": "Yearly view of scheduled work orders",
    "Échéances calendaires, seuils de compteurs et anomalies non résolues":
      "Calendar due dates, meter thresholds and unresolved issues",
    "Parc machines, compteurs et documentation associée":
      "Machine fleet, meters and related documentation",
    "Importez le manuel d'une machine, puis lancez l'analyse automatique pour en extraire les opérations de maintenance.":
      "Import a machine manual, then run the automatic analysis to extract its maintenance operations.",
    "Validation des tâches extraites des manuels et gestion des fiches de maintenance":
      "Validation of tasks extracted from manuals and management of maintenance sheets",
    "Réalisation des maintenances et validation des checklists":
      "Performing maintenance and validating checklists",
    "Suivi des anomalies détectées et des actions correctives":
      "Tracking of detected issues and corrective actions",
    "Toutes les interventions réalisées sont conservées, même après création d'une nouvelle échéance.":
      "All completed work orders are kept, even after a new due date is created.",
    "Profils : administrateur, responsable maintenance, intervenant":
      "Profiles: administrator, maintenance manager, technician",

    // --- Boutons ---
    "➕ Nouvelle machine": "➕ New machine", "➕ Nouvel utilisateur": "➕ New user",
    "➕ Nouvelle anomalie": "➕ New issue",
    "➕ Ajouter une tâche manuellement": "➕ Add a task manually",
    "📥 Importer un manuel PDF": "📥 Import a PDF manual",
    "🔍 Analyser": "🔍 Analyse", "📖 Ouvrir": "📖 Open",
    "📖 Voir dans le manuel": "📖 View in the manual",
    "✅ Activer V": "✅ Activate version", "✏️ Modifier": "✏️ Edit",
    "✅ Valider la sélection": "✅ Approve selection", "🔗 Fusionner": "🔗 Merge",
    "⚙️ Générer le planning": "⚙️ Generate schedule", "📄 Exporter PDF": "📄 Export PDF",
    "🖨️ Checklists": "🖨️ Checklists", "🖨️ Checklist PDF": "🖨️ Checklist PDF",
    "🖨️ Imprimer les checklists de la semaine": "🖨️ Print this week's checklists",
    "🖨️ Imprimer les checklists du jour": "🖨️ Print today's checklists",
    "🔴 Intervention urgente": "🔴 Urgent work order",
    "📚 Importer & analyser un manuel": "📚 Import & analyse a manual",
    "👤 Affecter": "👤 Assign", "▶ Réaliser": "▶ Perform", "Filtrer": "Filter",
    "Annuler": "Cancel", "Enregistrer": "Save", "Fermer": "Close", "Créer": "Create",
    "Importer": "Import", "Tout cocher": "Select all", "Tout décocher": "Deselect all",
    "Enregistrer les tâches sélectionnées": "Save selected tasks",
    "💾 Enregistrer sans clôturer": "💾 Save without closing",
    "✅ Terminer l'intervention": "✅ Complete work order",
    "📷 Ajouter une photo": "📷 Add a photo",
    "⚠️ Déclarer une anomalie": "⚠️ Report an issue",
    "💾 Sauvegarder maintenant": "💾 Back up now", "♻️ Restaurer": "♻️ Restore",
    "💾 Enregistrer": "💾 Save", "🗑️ Supprimer": "🗑️ Delete", "Désactiver": "Deactivate",
    "📄 Historique PDF": "📄 History PDF", "📄 Anomalies PDF": "📄 Issues PDF",
    "📄 Exporter le rapport PDF": "📄 Export report PDF", "📄 Fiche PDF": "📄 Machine sheet PDF",
    "🔢 Compteur": "🔢 Meter", "🧾 Tâches": "🧾 Tasks", "✅ Valider": "✅ Approve",
    "Valider": "Approve", "Mois": "Month", "Année": "Year", "Liste": "List",
    "Créer l'intervention": "Create work order", "Déjà validée": "Already approved",

    // --- Colonnes de tableaux ---
    "Date": "Date", "Heure": "Time", "Machine": "Machine", "Tâche": "Task",
    "Intervenant": "Technician", "Statut": "Status", "Actions": "Actions", "Manuel": "Manual",
    "Fabricant": "Manufacturer", "Version": "Version", "Pages": "Pages", "Tâches": "Tasks",
    "Import": "Import", "Type": "Type", "Fréquence": "Frequency", "Durée": "Duration",
    "Source": "Source", "Étapes": "Steps", "Confiance": "Confidence", "Résultat": "Result",
    "Observation": "Note", "Observations": "Notes", "Validée": "Approved", "Nom": "Name",
    "Rôle": "Role", "Email": "Email", "Téléphone": "Phone", "Actif": "Active",
    "Composant": "Component", "Description": "Description", "Gravité": "Severity",
    "Action corrective": "Corrective action", "Responsable": "Owner", "État": "State",
    "Fichier": "File", "Taille": "Size", "Référence": "Reference", "Marque": "Brand",
    "Interventions": "Work orders", "Temps": "Time", "Temps total": "Total time",
    "Conformes": "Compliant", "Mesure": "Measurement", "Commentaire": "Comment",
    "Opération": "Operation", "Réalisée": "Done", "Anomalie": "Issue",
    "Mesure / valeur": "Measurement / value",

    // --- Indicateurs ---
    "🔴 En retard": "🔴 Overdue", "🟠 Aujourd'hui": "🟠 Today", "🟡 Cette semaine": "🟡 This week",
    "✅ Réalisées": "✅ Completed", "⚠️ Anomalies ouvertes": "⚠️ Open issues",
    "🧾 Tâches à valider": "🧾 Tasks to approve", "Machines en service": "Machines running",
    "Machines en maintenance": "Machines under maintenance",
    "Planifiées": "Scheduled", "Réalisées": "Completed", "Non réalisées": "Not done",
    "En retard": "Overdue", "Reportées": "Postponed", "Annulées": "Cancelled",
    "Taux de réalisation": "Completion rate", "Taux de retard": "Overdue rate",
    "Total": "Total", "Critiques": "Critical", "Majeures": "Major", "Mineures": "Minor",
    "Ouvertes": "Open", "En cours": "In progress", "Résolues": "Resolved",
    "Temps moyen": "Average time", "Rapport maintenance": "Maintenance report",
    "Rapport anomalies": "Issue report", "Indicateurs": "Key figures",
    "Interventions par machine": "Work orders per machine",
    "Interventions par intervenant": "Work orders per technician",

    // --- États / étiquettes ---
    "🟢 En service": "🟢 Running", "🟡 Maintenance": "🟡 Maintenance",
    "🟠 Arrêt planifié": "🟠 Planned stop", "🔴 En panne": "🔴 Breakdown",
    "⚫ Hors service": "⚫ Out of service",
    "Planifiée": "Scheduled", "Non réalisée": "Not done", "Reportée": "Postponed",
    "Annulée": "Cancelled", "Active": "Active", "Archivée": "Archived",
    "À valider": "To approve", "Refusée": "Rejected",
    "🔴 Critique": "🔴 Critical", "🟠 Majeure": "🟠 Major", "🟡 Mineure": "🟡 Minor",
    "Ouverte": "Open", "Résolue": "Resolved",
    "✅ Conforme": "✅ Compliant", "❌ Non conforme": "❌ Non-compliant",
    "⚠️ Avec observation": "⚠️ With observation", "❌ Non réalisée": "❌ Not done",
    "☑ Réalisée": "☑ Done", "⚠️ Avec anomalie": "⚠️ With issue", "☐ Non réalisée": "☐ Not done",

    // --- Formulaires ---
    "Nom de la machine *": "Machine name *", "Numéro de série": "Serial number",
    "Numéro interne": "Internal number", "Site": "Site", "Atelier": "Workshop",
    "Ligne de production": "Production line", "Date de mise en service": "Commissioning date",
    "Modèle": "Model", "Nom du compteur": "Meter name", "Unité": "Unit",
    "Valeur actuelle": "Current value",
    "Valeur actuelle du compteur": "Current meter reading",
    "Machine concernée": "Related machine", "Nom du manuel": "Manual name",
    "Date du document": "Document date", "Numéro du document": "Document number",
    "Fichier PDF *": "PDF file *", "Machine cible": "Target machine",
    "Machine *": "Machine *", "Numéro de fiche": "Sheet number", "Nom de la tâche *": "Task name *",
    "Type de maintenance": "Maintenance type", "Type de fréquence": "Frequency type",
    "Valeur de fréquence": "Frequency value", "Condition de déclenchement": "Trigger condition",
    "Durée prévue (min)": "Planned duration (min)", "Priorité": "Priority",
    "État machine requis": "Required machine state", "Personnel nécessaire": "Required staff",
    "Matériel": "Tools & materials", "EPI": "PPE",
    "Instructions / procédure": "Instructions / procedure",
    "Consigne de sécurité (affichée avant intervention)": "Safety instruction (shown before work)",
    "Étapes de la checklist (une par ligne)": "Checklist steps (one per line)",
    "Date prévue": "Planned date", "Heure prévue": "Planned time",
    "Compteur machine (relevé)": "Machine meter reading", "Heure de fin": "End time",
    "Résultat global": "Overall result", "Signature (nom de l'intervenant)": "Signature (technician name)",
    "Nom complet *": "Full name *", "Identifiant *": "Username *", "Mot de passe *": "Password *",
    "Nouveau mot de passe (facultatif)": "New password (optional)",
    "Société": "Company", "Alerte : jours d'avance": "Alert: days ahead",
    "Alerte compteur : marge": "Meter alert: margin",
    "Sauvegarde automatique": "Automatic backup", "Quotidienne": "Daily",
    "Hebdomadaire": "Weekly", "Désactivée": "Disabled",
    "Titre / panne": "Title / failure", "Urgente": "Urgent",
    "Corrective (panne)": "Corrective (breakdown)",
    "Description / diagnostic (une étape par ligne)": "Description / diagnosis (one step per line)",
    "Date d'intervention": "Work order date",
    "Calendaire": "Calendar-based", "Compteur machine": "Machine meter",
    "Conditionnelle": "Condition-based", "Ponctuelle": "One-off",
    "Jours": "Days", "Mois": "Months", "Heures de fonctionnement": "Operating hours",
    "Mètres produits": "Metres produced", "Cycles": "Cycles", "Coupes": "Cuts",
    "Heures (h)": "Hours (h)", "Mètres produits (m)": "Metres produced (m)", "Autre": "Other",
    "Basse": "Low", "Normale": "Normal", "Haute": "High", "Critique": "Critical",
    "Toutes": "All", "Tous": "All", "Proposées (à valider)": "Proposed (to approve)",
    "Validées": "Approved", "Refusées": "Rejected", "Français": "French", "Anglais": "English",
    "Italien": "Italian", "Allemand": "German", "Espagnol": "Spanish", "Arabe": "Arabic",

    // --- Divers ---
    "Aucune maintenance": "No maintenance", "Aucune alerte": "No alerts",
    "Aucune anomalie": "No issues", "Aucune tâche": "No tasks",
    "Aucun manuel importé": "No manual imported",
    "Aucune machine enregistrée": "No machine registered",
    "Aucune sauvegarde": "No backup", "Aucun résultat": "No result",
    "Aucune intervention enregistrée": "No work order recorded",
    "Aucune intervention planifiée": "No scheduled work order",
    "Aucune alerte active 👍": "No active alerts 👍",
    "Checklist": "Checklist", "Checklist générée": "Generated checklist",
    "Checklist des opérations": "Operations checklist",
    "Instructions / procédure": "Instructions / procedure",
    "⚠️ Consigne de sécurité": "⚠️ Safety instruction",
    "⚠️ Consigne de sécurité — lire avant intervention":
      "⚠️ Safety instruction — read before starting",
    "J'ai lu et compris la consigne": "I have read and understood the instruction",
    "📅 Alertes calendrier": "📅 Calendar alerts", "🔢 Alertes compteur": "🔢 Meter alerts",
    "⚠️ Alertes anomalies": "⚠️ Issue alerts",
    "🟡 Interventions en cours": "🟡 Work orders in progress",
    "À réaliser": "To do", "Dernières interventions": "Latest work orders",
    "Paramètres généraux": "General settings", "💾 Sauvegardes": "💾 Backups",
    "Recherche :": "Search:", "Lundi": "Monday", "Mardi": "Tuesday", "Mercredi": "Wednesday",
    "Jeudi": "Thursday", "Vendredi": "Friday", "Samedi": "Saturday", "Dimanche": "Sunday",
    "Janvier": "January", "Février": "February", "Mars": "March", "Avril": "April",
    "Mai": "May", "Juin": "June", "Juillet": "July", "Août": "August",
    "Septembre": "September", "Octobre": "October", "Novembre": "November",
    "Décembre": "December",
  };

  const AR = {
    "Gestion et suivi de la maintenance préventive des machines": "إدارة ومتابعة الصيانة الوقائية للآلات",
    "Identifiant": "اسم المستخدم", "Mot de passe": "كلمة المرور", "Se connecter": "تسجيل الدخول",
    "Compte par défaut :": "الحساب الافتراضي:", "Déconnexion": "تسجيل الخروج",
    "Pilotage": "القيادة", "Parc & documents": "الآلات والوثائق", "Terrain": "الميدان",
    "Analyse": "التحليل", "Administration": "الإدارة", "Chargement…": "جارٍ التحميل…",
    "📊 Tableau de bord": "📊 لوحة القيادة", "🔔 Maintenance du jour": "🔔 صيانة اليوم",
    "📅 Calendrier": "📅 الرزنامة", "⚠️ Alertes": "⚠️ التنبيهات", "🏭 Machines": "🏭 الآلات",
    "📚 Manuels": "📚 الأدلة", "🧾 Tâches de maintenance": "🧾 مهام الصيانة",
    "🛠️ Interventions": "🛠️ التدخلات", "⚠️ Anomalies": "⚠️ الأعطال",
    "🗂️ Historique": "🗂️ السجل", "📈 Rapports & statistiques": "📈 التقارير والإحصائيات",
    "👥 Utilisateurs": "👥 المستخدمون", "⚙️ Paramètres & sauvegarde": "⚙️ الإعدادات والنسخ الاحتياطي",
    "Langue": "اللغة",
    "Rechercher machine, N° maintenance, intervenant…": "ابحث عن آلة أو رقم صيانة أو تقني…",
    "Administrateur": "مدير النظام", "Responsable maintenance": "مسؤول الصيانة",
    "Intervenant": "تقني",

    "Tableau de bord maintenance": "لوحة قيادة الصيانة",
    "Maintenance du jour": "صيانة اليوم", "Calendrier de maintenance": "رزنامة الصيانة",
    "Alertes": "التنبيهات", "Machines": "الآلات", "Bibliothèque des manuels": "مكتبة الأدلة",
    "Tâches de maintenance": "مهام الصيانة", "Interventions": "التدخلات",
    "Anomalies": "الأعطال", "Historique des interventions": "سجل التدخلات",
    "Rapports & statistiques": "التقارير والإحصائيات", "Utilisateurs": "المستخدمون",
    "Paramètres & sauvegarde": "الإعدادات والنسخ الاحتياطي", "Résultats de recherche": "نتائج البحث",

    "interventions à réaliser": "تدخلات يجب إنجازها",
    "Vue d'ensemble au": "نظرة عامة بتاريخ",
    "Vue mensuelle des interventions planifiées": "عرض شهري للتدخلات المبرمجة",
    "Vue annuelle des interventions planifiées": "عرض سنوي للتدخلات المبرمجة",
    "Échéances calendaires, seuils de compteurs et anomalies non résolues":
      "المواعيد الزمنية وعتبات العدادات والأعطال غير المعالجة",
    "Parc machines, compteurs et documentation associée": "الآلات والعدادات والوثائق المرتبطة",
    "Importez le manuel d'une machine, puis lancez l'analyse automatique pour en extraire les opérations de maintenance.":
      "استورد دليل الآلة ثم شغّل التحليل الآلي لاستخراج عمليات الصيانة.",
    "Validation des tâches extraites des manuels et gestion des fiches de maintenance":
      "التحقق من المهام المستخرجة من الأدلة وإدارة بطاقات الصيانة",
    "Réalisation des maintenances et validation des checklists":
      "إنجاز عمليات الصيانة والتحقق من قوائم المراجعة",
    "Suivi des anomalies détectées et des actions correctives":
      "متابعة الأعطال المكتشفة والإجراءات التصحيحية",
    "Toutes les interventions réalisées sont conservées, même après création d'une nouvelle échéance.":
      "تُحفظ جميع التدخلات المنجزة حتى بعد إنشاء موعد جديد.",
    "Profils : administrateur, responsable maintenance, intervenant":
      "الملفات: مدير النظام، مسؤول الصيانة، تقني",

    "➕ Nouvelle machine": "➕ آلة جديدة", "➕ Nouvel utilisateur": "➕ مستخدم جديد",
    "➕ Nouvelle anomalie": "➕ عطل جديد",
    "➕ Ajouter une tâche manuellement": "➕ إضافة مهمة يدويًا",
    "📥 Importer un manuel PDF": "📥 استيراد دليل PDF",
    "🔍 Analyser": "🔍 تحليل", "📖 Ouvrir": "📖 فتح",
    "📖 Voir dans le manuel": "📖 عرض في الدليل",
    "✅ Activer V": "✅ تفعيل النسخة", "✏️ Modifier": "✏️ تعديل",
    "✅ Valider la sélection": "✅ اعتماد المحدد", "🔗 Fusionner": "🔗 دمج",
    "⚙️ Générer le planning": "⚙️ توليد البرنامج", "📄 Exporter PDF": "📄 تصدير PDF",
    "🖨️ Checklists": "🖨️ قوائم المراجعة", "🖨️ Checklist PDF": "🖨️ قائمة المراجعة PDF",
    "🖨️ Imprimer les checklists de la semaine": "🖨️ طباعة قوائم مراجعة الأسبوع",
    "🖨️ Imprimer les checklists du jour": "🖨️ طباعة قوائم مراجعة اليوم",
    "🔴 Intervention urgente": "🔴 تدخل عاجل",
    "📚 Importer & analyser un manuel": "📚 استيراد وتحليل دليل",
    "👤 Affecter": "👤 تعيين", "▶ Réaliser": "▶ إنجاز", "Filtrer": "تصفية",
    "Annuler": "إلغاء", "Enregistrer": "حفظ", "Fermer": "إغلاق", "Créer": "إنشاء",
    "Importer": "استيراد", "Tout cocher": "تحديد الكل", "Tout décocher": "إلغاء التحديد",
    "Enregistrer les tâches sélectionnées": "حفظ المهام المحددة",
    "💾 Enregistrer sans clôturer": "💾 حفظ دون إنهاء",
    "✅ Terminer l'intervention": "✅ إنهاء التدخل",
    "📷 Ajouter une photo": "📷 إضافة صورة",
    "⚠️ Déclarer une anomalie": "⚠️ الإبلاغ عن عطل",
    "💾 Sauvegarder maintenant": "💾 نسخ احتياطي الآن", "♻️ Restaurer": "♻️ استعادة",
    "💾 Enregistrer": "💾 حفظ", "🗑️ Supprimer": "🗑️ حذف", "Désactiver": "تعطيل",
    "📄 Historique PDF": "📄 السجل PDF", "📄 Anomalies PDF": "📄 الأعطال PDF",
    "📄 Exporter le rapport PDF": "📄 تصدير التقرير PDF", "📄 Fiche PDF": "📄 بطاقة الآلة PDF",
    "🔢 Compteur": "🔢 عداد", "🧾 Tâches": "🧾 المهام", "✅ Valider": "✅ اعتماد",
    "Valider": "اعتماد", "Mois": "شهر", "Année": "سنة", "Liste": "قائمة",
    "Créer l'intervention": "إنشاء التدخل", "Déjà validée": "معتمدة مسبقًا",

    "Date": "التاريخ", "Heure": "الساعة", "Machine": "الآلة", "Tâche": "المهمة",
    "Intervenant": "التقني", "Statut": "الحالة", "Actions": "إجراءات", "Manuel": "الدليل",
    "Fabricant": "الصانع", "Version": "النسخة", "Pages": "الصفحات", "Tâches": "المهام",
    "Import": "الاستيراد", "Type": "النوع", "Fréquence": "الدورية", "Durée": "المدة",
    "Source": "المصدر", "Étapes": "الخطوات", "Confiance": "الثقة", "Résultat": "النتيجة",
    "Observation": "ملاحظة", "Observations": "ملاحظات", "Validée": "معتمدة", "Nom": "الاسم",
    "Rôle": "الدور", "Email": "البريد الإلكتروني", "Téléphone": "الهاتف", "Actif": "نشط",
    "Composant": "المكوّن", "Description": "الوصف", "Gravité": "الخطورة",
    "Action corrective": "الإجراء التصحيحي", "Responsable": "المسؤول", "État": "الحالة",
    "Fichier": "الملف", "Taille": "الحجم", "Référence": "المرجع", "Marque": "العلامة",
    "Interventions": "التدخلات", "Temps": "الوقت", "Temps total": "الوقت الإجمالي",
    "Conformes": "مطابقة", "Mesure": "قياس", "Commentaire": "تعليق",
    "Opération": "العملية", "Réalisée": "منجزة", "Anomalie": "عطل",
    "Mesure / valeur": "القياس / القيمة",

    "🔴 En retard": "🔴 متأخرة", "🟠 Aujourd'hui": "🟠 اليوم", "🟡 Cette semaine": "🟡 هذا الأسبوع",
    "✅ Réalisées": "✅ منجزة", "⚠️ Anomalies ouvertes": "⚠️ أعطال مفتوحة",
    "🧾 Tâches à valider": "🧾 مهام للاعتماد", "Machines en service": "آلات قيد التشغيل",
    "Machines en maintenance": "آلات قيد الصيانة",
    "Planifiées": "مبرمجة", "Réalisées": "منجزة", "Non réalisées": "غير منجزة",
    "En retard": "متأخرة", "Reportées": "مؤجلة", "Annulées": "ملغاة",
    "Taux de réalisation": "نسبة الإنجاز", "Taux de retard": "نسبة التأخر",
    "Total": "المجموع", "Critiques": "حرجة", "Majeures": "كبيرة", "Mineures": "صغيرة",
    "Ouvertes": "مفتوحة", "En cours": "قيد التنفيذ", "Résolues": "معالجة",
    "Temps moyen": "متوسط الوقت", "Rapport maintenance": "تقرير الصيانة",
    "Rapport anomalies": "تقرير الأعطال", "Indicateurs": "المؤشرات",
    "Interventions par machine": "التدخلات حسب الآلة",
    "Interventions par intervenant": "التدخلات حسب التقني",

    "🟢 En service": "🟢 قيد التشغيل", "🟡 Maintenance": "🟡 صيانة",
    "🟠 Arrêt planifié": "🟠 توقف مبرمج", "🔴 En panne": "🔴 معطلة",
    "⚫ Hors service": "⚫ خارج الخدمة",
    "Planifiée": "مبرمجة", "Non réalisée": "غير منجزة", "Reportée": "مؤجلة",
    "Annulée": "ملغاة", "Active": "نشطة", "Archivée": "مؤرشفة",
    "À valider": "للاعتماد", "Refusée": "مرفوضة",
    "🔴 Critique": "🔴 حرج", "🟠 Majeure": "🟠 كبير", "🟡 Mineure": "🟡 صغير",
    "Ouverte": "مفتوح", "Résolue": "معالج",
    "✅ Conforme": "✅ مطابق", "❌ Non conforme": "❌ غير مطابق",
    "⚠️ Avec observation": "⚠️ مع ملاحظة", "❌ Non réalisée": "❌ غير منجزة",
    "☑ Réalisée": "☑ منجزة", "⚠️ Avec anomalie": "⚠️ مع عطل", "☐ Non réalisée": "☐ غير منجزة",

    "Nom de la machine *": "اسم الآلة *", "Numéro de série": "الرقم التسلسلي",
    "Numéro interne": "الرقم الداخلي", "Site": "الموقع", "Atelier": "الورشة",
    "Ligne de production": "خط الإنتاج", "Date de mise en service": "تاريخ التشغيل",
    "Modèle": "الطراز", "Nom du compteur": "اسم العداد", "Unité": "الوحدة",
    "Valeur actuelle": "القيمة الحالية", "Valeur actuelle du compteur": "القراءة الحالية للعداد",
    "Machine concernée": "الآلة المعنية", "Nom du manuel": "اسم الدليل",
    "Date du document": "تاريخ الوثيقة", "Numéro du document": "رقم الوثيقة",
    "Fichier PDF *": "ملف PDF *", "Machine cible": "الآلة المستهدفة",
    "Machine *": "الآلة *", "Numéro de fiche": "رقم البطاقة", "Nom de la tâche *": "اسم المهمة *",
    "Type de maintenance": "نوع الصيانة", "Type de fréquence": "نوع الدورية",
    "Valeur de fréquence": "قيمة الدورية", "Condition de déclenchement": "شرط التنفيذ",
    "Durée prévue (min)": "المدة المتوقعة (دقيقة)", "Priorité": "الأولوية",
    "État machine requis": "حالة الآلة المطلوبة", "Personnel nécessaire": "العمالة اللازمة",
    "Matériel": "العتاد", "EPI": "معدات الحماية",
    "Instructions / procédure": "التعليمات / الإجراء",
    "Consigne de sécurité (affichée avant intervention)": "تعليمة السلامة (تُعرض قبل التدخل)",
    "Étapes de la checklist (une par ligne)": "خطوات قائمة المراجعة (واحدة في كل سطر)",
    "Date prévue": "التاريخ المبرمج", "Heure prévue": "الساعة المبرمجة",
    "Compteur machine (relevé)": "قراءة عداد الآلة", "Heure de fin": "ساعة الانتهاء",
    "Résultat global": "النتيجة الإجمالية", "Signature (nom de l'intervenant)": "التوقيع (اسم التقني)",
    "Nom complet *": "الاسم الكامل *", "Identifiant *": "اسم المستخدم *", "Mot de passe *": "كلمة المرور *",
    "Nouveau mot de passe (facultatif)": "كلمة مرور جديدة (اختياري)",
    "Société": "المؤسسة", "Alerte : jours d'avance": "تنبيه: عدد الأيام المسبقة",
    "Alerte compteur : marge": "تنبيه العداد: الهامش",
    "Sauvegarde automatique": "نسخ احتياطي تلقائي", "Quotidienne": "يومي",
    "Hebdomadaire": "أسبوعي", "Désactivée": "معطل",
    "Titre / panne": "العنوان / العطل", "Urgente": "عاجل",
    "Corrective (panne)": "تصحيحية (عطل)",
    "Description / diagnostic (une étape par ligne)": "الوصف / التشخيص (خطوة في كل سطر)",
    "Date d'intervention": "تاريخ التدخل",
    "Calendaire": "زمنية", "Compteur machine": "عداد الآلة",
    "Conditionnelle": "شرطية", "Ponctuelle": "ظرفية",
    "Jours": "أيام", "Mois": "أشهر", "Heures de fonctionnement": "ساعات التشغيل",
    "Mètres produits": "الأمتار المنتجة", "Cycles": "الدورات", "Coupes": "القطعات",
    "Heures (h)": "ساعات (h)", "Mètres produits (m)": "أمتار (m)", "Autre": "أخرى",
    "Basse": "منخفضة", "Normale": "عادية", "Haute": "عالية", "Critique": "حرجة",
    "Toutes": "الكل", "Tous": "الكل", "Proposées (à valider)": "مقترحة (للاعتماد)",
    "Validées": "معتمدة", "Refusées": "مرفوضة", "Français": "الفرنسية", "Anglais": "الإنجليزية",
    "Italien": "الإيطالية", "Allemand": "الألمانية", "Espagnol": "الإسبانية", "Arabe": "العربية",

    "Aucune maintenance": "لا توجد صيانة", "Aucune alerte": "لا توجد تنبيهات",
    "Aucune anomalie": "لا توجد أعطال", "Aucune tâche": "لا توجد مهام",
    "Aucun manuel importé": "لم يتم استيراد أي دليل",
    "Aucune machine enregistrée": "لا توجد آلات مسجلة",
    "Aucune sauvegarde": "لا توجد نسخ احتياطية", "Aucun résultat": "لا توجد نتائج",
    "Aucune intervention enregistrée": "لا توجد تدخلات مسجلة",
    "Aucune intervention planifiée": "لا توجد تدخلات مبرمجة",
    "Aucune alerte active 👍": "لا توجد تنبيهات نشطة 👍",
    "Checklist": "قائمة المراجعة", "Checklist générée": "قائمة المراجعة المولّدة",
    "Checklist des opérations": "قائمة مراجعة العمليات",
    "⚠️ Consigne de sécurité": "⚠️ تعليمة السلامة",
    "⚠️ Consigne de sécurité — lire avant intervention": "⚠️ تعليمة السلامة — تُقرأ قبل التدخل",
    "J'ai lu et compris la consigne": "لقد قرأت التعليمة وفهمتها",
    "📅 Alertes calendrier": "📅 تنبيهات الرزنامة", "🔢 Alertes compteur": "🔢 تنبيهات العدادات",
    "⚠️ Alertes anomalies": "⚠️ تنبيهات الأعطال",
    "🟡 Interventions en cours": "🟡 تدخلات قيد التنفيذ",
    "À réaliser": "للإنجاز", "Dernières interventions": "آخر التدخلات",
    "Paramètres généraux": "الإعدادات العامة", "💾 Sauvegardes": "💾 النسخ الاحتياطية",
    "Recherche :": "البحث:", "Lundi": "الإثنين", "Mardi": "الثلاثاء", "Mercredi": "الأربعاء",
    "Jeudi": "الخميس", "Vendredi": "الجمعة", "Samedi": "السبت", "Dimanche": "الأحد",
    "Janvier": "جانفي", "Février": "فيفري", "Mars": "مارس", "Avril": "أفريل",
    "Mai": "ماي", "Juin": "جوان", "Juillet": "جويلية", "Août": "أوت",
    "Septembre": "سبتمبر", "Octobre": "أكتوبر", "Novembre": "نوفمبر", "Décembre": "ديسمبر",
  };

  // Motifs dynamiques (phrases contenant des nombres ou des noms)
  const MOTIFS = {
    en: [
      [/^Maintenances du jour \((\d+)\)$/, "Today's maintenance ($1)"],
      [/^En retard \((\d+)\)$/, "Overdue ($1)"],
      [/^🔴 En retard \((\d+)\)$/, "🔴 Overdue ($1)"],
      [/^🟠 Aujourd'hui \((\d+)\)$/, "🟠 Today ($1)"],
      [/^🟡 En cours \((\d+)\)$/, "🟡 In progress ($1)"],
      [/^🟡 Interventions en cours \((\d+)\)$/, "🟡 Work orders in progress ($1)"],
      [/^À réaliser \((\d+)\)$/, "To do ($1)"],
      [/^📅 Alertes calendrier \((\d+)\)$/, "📅 Calendar alerts ($1)"],
      [/^🔢 Alertes compteur \((\d+)\)$/, "🔢 Meter alerts ($1)"],
      [/^⚠️ Alertes anomalies \((\d+)\)$/, "⚠️ Issue alerts ($1)"],
      [/^Tâches détectées — (\d+) proposition\(s\)$/, "Detected tasks — $1 proposal(s)"],
      [/^(\d+) tâche\(s\) en attente de validation\.$/, "$1 task(s) awaiting approval."],
      [/^✅ Valider et planifier ces (\d+) tâche\(s\)$/, "✅ Approve and schedule these $1 task(s)"],
      [/^Historique des interventions \((\d+)\)$/, "Work order history ($1)"],
      [/^(\d+) intervention\(s\)$/, "$1 work order(s)"],
      [/^Période du (.+) au (.+)$/, "Period from $1 to $2"],
      [/^Vue d'ensemble au (.+)$/, "Overview as of $1"],
      [/^(.+) — interventions à réaliser$/, "$1 — work orders to perform"],
      [/^Fiche de maintenance N° (.+)$/, "Maintenance sheet no. $1"],
      [/^Maintenance N° (.+)$/, "Maintenance no. $1"],
      [/^Modifier la tâche N° (.+)$/, "Edit task no. $1"],
      [/^Nouvelle tâche de maintenance$/, "New maintenance task"],
      [/^Modifier la machine$/, "Edit machine"],
      [/^Nouveau compteur machine$/, "New machine meter"],
      [/^Relevé — (.+)$/, "Reading — $1"],
      [/^Affectation de l'intervention$/, "Work order assignment"],
      [/^🔴 Intervention urgente \/ corrective$/, "🔴 Urgent / corrective work order"],
      [/^🛠️ Intervention — (.*)$/, "🛠️ Work order — $1"],
      [/^⚠️ Nouvelle anomalie$/, "⚠️ New issue"],
      [/^Modifier l'anomalie$/, "Edit issue"],
      [/^Importer un manuel de maintenance \(PDF\)$/, "Import a maintenance manual (PDF)"],
      [/^Page (\d+)$/, "Page $1"],
      [/^Modifier l'utilisateur$/, "Edit user"], [/^Nouvel utilisateur$/, "New user"],
    ],
    ar: [
      [/^Maintenances du jour \((\d+)\)$/, "صيانة اليوم ($1)"],
      [/^En retard \((\d+)\)$/, "متأخرة ($1)"],
      [/^🔴 En retard \((\d+)\)$/, "🔴 متأخرة ($1)"],
      [/^🟠 Aujourd'hui \((\d+)\)$/, "🟠 اليوم ($1)"],
      [/^🟡 En cours \((\d+)\)$/, "🟡 قيد التنفيذ ($1)"],
      [/^🟡 Interventions en cours \((\d+)\)$/, "🟡 تدخلات قيد التنفيذ ($1)"],
      [/^À réaliser \((\d+)\)$/, "للإنجاز ($1)"],
      [/^📅 Alertes calendrier \((\d+)\)$/, "📅 تنبيهات الرزنامة ($1)"],
      [/^🔢 Alertes compteur \((\d+)\)$/, "🔢 تنبيهات العدادات ($1)"],
      [/^⚠️ Alertes anomalies \((\d+)\)$/, "⚠️ تنبيهات الأعطال ($1)"],
      [/^Tâches détectées — (\d+) proposition\(s\)$/, "المهام المكتشفة — $1 اقتراح"],
      [/^(\d+) tâche\(s\) en attente de validation\.$/, "$1 مهمة في انتظار الاعتماد."],
      [/^✅ Valider et planifier ces (\d+) tâche\(s\)$/, "✅ اعتماد وبرمجة $1 مهمة"],
      [/^Historique des interventions \((\d+)\)$/, "سجل التدخلات ($1)"],
      [/^(\d+) intervention\(s\)$/, "$1 تدخل"],
      [/^Période du (.+) au (.+)$/, "الفترة من $1 إلى $2"],
      [/^Vue d'ensemble au (.+)$/, "نظرة عامة بتاريخ $1"],
      [/^(.+) — interventions à réaliser$/, "$1 — تدخلات يجب إنجازها"],
      [/^Fiche de maintenance N° (.+)$/, "بطاقة صيانة رقم $1"],
      [/^Maintenance N° (.+)$/, "صيانة رقم $1"],
      [/^Modifier la tâche N° (.+)$/, "تعديل المهمة رقم $1"],
      [/^Nouvelle tâche de maintenance$/, "مهمة صيانة جديدة"],
      [/^Modifier la machine$/, "تعديل الآلة"],
      [/^Nouveau compteur machine$/, "عداد آلة جديد"],
      [/^Relevé — (.+)$/, "قراءة — $1"],
      [/^Affectation de l'intervention$/, "تعيين التدخل"],
      [/^🔴 Intervention urgente \/ corrective$/, "🔴 تدخل عاجل / تصحيحي"],
      [/^🛠️ Intervention — (.*)$/, "🛠️ تدخل — $1"],
      [/^⚠️ Nouvelle anomalie$/, "⚠️ عطل جديد"],
      [/^Modifier l'anomalie$/, "تعديل العطل"],
      [/^Importer un manuel de maintenance \(PDF\)$/, "استيراد دليل صيانة (PDF)"],
      [/^Page (\d+)$/, "صفحة $1"],
      [/^Modifier l'utilisateur$/, "تعديل المستخدم"], [/^Nouvel utilisateur$/, "مستخدم جديد"],
    ],
  };

  const LANGUES = {
    fr: { nom: "Français", drapeau: "🇫🇷", dir: "ltr", dict: {}, motifs: [] },
    en: { nom: "English", drapeau: "🇬🇧", dir: "ltr", dict: EN, motifs: MOTIFS.en },
    ar: { nom: "العربية", drapeau: "🇩🇿", dir: "rtl", dict: AR, motifs: MOTIFS.ar },
  };

  let courante = localStorage.getItem("mm_langue") || "fr";
  if (!LANGUES[courante]) courante = "fr";

  function langue() { return courante; }

  function definir(code) {
    if (!LANGUES[code]) return;
    courante = code;
    localStorage.setItem("mm_langue", code);
    document.documentElement.lang = code;
    document.documentElement.dir = LANGUES[code].dir;
    document.body.dir = LANGUES[code].dir;
  }

  /** Traduit une chaîne (dictionnaire exact, puis motifs dynamiques). */
  function t(texte) {
    if (courante === "fr" || !texte) return texte;
    const langue = LANGUES[courante];
    const brut = String(texte).trim();
    if (!brut) return texte;
    if (langue.dict[brut] !== undefined) {
      return String(texte).replace(brut, langue.dict[brut]);
    }
    for (const [motif, remplacement] of langue.motifs) {
      if (motif.test(brut)) {
        return String(texte).replace(brut, brut.replace(motif, remplacement));
      }
    }
    return texte;
  }

  /** Traduit tous les textes visibles d'un élément (après rendu HTML). */
  function traduire(racine) {
    if (courante === "fr" || !racine) return;
    const parcours = document.createTreeWalker(racine, NodeFilter.SHOW_TEXT, {
      acceptNode: n => (n.parentNode && ["SCRIPT", "STYLE"].includes(n.parentNode.nodeName))
        ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT,
    });
    const noeuds = [];
    while (parcours.nextNode()) noeuds.push(parcours.currentNode);
    noeuds.forEach(n => {
      const traduit = t(n.nodeValue);
      if (traduit !== n.nodeValue) n.nodeValue = traduit;
    });
    racine.querySelectorAll("[placeholder]").forEach(el => {
      el.placeholder = t(el.placeholder);
    });
    racine.querySelectorAll("[title]").forEach(el => { el.title = t(el.title); });
    racine.querySelectorAll("option").forEach(o => {
      const traduit = t(o.textContent);
      if (traduit !== o.textContent) o.textContent = traduit;
    });
  }

  return { LANGUES, langue, definir, t, traduire };
})();
