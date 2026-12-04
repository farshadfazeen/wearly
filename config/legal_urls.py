from django.urls import path
from django.views.generic import TemplateView

urlpatterns = [
    path('about/', TemplateView.as_view(template_name='legal/about.html'), name='wearly_about'),
    path('privacy/', TemplateView.as_view(template_name='legal/privacy.html'), name='wearly_privacy'),
    path('terms/', TemplateView.as_view(template_name='legal/terms.html'), name='wearly_terms'),
]
