from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("groups/create/", views.create_group, name="create_group"),
    path("groups/<int:group_id>/rename/", views.rename_group, name="rename_group"),
    path("groups/<int:group_id>/delete/", views.delete_group, name="delete_group"),
    path("groups/<int:group_id>/assign/", views.assign_character, name="assign_character"),
    path("groups/<int:group_id>/unassign/", views.unassign_character, name="unassign_character"),
    path("groups/<int:group_id>/reorder/", views.reorder_group, name="reorder_group"),
    path("groups/<int:group_id>/reorder-char/", views.reorder_character, name="reorder_character"),
    path("summary/", views.dashboard_summary, name="dashboard_summary"),
    path("server-status/", views.server_status, name="server_status"),
    path("clear-cache/", views.clear_cache, name="clear_cache"),
]
