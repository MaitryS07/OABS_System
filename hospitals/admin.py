"""Django admin configuration for the hospitals app."""
from django.contrib import admin
from .models import Hospital, Department, DoctorProfile, DoctorAvailability


class DepartmentInline(admin.TabularInline):
    model = Department
    extra = 1


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'state', 'hospital_type', 'is_active')
    list_filter = ('hospital_type', 'is_active', 'state')
    search_fields = ('name', 'city', 'state')
    inlines = [DepartmentInline]


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'hospital', 'is_active')
    list_filter = ('hospital', 'is_active')
    search_fields = ('name',)


class AvailabilityInline(admin.TabularInline):
    model = DoctorAvailability
    extra = 1


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user', 'specialization', 'hospital', 'department',
        'experience_years', 'is_available',
    )
    list_filter = ('hospital', 'department', 'specialization', 'is_available')
    search_fields = ('user__first_name', 'user__last_name', 'specialization')
    inlines = [AvailabilityInline]


@admin.register(DoctorAvailability)
class DoctorAvailabilityAdmin(admin.ModelAdmin):
    list_display = (
        'doctor', 'day_of_week', 'start_time', 'end_time',
        'slot_duration_minutes', 'is_active',
    )
    list_filter = ('day_of_week', 'is_active')
