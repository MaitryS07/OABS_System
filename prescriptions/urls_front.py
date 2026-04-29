from django.urls import path
from .views_front import (
    prescription_list_view, 
    prescription_detail_view, 
    issue_prescription_view,
    pharmacy_medicines_view
)

app_name = 'prescriptions'

urlpatterns = [
    path('', prescription_list_view, name='list'),
    path('issue/', issue_prescription_view, name='issue'),
    path('medicines/', pharmacy_medicines_view, name='pharmacy_medicines'),
    path('<int:pk>/', prescription_detail_view, name='detail'),
]
