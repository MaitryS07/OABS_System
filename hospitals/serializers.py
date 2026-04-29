"""
Serializers for Hospital, Department, Doctor Profile, and Availability.
"""
from rest_framework import serializers
from .models import Hospital, Department, DoctorProfile, DoctorAvailability
from accounts.serializers import UserProfileSerializer


class HospitalSerializer(serializers.ModelSerializer):
    """Serializer for Hospital CRUD."""

    department_count = serializers.IntegerField(source='departments.count', read_only=True)
    doctor_count = serializers.IntegerField(source='doctors.count', read_only=True)

    class Meta:
        model = Hospital
        fields = [
            'id', 'name', 'address', 'city', 'state', 'pincode',
            'phone', 'email', 'website', 'hospital_type', 'total_beds',
            'description', 'established_year', 'is_active',
            'department_count', 'doctor_count',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DepartmentSerializer(serializers.ModelSerializer):
    """Serializer for Department CRUD."""

    hospital_name = serializers.CharField(source='hospital.name', read_only=True)

    class Meta:
        model = Department
        fields = [
            'id', 'hospital', 'hospital_name', 'name', 'description',
            'head_doctor', 'is_active', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class DoctorAvailabilitySerializer(serializers.ModelSerializer):
    """Serializer for doctor availability slots."""

    day_name = serializers.CharField(source='get_day_of_week_display', read_only=True)

    class Meta:
        model = DoctorAvailability
        fields = [
            'id', 'doctor', 'day_of_week', 'day_name', 'start_time',
            'end_time', 'slot_duration_minutes', 'max_patients_per_slot',
            'is_active',
        ]
        read_only_fields = ['id']


class DoctorProfileSerializer(serializers.ModelSerializer):
    """Serializer for Doctor Profile with nested user and availability info."""

    user = UserProfileSerializer(read_only=True)
    hospital_name = serializers.CharField(source='hospital.name', read_only=True)
    department_name = serializers.CharField(
        source='department.name', read_only=True, default=None
    )
    availability_slots = DoctorAvailabilitySerializer(many=True, read_only=True)

    class Meta:
        model = DoctorProfile
        fields = [
            'id', 'user', 'hospital', 'hospital_name', 'department',
            'department_name', 'specialization', 'qualification',
            'experience_years', 'registration_number', 'consultation_fee',
            'bio', 'is_available', 'availability_slots',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class DoctorProfileCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating/updating doctor profiles (admin use)."""

    class Meta:
        model = DoctorProfile
        fields = [
            'id', 'user', 'hospital', 'department', 'specialization',
            'qualification', 'experience_years', 'registration_number',
            'consultation_fee', 'bio', 'is_available',
        ]
        read_only_fields = ['id']
