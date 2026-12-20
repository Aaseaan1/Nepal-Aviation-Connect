from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('airports/', views.airports, name='airports'),
    path('flights/', views.flights, name='flights'),
    path('notices/', views.notices, name='notices'),
    path('weather/', views.weather, name='weather'),
    path('map/', views.airport_map, name='airport_map'),
    path('search/', views.search, name='search'),
    path('support/', views.support, name='support'),
    path('about/', views.about, name='about'),
]
