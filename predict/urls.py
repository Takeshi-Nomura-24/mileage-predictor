from django.urls import path
from . import views

app_name = "predict"

urlpatterns = [
    path('', views.home, name='home'),
    path('predict/', views.predict, name='predict'),
    path('data_base/', views.data_base, name='data_base'),
]
