"""Tests for the accounts app."""
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework import status as http_status

from .models import User, PatientProfile


class UserModelTest(TestCase):
    """Test the custom User model."""

    def test_create_user_with_email(self):
        user = User.objects.create_user(
            email='patient@test.com',
            password='TestPass123!',
            first_name='Test',
            last_name='Patient',
        )
        self.assertEqual(user.email, 'patient@test.com')
        self.assertEqual(user.role, User.Role.PATIENT)
        self.assertTrue(user.check_password('TestPass123!'))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email='admin@test.com',
            password='AdminPass123!',
            first_name='Admin',
            last_name='User',
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertEqual(admin.role, User.Role.ADMIN)

    def test_user_str(self):
        user = User.objects.create_user(
            email='test@test.com', password='pass123!',
            first_name='John', last_name='Doe',
        )
        self.assertIn('John Doe', str(user))


class RegistrationAPITest(TestCase):
    """Test patient registration endpoint."""

    def setUp(self):
        self.client = APIClient()

    def test_register_patient(self):
        data = {
            'email': 'newpatient@test.com',
            'first_name': 'New',
            'last_name': 'Patient',
            'password': 'SecurePass123!',
            'password_confirm': 'SecurePass123!',
            'phone': '9876543210',
        }
        response = self.client.post(reverse('register'), data)
        self.assertEqual(response.status_code, http_status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(email='newpatient@test.com').exists())
        # Verify PatientProfile was auto-created
        user = User.objects.get(email='newpatient@test.com')
        self.assertTrue(hasattr(user, 'patient_profile'))

    def test_register_password_mismatch(self):
        data = {
            'email': 'fail@test.com',
            'first_name': 'Fail',
            'last_name': 'User',
            'password': 'SecurePass123!',
            'password_confirm': 'DifferentPass!',
        }
        response = self.client.post(reverse('register'), data)
        self.assertEqual(response.status_code, http_status.HTTP_400_BAD_REQUEST)


class AuthenticationAPITest(TestCase):
    """Test JWT authentication endpoints."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='auth@test.com',
            password='TestPass123!',
            first_name='Auth',
            last_name='User',
        )

    def test_obtain_token(self):
        response = self.client.post(reverse('token_obtain_pair'), {
            'email': 'auth@test.com',
            'password': 'TestPass123!',
        })
        self.assertEqual(response.status_code, http_status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertIn('user', response.data)
        self.assertEqual(response.data['user']['role'], 'PATIENT')
