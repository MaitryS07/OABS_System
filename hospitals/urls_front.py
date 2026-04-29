from django.urls import path
from .views_front import hospital_list_view, doctor_list_view, doctor_detail_view

app_name = 'hospitals'

urlpatterns = [
    path('', hospital_list_view, name='list'),
    path('doctors/', doctor_list_view, name='doctors'),
    path('doctors/<int:pk>/', doctor_detail_view, name='doctor_detail'),
]
