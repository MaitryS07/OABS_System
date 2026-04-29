"""Tests for the hospitals app."""
from django.test import TestCase
from .models import Hospital, Department, DoctorProfile, DoctorAvailability
from accounts.models import User


class HospitalModelTest(TestCase):
    def test_create_hospital(self):
        hospital = Hospital.objects.create(
            name='AIIMS Delhi',
            address='Ansari Nagar',
            city='New Delhi',
            state='Delhi',
            pincode='110029',
            phone='011-26588500',
        )
        self.assertEqual(str(hospital), 'AIIMS Delhi (New Delhi)')
        self.assertTrue(hospital.is_active)
