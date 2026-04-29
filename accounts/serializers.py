"""
Serializers for User registration, authentication, and profile management.
"""
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth.password_validation import validate_password
from .models import User, PatientProfile


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Custom JWT token serializer that includes user role and name in the token.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['role'] = user.role
        token['full_name'] = user.full_name
        token['email'] = user.email
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = {
            'id': self.user.id,
            'email': self.user.email,
            'full_name': self.user.full_name,
            'role': self.user.role,
        }
        return data


class PatientProfileSerializer(serializers.ModelSerializer):
    """Serializer for patient medical history profile."""

    class Meta:
        model = PatientProfile
        fields = [
            'id', 'blood_group', 'allergies', 'chronic_conditions',
            'current_medications', 'past_surgeries', 'family_medical_history',
            'emergency_contact_name', 'emergency_contact_phone',
            'emergency_contact_relation', 'insurance_provider',
            'insurance_id', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Serializer for patient self-registration."""

    password = serializers.CharField(
        write_only=True, validators=[validate_password], style={'input_type': 'password'}
    )
    password_confirm = serializers.CharField(
        write_only=True, style={'input_type': 'password'}
    )

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'password',
            'password_confirm', 'phone', 'date_of_birth', 'gender',
            'address', 'city', 'state', 'pincode',
        ]
        read_only_fields = ['id']

    def validate(self, attrs):
        if attrs['password'] != attrs.pop('password_confirm'):
            raise serializers.ValidationError(
                {'password_confirm': 'Passwords do not match.'}
            )
        return attrs

    def create(self, validated_data):
        user = User.objects.create_user(
            role=User.Role.PATIENT,
            **validated_data,
        )
        # Auto-create an empty PatientProfile
        PatientProfile.objects.create(user=user)
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    """Serializer for viewing/updating own profile."""

    patient_profile = PatientProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'role', 'phone',
            'date_of_birth', 'gender', 'address', 'city', 'state',
            'pincode', 'profile_picture', 'is_verified', 'date_joined',
            'last_updated', 'patient_profile',
        ]
        read_only_fields = [
            'id', 'email', 'role', 'is_verified', 'date_joined', 'last_updated',
        ]


class AdminUserSerializer(serializers.ModelSerializer):
    """
    Serializer for admin user management.
    Admins can create users of any role and manage all fields.
    """

    password = serializers.CharField(
        write_only=True, required=False, validators=[validate_password]
    )
    patient_profile = PatientProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            'id', 'email', 'first_name', 'last_name', 'role', 'phone',
            'date_of_birth', 'gender', 'address', 'city', 'state',
            'pincode', 'profile_picture', 'is_active', 'is_staff',
            'is_verified', 'date_joined', 'last_updated', 'password',
            'patient_profile',
        ]
        read_only_fields = ['id', 'date_joined', 'last_updated']

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        user = User(**validated_data)
        if password:
            user.set_password(password)
        user.save()
        # Auto-create profile for patients
        if user.role == User.Role.PATIENT:
            PatientProfile.objects.create(user=user)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class ChangePasswordSerializer(serializers.Serializer):
    """Serializer for password change."""

    old_password = serializers.CharField(required=True)
    new_password = serializers.CharField(required=True, validators=[validate_password])
    new_password_confirm = serializers.CharField(required=True)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Current password is incorrect.')
        return value

    def validate(self, attrs):
        if attrs['new_password'] != attrs['new_password_confirm']:
            raise serializers.ValidationError(
                {'new_password_confirm': 'New passwords do not match.'}
            )
        return attrs
