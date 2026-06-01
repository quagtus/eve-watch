from django.urls import path

from . import views

app_name = "notifications"

urlpatterns = [path("<int:character_id>/notifications/", views.notification_settings, name="settings", ),
    path("<int:character_id>/notifications/channel/", views.save_channel, name="save_channel", ),
    path("<int:character_id>/notifications/channel/<str:channel_type>/delete/", views.delete_channel, name="delete_channel", ),
    path("<int:character_id>/notifications/preferences/", views.save_preferences, name="save_preferences", ),
    path("<int:character_id>/notifications/test/", views.test_notification, name="test", ), ]
