"""Django admin configuration for the appointments app."""
from django.contrib import admin
from .models import Appointment, AppointmentStatusLog


class StatusLogInline(admin.TabularInline):
    model = AppointmentStatusLog
    extra = 0
    readonly_fields = ('old_status', 'new_status', 'changed_by', 'remarks', 'timestamp')


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        'booking_reference', 'patient', 'doctor', 'hospital',
        'date', 'time_slot_start', 'status', 'created_at',
    )
    list_filter = ('status', 'date', 'hospital')
    search_fields = ('booking_reference', 'patient__first_name', 'patient__last_name')
    readonly_fields = ('booking_reference', 'created_at', 'updated_at')
    inlines = [StatusLogInline]


@admin.register(AppointmentStatusLog)
class AppointmentStatusLogAdmin(admin.ModelAdmin):
    list_display = ('appointment', 'old_status', 'new_status', 'changed_by', 'timestamp')
    list_filter = ('new_status',)
    readonly_fields = ('timestamp',)
