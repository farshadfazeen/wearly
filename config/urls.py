"""Root URL configuration."""
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from apps.clothing import views as clothing_views, wardrobe_views, outfit_views, profile_views, home_views

from . import pwa
from .guest_access import start_guest, delete_account
from .views import authentication_view, onboarding_view, splash_view, start_view, logout_view, character_setup

urlpatterns = [
    path("", include("config.legal_urls")),
    path("character-setup/", character_setup, name="character_setup"),
    path("guest/", start_guest, name="start_guest"),
    path("profile/delete-account/", delete_account, name="delete_account"),
    path("manifest.webmanifest", pwa.manifest, name="manifest"),
    path("service-worker.js", pwa.worker, name="service_worker"),
    path("", splash_view, name="splash"),
    path("start/", start_view, name="start"),
    path("logout/", logout_view, name="logout"),
    path("home/", home_views.home_view, name="home"),
    path("home/recommendations/", home_views.home_recommendations, name="home_recommendations"),
    path("home/save-look/", home_views.home_save_look, name="home_save_look"),
    path("onboarding/", onboarding_view, name="onboarding"),
    path("welcome/", authentication_view, name="welcome"),
    path("login/", authentication_view, {"screen": "login"}, name="login"),
    path("register/", authentication_view, {"screen": "register"}, name="register"),
    path("reset-password/", authentication_view, {"screen": "reset"}, name="reset_password"),
    path("add/", clothing_views.add_view, name="add_clothing"),
    path("add/process/", clothing_views.process_view, name="process_clothing"),
    path("add/save/", clothing_views.save_view, name="save_clothing"),
    path("wardrobe/", wardrobe_views.wardrobe_view, name="wardrobe"),
    path("wardrobe/collections/", wardrobe_views.collection_view, name="wardrobe_collections"),
    path("wardrobe/<uuid:item_id>/", wardrobe_views.detail_view, name="wardrobe_detail"),
    path("wardrobe/<uuid:item_id>/edit/", wardrobe_views.edit_view, name="wardrobe_edit"),
    path("wardrobe/<uuid:item_id>/action/", wardrobe_views.action_view, name="wardrobe_action"),
    path("wardrobe/image/<uuid:item_id>/", clothing_views.image_view, name="clothing_image"),
    path("outfits/", outfit_views.looks, name="outfits"),
    path("outfits/calendar/", outfit_views.calendar_view, name="outfit_calendar"),
    path("outfits/stylist/", outfit_views.stylist, name="outfit_stylist"),
    path("outfits/save/", outfit_views.save_outfit, name="outfit_save"),
    path("outfits/<int:outfit_id>/action/", outfit_views.outfit_action, name="outfit_action"),
    path("outfits/plan/<int:plan_id>/action/", outfit_views.plan_action, name="outfit_plan_action"),
    path("profile/", profile_views.profile_view, name="profile"),
    path("profile/action/", profile_views.profile_action, name="profile_action"),
    path("profile/export/", profile_views.profile_export, name="profile_export"),
    path("profile/character/today/", profile_views.today_character, name="today_character"),
    path("reset-password/<uidb64>/<token>/", auth_views.PasswordResetConfirmView.as_view(template_name="accounts/reset_confirm.html"), name="password_reset_confirm"),
    path("reset-password/complete/", auth_views.PasswordResetCompleteView.as_view(template_name="accounts/reset_complete.html"), name="password_reset_complete"),
    path("accounts/", include("allauth.urls")),
    path("admin/", admin.site.urls),
]
