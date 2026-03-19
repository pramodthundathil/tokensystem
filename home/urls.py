from django.urls import path
from . import views
from .views import admin_dashboard

urlpatterns = [
    path("", views.signin, name="signin"),
    path("logout/", views.custom_logout, name="logout"),
    path('dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('dashboard/config/', views.admin_config, name='admin_config'),
    path('dashboard/users/', views.admin_users, name='admin_users'),
    path('dashboard/users/create/', views.admin_user_create, name='admin_user_create'),
    path('dashboard/users/<int:user_id>/edit/', views.admin_user_edit, name='admin_user_edit'),
    path('dashboard/users/<int:user_id>/delete/', views.admin_user_delete, name='admin_user_delete'),
    path('dashboard/reset/', views.admin_reset_queue, name='admin_reset_queue'),
    path('dashboard/history/', views.admin_history, name='admin_history'),
    # Counter screen (server-rendered)
    path('counter/', views.counter_screen, name='counter_screen'),
    path('counter/call/', views.counter_call_next, name='counter_call_next'),
    path('counter/recall/<int:token_id>/', views.counter_recall, name='counter_recall'),
    path('counter/done/<int:token_id>/', views.counter_serve_done, name='counter_serve_done'),
    # APIs (used by Dispenser / TV / WebSocket)
    path('api/config/', views.SystemConfigAPIView.as_view(), name='system_config_api'),
    path('api/tokens/generate/', views.TokenGenerateAPIView.as_view(), name='api_token_generate'),
    path('api/tokens/call/', views.TokenCallAPIView.as_view(), name='api_token_call'),
    path('api/tokens/display/', views.TokenDisplayAPIView.as_view(), name='api_token_display'),
    path('api/tokens/reset/', views.TokenResetAPIView.as_view(), name='api_token_reset'),
    path('api/tokens/<int:token_id>/recall/', views.TokenRecallAPIView.as_view(), name='api_token_recall'),
]
