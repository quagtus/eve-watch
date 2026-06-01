from django.urls import path

from . import views

app_name = "mail"

urlpatterns = [
    path("<int:character_id>/mail/", views.inbox, name="inbox"),
    path("<int:character_id>/mail/compose/", views.compose, name="compose"),
    path("<int:character_id>/mail/<int:mail_id>/", views.mail_detail, name="detail"),
    path("<int:character_id>/mail/<int:mail_id>/delete/", views.mail_delete, name="delete"),
    path("<int:character_id>/mail/search-recipients/", views.search_recipients, name="search_recipients"),
]
