from django.urls import path

from . import views

app_name = "characters"

urlpatterns = [path("sso/login/", views.sso_login, name="sso_login"),
    path("sso/callback/", views.sso_callback, name="sso_callback"),
    path("sso/logout/", views.sso_logout, name="sso_logout"),
    path("sso/add/", views.sso_add_character, name="sso_add_character"),
    path("characters/", views.character_list, name="character_list"),
    path("characters/<int:character_id>/switch/", views.character_switch, name="character_switch"),
    path("characters/<int:character_id>/remove/", views.character_remove, name="character_remove"),
    path("characters/<int:character_id>/wallet/", views.character_wallet, name="character_wallet"),
    path("characters/<int:character_id>/skill-queue/", views.character_skill_queue, name="character_skill_queue"),
    path("characters/<int:character_id>/skill-points/", views.character_skill_points, name="character_skill_points"),
    path("characters/<int:character_id>/location/", views.character_location, name="character_location"),
    path("characters/<int:character_id>/view/", views.character_detail, name="character_detail"),
    path("characters/<int:character_id>/refresh/", views.character_refresh, name="character_refresh"),
    path("characters/<int:character_id>/skills/", views.character_skills, name="character_skills"),
    path("characters/<int:character_id>/wallet-view/", views.character_wallet_view, name="character_wallet_view"),
    path("characters/<int:character_id>/orders/", views.character_orders, name="character_orders"),
    path("characters/<int:character_id>/assets/", views.character_assets_view, name="character_assets_view"),
    path("characters/<int:character_id>/contracts-view/", views.character_contracts_view, name="character_contracts_view"),
    path("characters/<int:character_id>/contracts/<int:contract_id>/", views.character_contract_detail, name="character_contract_detail"),
    path("characters/<int:character_id>/fittings/", views.character_fittings, name="character_fittings"),
    path("characters/<int:character_id>/fittings/import/", views.character_fitting_import, name="character_fitting_import"),
    path("characters/<int:character_id>/fittings/<int:fitting_id>/", views.character_fitting_detail, name="character_fitting_detail"),
    path("characters/<int:character_id>/fittings/<int:fitting_id>/delete/", views.character_fitting_delete, name="character_fitting_delete"),
    path("characters/<int:character_id>/fittings/<int:fitting_id>/create-plan/", views.character_fitting_create_plan, name="character_fitting_create_plan"),
    path("characters/<int:character_id>/booster/start/", views.booster_start, name="booster_start"),
    path("characters/<int:character_id>/booster/clear/", views.booster_clear, name="booster_clear"),
    path("characters/alerts/", views.dashboard_alerts, name="dashboard_alerts"), ]
