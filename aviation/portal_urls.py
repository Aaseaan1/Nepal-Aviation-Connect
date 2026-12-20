from django.urls import path

from django.contrib.auth import views as auth_views

from . import views

urlpatterns = [
    path('', views.admin_portal_dashboard, name='portal_dashboard'),
    path('airports/', views.admin_portal_airports, name='portal_airports'),
    path('airports/new/', views.admin_portal_airport_create, name='portal_airport_create'),
    path('airports/<int:airport_id>/edit/', views.admin_portal_airport_edit, name='portal_airport_edit'),
    path('airports/<int:airport_id>/delete/', views.admin_portal_airport_delete, name='portal_airport_delete'),
    path('messages/', views.admin_portal_messages, name='portal_messages'),
    path('messages/<int:message_id>/respond/', views.admin_portal_message_respond, name='portal_message_respond'),
    path('flights/', views.admin_portal_flights, name='portal_flights'),
    path('flights/new/', views.admin_portal_flight_create, name='portal_flight_create'),
    path('flights/<int:flight_id>/edit/', views.admin_portal_flight_edit, name='portal_flight_edit'),
    path('flights/<int:flight_id>/delete/', views.admin_portal_flight_delete, name='portal_flight_delete'),
    path('notices/', views.admin_portal_notices, name='portal_notices'),
    path('notices/new/', views.admin_portal_notice_create, name='portal_notice_create'),
    path('notices/<int:notice_id>/edit/', views.admin_portal_notice_edit, name='portal_notice_edit'),
    path('notices/<int:notice_id>/delete/', views.admin_portal_notice_delete, name='portal_notice_delete'),
    path('weather/', views.admin_portal_weather, name='portal_weather'),
    path('weather/new/', views.admin_portal_weather_create, name='portal_weather_create'),
    path('weather/<int:weather_id>/edit/', views.admin_portal_weather_edit, name='portal_weather_edit'),
    path('weather/<int:weather_id>/delete/', views.admin_portal_weather_delete, name='portal_weather_delete'),
    path('sign-in/', views.admin_portal_role_select, name='portal_sign_in'),
    path('login/', views.admin_portal_login, name='portal_login'),
    path('register/', views.admin_portal_register, name='portal_register'),
    path('customer/sign-in/', views.customer_portal_login, name='customer_login'),
    path('customer/register/', views.customer_portal_register, name='customer_register'),
    path('customer/forgot-password/', auth_views.PasswordResetView.as_view(
        template_name='aviation/customer/forgot_password.html',
        email_template_name='aviation/customer/password_reset_email.html',
        subject_template_name='aviation/customer/password_reset_subject.txt',
        from_email='Nepal Aviation Connect <noreply@nepalaviationconnect.com>',
        success_url='/customer/reset/done/',
    ), name='customer_forgot_password'),
    path('customer/reset/done/', auth_views.PasswordResetDoneView.as_view(
        template_name='aviation/customer/password_reset_done.html',
    ), name='customer_password_reset_done'),
    path('customer/reset/<uidb64>/<token>/', auth_views.PasswordResetConfirmView.as_view(
        template_name='aviation/customer/password_reset_confirm.html',
        success_url='/customer/reset/complete/',
    ), name='customer_password_reset_confirm'),
    path('customer/reset/complete/', auth_views.PasswordResetCompleteView.as_view(
        template_name='aviation/customer/password_reset_complete.html',
    ), name='customer_password_reset_complete'),
    path('logout/', views.admin_portal_logout, name='portal_logout'),
]
