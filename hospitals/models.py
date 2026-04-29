"""
Models for Hospital, Department, Doctor Profile, and Doctor Availability.
"""
from django.db import models
from django.conf import settings


class Hospital(models.Model):
    """Government hospital entity."""

    class HospitalType(models.TextChoices):
        GOVERNMENT = 'GOVT', 'Government'
        SEMI_GOVERNMENT = 'SEMI_GOVT', 'Semi-Government'

    name = models.CharField(max_length=255, db_index=True)
    address = models.TextField()
    city = models.CharField(max_length=100, db_index=True)
    state = models.CharField(max_length=100, db_index=True)
    pincode = models.CharField(max_length=10)
    phone = models.CharField(max_length=15)
    email = models.EmailField(blank=True)
    website = models.URLField(blank=True)
    hospital_type = models.CharField(
        max_length=10, choices=HospitalType.choices, default=HospitalType.GOVERNMENT
    )
    total_beds = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'hospitals'
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.city})"


class Department(models.Model):
    """Department within a hospital (e.g. Cardiology, Orthopedics)."""

    hospital = models.ForeignKey(
        Hospital, on_delete=models.CASCADE, related_name='departments'
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    head_doctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='headed_departments',
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'departments'
        unique_together = ('hospital', 'name')
        ordering = ['name']

    def __str__(self):
        return f"{self.name} — {self.hospital.name}"


class DoctorProfile(models.Model):
    """Extended profile for doctor users, linked to a hospital and department."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='doctor_profile',
        limit_choices_to={'role': 'DOCTOR'},
    )
    hospital = models.ForeignKey(
        Hospital, on_delete=models.CASCADE, related_name='doctors'
    )
    department = models.ForeignKey(
        Department, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='doctors',
    )
    specialization = models.CharField(max_length=150)
    qualification = models.CharField(max_length=255)
    experience_years = models.PositiveIntegerField(default=0)
    registration_number = models.CharField(max_length=50, unique=True)
    consultation_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bio = models.TextField(blank=True)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'doctor_profiles'
        verbose_name = 'Doctor Profile'
        verbose_name_plural = 'Doctor Profiles'

    def __str__(self):
        return f"Dr. {self.user.full_name} — {self.specialization}"


class DoctorAvailability(models.Model):
    """Weekly availability schedule for a doctor."""

    class DayOfWeek(models.IntegerChoices):
        MONDAY = 0, 'Monday'
        TUESDAY = 1, 'Tuesday'
        WEDNESDAY = 2, 'Wednesday'
        THURSDAY = 3, 'Thursday'
        FRIDAY = 4, 'Friday'
        SATURDAY = 5, 'Saturday'
        SUNDAY = 6, 'Sunday'

    doctor = models.ForeignKey(
        DoctorProfile, on_delete=models.CASCADE, related_name='availability_slots'
    )
    day_of_week = models.IntegerField(choices=DayOfWeek.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_duration_minutes = models.PositiveIntegerField(
        default=15, help_text='Duration of each appointment slot in minutes'
    )
    max_patients_per_slot = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = 'doctor_availability'
        unique_together = ('doctor', 'day_of_week', 'start_time')
        ordering = ['day_of_week', 'start_time']

    def __str__(self):
        return (
            f"Dr. {self.doctor.user.full_name} — "
            f"{self.get_day_of_week_display()} "
            f"{self.start_time}–{self.end_time}"
        )
