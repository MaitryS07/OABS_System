from django.urls import path
from .views_front import appointment_list_view, appointment_book_view, appointment_detail_view

app_name = 'appointments'

urlpatterns = [
    path('', appointment_list_view, name='list'),
    path('book/', appointment_book_view, name='book'),
    path('<int:pk>/', appointment_detail_view, name='detail'),
]
