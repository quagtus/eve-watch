from django.urls import path

from . import views

app_name = "planner"

urlpatterns = [
    path("", views.planner, name="planner"),
    path("new/", views.planner_new, name="new"),
    path("<int:plan_id>/entries/", views.planner_entries, name="entries"),
    path("<int:plan_id>/search/", views.planner_search, name="search"),
    path("<int:plan_id>/add-skill/", views.planner_add_skill, name="add_skill"),
    path("<int:plan_id>/add-item/", views.planner_add_item, name="add_item"),
    path("<int:plan_id>/remove/<int:entry_id>/", views.planner_remove_entry, name="remove_entry"),
    path("<int:plan_id>/clear/", views.planner_clear, name="clear"),
    path("<int:plan_id>/rename/", views.planner_rename, name="rename"),
    path("<int:plan_id>/delete/", views.planner_delete, name="delete"),
    path("<int:plan_id>/import/validate/", views.planner_import_validate, name="import_validate"),
    path("<int:plan_id>/import/add/", views.planner_import_add, name="import_add"),
    path("<int:plan_id>/remove-selected/", views.planner_remove_selected, name="remove_selected"),
    path("<int:plan_id>/reorder/", views.planner_reorder, name="reorder"),
    path("<int:plan_id>/bind-character/", views.planner_bind_character, name="bind_character"),
    path("<int:plan_id>/unbind-character/", views.planner_unbind_character, name="unbind_character"),
    path("<int:plan_id>/browser/skills/", views.planner_skill_groups, name="browser_skill_groups"),
    path("<int:plan_id>/browser/skills/<int:group_id>/", views.planner_skill_group_items, name="browser_skill_items"),
    path("<int:plan_id>/browser/market/", views.planner_market_groups, name="browser_market_groups"),
    path("<int:plan_id>/browser/market/<int:market_group_id>/", views.planner_market_group_children, name="browser_market_children"),
]
