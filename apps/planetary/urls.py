from django.urls import path

from . import views

app_name = "planetary"

urlpatterns = [path("<int:character_id>/planets/", views.planetary_overview, name="overview", ),
    path("<int:character_id>/planets/<int:planet_id>/", views.colony_detail, name="colony_detail", ),
    path("<int:character_id>/planets/refresh/", views.refresh_colonies, name="refresh", ), ]
