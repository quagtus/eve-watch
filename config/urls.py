from django.conf import settings
from django.contrib import admin
from django.urls import include, path

urlpatterns = [path("admin/", admin.site.urls),
    path("", include("apps.characters.urls")),
    path("", include("apps.universe.urls")),
    path("characters/", include("apps.planetary.urls")),
    path("characters/", include("apps.notifications.urls")),
    path("planner/", include("apps.planner.urls")),
    path("characters/", include("apps.mail.urls")),
    path("", include("apps.core.urls")), ]

if settings.DEBUG:
    urlpatterns += [path("__reload__/", include("django_browser_reload.urls"))]
