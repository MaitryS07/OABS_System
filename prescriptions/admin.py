"""Django admin configuration for the prescriptions app."""
from django.contrib import admin
from .models import Medicine, MedicineStock, Prescription, PrescriptionItem, DispenseLog


@admin.register(Medicine)
class MedicineAdmin(admin.ModelAdmin):
    list_display = ('name', 'generic_name', 'dosage_form', 'strength', 'price', 'is_active')
    list_filter = ('dosage_form', 'requires_prescription', 'is_active')
    search_fields = ('name', 'generic_name', 'manufacturer')


@admin.register(MedicineStock)
class MedicineStockAdmin(admin.ModelAdmin):
    list_display = (
        'medicine', 'hospital', 'quantity_available',
        'reorder_level', 'expiry_date', 'is_low_stock',
    )
    list_filter = ('hospital',)
    search_fields = ('medicine__name',)

    def is_low_stock(self, obj):
        return obj.is_low_stock
    is_low_stock.boolean = True


class PrescriptionItemInline(admin.TabularInline):
    model = PrescriptionItem
    extra = 1


@admin.register(Prescription)
class PrescriptionAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'patient', 'doctor', 'diagnosis',
        'status', 'issued_at', 'verified_at', 'dispensed_at',
    )
    list_filter = ('status',)
    search_fields = ('patient__first_name', 'patient__last_name', 'diagnosis')
    inlines = [PrescriptionItemInline]


@admin.register(DispenseLog)
class DispenseLogAdmin(admin.ModelAdmin):
    list_display = ('prescription_item', 'dispensed_by', 'quantity_dispensed', 'dispensed_at')
    list_filter = ('dispensed_at',)
    readonly_fields = ('dispensed_at',)
