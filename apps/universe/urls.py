from django.urls import path

from . import views

app_name = "universe"

urlpatterns = [path("browser/", views.browser, name="browser"),
    path("market-group/<int:market_group_id>/children/", views.market_group_children, name="market_group_children", ),
    path("market-group/<int:market_group_id>/types/", views.type_list, name="type_list", ),
    path("type/<int:type_id>/", views.type_detail, name="type_detail"),
    path("skill-group/<int:group_id>/", views.skill_group_types, name="skill_group_types", ),
    path("search/", views.search_types, name="search_types"), ]
