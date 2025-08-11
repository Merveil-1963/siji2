from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register_view, name="register"),
    
    # Dashboards par rôle
    path("dashboard/procureur/", views.dashboard_procureur, name="dashboard_procureur"),
    path("dashboard/magistrat/", views.dashboard_magistrat, name="dashboard_magistrat"),
    path("dashboard/secretaire/", views.dashboard_secretaire, name="dashboard_secretaire"),
    path("dashboard/chef-division/", views.dashboard_chef_division, name="dashboard_chef_division"),
    path("dashboard/greffier/", views.dashboard_greffier, name="dashboard_greffier"),
    path("dashboard/inspecteur/", views.dashboard_inspecteur, name="dashboard_inspecteur"),
    path("dashboard/dgm/", views.dashboard_dgm, name="dashboard_dgm"),
    path("dashboard/police/", views.dashboard_police, name="dashboard_police"),
    path("dashboard/chef-prison/", views.dashboard_chef_prison, name="dashboard_chef_prison"),
    path("dashboard/civil/", views.dashboard_civil, name="dashboard_civil"),
    path("dashboard/civil/presume/", views.dashboard_civil_presume, name="dashboard_civil_presume"),
    path("dashboard/militaire/", views.dashboard_militaire, name="dashboard_militaire"),
    path("dashboard/bcs/", views.dashboard_bcs, name="dashboard_bcs"),
    path("dashboard/csc/", views.dashboard_csc, name="dashboard_csc"),

    # Fonctionnalités OPJ
    path("dashboard/militaire/creer-dossier/", views.creer_dossier_judiciaire_view, name="creer_dossier_judiciaire"),
    path("dashboard/militaire/liste-dossiers/", views.liste_dossiers_opj, name="liste_dossiers_opj"),
    path("dashboard/militaire/dossier/<str:numerodossier>/transmettre-parquet/", views.transmettre_dossier_parquet_view, name="transmettre_dossier_parquet"),
    path("dashboard/militaire/dossier/<str:numerodossier>/", views.detail_dossier, name="detail_dossier"),
    path("dashboard/militaire/dossier/<str:pk>/modifier/", views.modifier_dossier, name="modifier_dossier"),
    path("dashboard/militaire/recherche-avancee/", views.recherche_avancee_dossier, name="recherche_avancee_dossier"),
    path("dashboard/militaire/mes-dossiers/", views.liste_dossiers_opj, name="liste_dossiers_opj"),
    path("dashboard/militaire/dossiers-retournes/", views.dossiers_retournes_opj, name="dossiers_retournes_opj"),

    # Fonctionnalités Secrétaire
    path("dashboard/secretaire/creer-dossier/", views.creer_dossier_parquet_view, name="creer_dossier_parquet"),
    path("dashboard/secretaire/dossier/<str:numerodossier>/consulter/", views.detail_dossier_secretaire, name="detail_dossier_secretaire"),
    path("dashboard/secretaire/dossier/<str:numerodossier>/creer-farde/", views.creer_farde_judiciaire_view, name="creer_farde_judiciaire"),
    path("dashboard/secretaire/dossier/<str:numerodossier>/transmettre-chef-division/", views.transmettre_dossier_chef_division_view, name="transmettre_dossier_chef_division"),
    path("dashboard/secretaire/dossier/<str:numerodossier>/retransmettre-chef-division/", views.retransmettre_dossier_chef_division_view, name="retransmettre_dossier_chef_division"),
    path("dashboard/secretaire/dossier/<str:numerodossier>/retourner-opj/", views.retourner_dossier_opj_view, name="retourner_dossier_opj"),
    path("dashboard/secretaire/recherche-avancee/", views.recherche_avancee_dossier_secretaire, name="recherche_avancee_dossier_secretaire"),
    path("dashboard/secretaire/crees/", views.liste_dossiers_crees, name="liste_dossiers_crees"),
    path("dashboard/secretaire/recus-opj/", views.liste_dossiers_recus_opj, name="liste_dossiers_recus_opj"),
    path("dashboard/secretaire/retournes-chef-division/", views.liste_dossiers_retournes_chef_division, name="liste_dossiers_retournes_chef_division"),
    path("dashboard/secretaire/classes/", views.liste_dossiers_classes, name="liste_dossiers_classes"),
    path("dashboard/secretaire/retournes-apres-magistrat/", views.liste_dossiers_retournes_apres_magistrat, name="liste_dossiers_retournes_apres_magistrat"),
    path("dashboard/secretaire/fardes/", views.liste_fardes_secretaire, name="liste_fardes_secretaire"),
    path("dashboard/secretaire/farde/<int:id>/detail/", views.detail_farde_et_dossier, name="detail_farde_et_dossier"),
    path("dashboard/secretaire/farde/<int:id>/modifier/", views.modifier_farde_judiciaire, name="modifier_farde_judiciaire"),
    path("dashboard/secretaire/dossier/<str:numerodossier>/farde/<int:farde_id>/transmettre-magistrat/", views.transmettre_farde_magistrat_view, name="transmettre_farde_magistrat"),
    path('farde/<int:id>/condamnation/', views.detail_farde_condamnation, name='detail_farde_condamnation'),
    path('dashboard/secretaire/farde/<int:farde_id>/transmettre-prison/', views.transmettre_farde_prison, name='transmettre_farde_prison'),

    # Fonctionnalités Chef Division
    path("dashboard/chef-division/dossier/<str:numerodossier>/consulter/", views.detail_dossier_chef_division, name="detail_dossier_chef_division"),
    path("dashboard/chef-division/dossier/<str:numerodossier>/transmettre-procureur/", views.transmettre_dossier_procureur_view, name="transmettre_dossier_procureur"),
    path("dashboard/chef-division/dossier/<str:numerodossier>/selectionner-procureur/", views.selectionner_procureur_view, name="selectionner_procureur"),
    path("dashboard/chef-division/dossier/<str:numerodossier>/retourner-secretaire/", views.retourner_dossier_secretaire_chef_division_view, name="retourner_dossier_secretaire"),
    path('chef-division/dossiers-recus/', views.liste_dossiers_recus_chef_division, name='liste_dossiers_recus_chef_division'),
    path('chef-division/dossiers-retournes-magistrat/', views.liste_dossiers_retournes_magistrat, name='liste_dossiers_retournes_magistrat'),
    path('chef-division/dossiers-classes/', views.liste_dossiers_classes_chef_division, name='liste_dossiers_classes_chef_division'),
    # path("dashboard/chef-division/dossier/<str:numerodossier>/transmettre-magistrat/", views.transmettre_farde_magistrat_view, name="transmettre_dossier_magistrat"),

    # Fonctionnalités Procureur
    path("dashboard/procureur/dossier/<str:numerodossier>/consulter/", views.detail_dossier_procureur, name="detail_dossier_procureur"),
    path("dashboard/procureur/dossier/<str:numerodossier>/decider-suite/", views.decider_suite_dossier_view, name="decider_suite_dossier"),
    path("dashboard/procureur/farde/<int:farde_id>/retourner-magistrat/", views.retourner_farde_magistrat_view, name="retourner_farde_magistrat"),
    path('procureur/dossiers-recus/', views.liste_dossiers_recus_procureur, name='liste_dossiers_recus_procureur'),
    path('procureur/dossiers-classes/', views.liste_dossiers_classes_procureur, name='liste_dossiers_classes_procureur'),
    path('dashboard/procureur/fardes-transmises/', views.fardes_transmises_procureur, name='fardes_transmises_procureur'),

    # Fonctionnalités Magistrat
    path("dashboard/magistrat/dossier/<str:numerodossier>/consulter/", views.consulter_detenus_view, name="consulter_dossier"),
    path("dashboard/magistrat/dossier/<str:numerodossier>/detail/", views.detail_dossier_magistrat, name="detail_dossier_magistrat"),
    path("dashboard/magistrat/dossier/<str:numerodossier>/retourner-chef-division/", views.retourner_dossier_secretaire_view, name="retourner_dossier_chef_division"),
    path("dashboard/magistrat/farde/<int:farde_id>/instruire/", views.instruire_farde_view, name="instruire_farde"),
    path("dashboard/magistrat/farde/<int:farde_id>/decider/", views.decider_non_lieu_ou_renvoi_view, name="decider_non_lieu_ou_renvoi"),
    path('dashboard/magistrat/fardes-retournees-procureur/', views.fardes_retournees_par_procureur, name='fardes_retournees_par_procureur'),
    path('dashboard/magistrat/fardes-terminees/', views.fardes_terminees_magistrat, name='fardes_terminees_magistrat'),

    # Fonctionnalités Greffier
    path("dashboard/greffier/farde/<int:farde_id>/enregistrer-peine/", views.enregistrer_peine_greffier_view, name="enregistrer_peine_greffier"),
    path("dashboard/greffier/dossier/<str:numerodossier>/consulter/", views.consulter_detenus_view, name="consulter_dossier"),
    path("dashboard/greffier/dossier/<str:numerodossier>/creer-farde/", views.creer_farde_judiciaire_view, name="creer_farde_judiciaire"),
    path("dashboard/greffier/farde/<str:numerofarde>/consigner-decision/", views.consigner_decision_judiciaire_view, name="consigner_decision_judiciaire"),

    # Fonctionnalités Inspecteur
    path("dashboard/inspecteur/dossier/<str:numerodossier>/consulter/", views.consulter_detenus_view, name="consulter_dossier"),
    path("dashboard/inspecteur/dossier/<str:numerodossier>/transmettre-parquet/", views.transmettre_dossier_parquet_view, name="transmettre_dossier_parquet"),
    path("dashboard/inspecteur/fardes-condamnees/", views.fardes_condamnees_inspecteur, name="fardes_condamnees_inspecteur"),
    path("dashboard/inspecteur/farde/<int:farde_id>/dossier/<str:dossier_id>/creer-casier/", views.creer_casier_judiciaire_inspecteur, name="creer_casier_judiciaire_inspecteur"),
    path("dashboard/inspecteur/consolidation-casier/<str:idnn>/", views.consolidation_casier_idnn, name="consolidation_casier_idnn"),
    path("dashboard/inspecteur/casier/ajouter/", views.ajouter_casier_judiciaire_view, name="ajouter_casier_judiciaire"),
    path("dashboard/inspecteur/casier/<str:idCasier>/modifier/", views.mettre_a_jour_casier_judiciaire_view, name="mettre_a_jour_casier_judiciaire"),
    path("dashboard/inspecteur/casier/<str:idCasier>/extrait/", views.delivrer_extrait_casier_view, name="delivrer_extrait_casier"),
    path("dashboard/inspecteur/casiers/", views.consulter_casier_judiciaire_view, name="consulter_casier"),
    path("dashboard/inspecteur/casier/<str:idCasier>/", views.consulter_casier_judiciaire_view, name="consulter_casier_detail"),
    path('dashboard/inspecteur/recherche-casier-idnn/', views.recherche_casier_idnn_inspecteur, name='recherche_casier_idnn_inspecteur'),
    path('dashboard/inspecteur/idnn-avec-casier/', views.liste_idnn_avec_casier, name='liste_idnn_avec_casier'),

    # Fonctionnalités DGM
    path("dashboard/dgm/casiers/", views.consulter_casier_dgm, name="consulter_casier_dgm"),
    path("dashboard/dgm/casier/<str:idCasier>/", views.consulter_casier_dgm, name="consulter_casier_dgm_detail"),

    # Fonctionnalités Police
    path("dashboard/police/casiers/", views.consulter_casier_police, name="consulter_casier_police"),
    path("dashboard/police/casier/<str:idCasier>/", views.consulter_casier_police, name="consulter_casier_police_detail"),

    # Fonctionnalités OPJ
    path("dashboard/militaire/casiers/", views.consulter_casier_opj, name="consulter_casier_opj"),
    path("dashboard/militaire/casier/<str:idCasier>/", views.consulter_casier_opj, name="consulter_casier_opj_detail"),

    # Fonctionnalités Secrétaire
    path("dashboard/secretaire/casiers/", views.consulter_casier_secretaire, name="consulter_casier_secretaire"),
    path("dashboard/secretaire/casier/<str:idCasier>/", views.consulter_casier_secretaire, name="consulter_casier_secretaire_detail"),

    # Fonctionnalités Police
    path("dashboard/police/creer-dossier/", views.creer_dossier_judiciaire_view, name="creer_dossier"),
    path("dashboard/police/rechercher-dossier/", views.rechercher_dossier_view, name="rechercher_dossier"),
    path('dashboard/dgm/recherche-casier-idnn/', views.recherche_casier_idnn_dgm, name='recherche_casier_idnn_dgm'),
    path('dashboard/police/recherche-casier-idnn/', views.recherche_casier_idnn_police, name='recherche_casier_idnn_police'),
    path('dashboard/militaire/recherche-casier-idnn/', views.recherche_casier_idnn_opj, name='recherche_casier_idnn_opj'),
    path('dashboard/secretaire/recherche-casier-idnn/', views.recherche_casier_idnn_secretaire, name='recherche_casier_idnn_secretaire'),
    path('dashboard/dgm/rechercher-personne/', views.rechercher_personne_view, name='rechercher_personne'),
    path('dashboard/police/statistiques/', views.statistiques_view, name='statistiques'),

    # Vue pour marquer une notification comme lue
    path("notifications/<int:idnotification>/marquer-lue/", views.marquer_notification_lue, name="marquer_notification_lue"),
    path('notifications/', views.toutes_mes_notifications, name='toutes_notifications'),

    # API Routes pour les villes et communes
    path('api/villes/<int:province_id>/', views.get_villes, name='get_villes'),
    path('api/communes/<int:ville_id>/', views.get_communes, name='get_communes'),
    

    path('test-upload/', views.test_upload, name='test_upload'),
    path('diagnostic/fardes/', views.diagnostic_fardes_global, name='diagnostic_fardes_global'),

    # Pages séparées du dashboard magistrat
    path("dashboard/magistrat/dossiers-assignes/", views.dossiers_assignes_instruction, name="dossiers_assignes_instruction"),
    path("dashboard/magistrat/fardes-transmises/", views.fardes_transmises_instruire, name="fardes_transmises_instruire"),
    path('dashboard/chef-prison/detenus/', views.consulter_detenus_view, name='consulter_detenus'),
    path('dashboard/chef-prison/valider-sorties/', views.valider_sorties_view, name='valider_sorties'),
    path('dashboard/chef-prison/statistiques/', views.statistiques_prison_view, name='statistiques_prison'),
    path('dashboard/chef-prison/farde/<int:farde_id>/valider/', views.valider_farde_chef_prison, name='valider_farde_chef_prison'),
    path('dashboard/chef-prison/farde/<int:farde_id>/permission-sortie/', views.remplir_permission_sortie, name='remplir_permission_sortie'),
    path("dashboard/secretaire/fardes-terminees/", views.page_fardes_terminees_secretaire, name="page_fardes_terminees_secretaire"),
    path("dashboard/secretaire/fardes-a-transmettre-magistrat/", views.page_fardes_a_transmettre_magistrat_secretaire, name="page_fardes_a_transmettre_magistrat_secretaire"),
]
