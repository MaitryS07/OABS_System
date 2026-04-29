"""
Models for Prescription, Medicine catalog, Stock management, and Dispense logging.
"""
from django.db import models
from django.conf import settings


class Medicine(models.Model):
    """Medicine catalog entry."""

    class DosageForm(models.TextChoices):
        TABLET = 'TABLET', 'Tablet'
        CAPSULE = 'CAPSULE', 'Capsule'
        SYRUP = 'SYRUP', 'Syrup'
        INJECTION = 'INJECTION', 'Injection'
        OINTMENT = 'OINTMENT', 'Ointment'
        DROPS = 'DROPS', 'Drops'
        INHALER = 'INHALER', 'Inhaler'
        POWDER = 'POWDER', 'Powder'
        OTHER = 'OTHER', 'Other'

    name = models.CharField(max_length=255, db_index=True)
    generic_name = models.CharField(max_length=255, db_index=True)
    manufacturer = models.CharField(max_length=255, blank=True)
    dosage_form = models.CharField(max_length=20, choices=DosageForm.choices)
    strength = models.CharField(max_length=50, help_text='e.g. 500mg, 10ml')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    description = models.TextField(blank=True)
    requires_prescription = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'medicines'
        ordering = ['name']
        unique_together = ('name', 'strength', 'dosage_form')

    def __str__(self):
        return f"{self.name} ({self.strength} {self.get_dosage_form_display()})"


class MedicineStock(models.Model):
    """Per-hospital medicine inventory tracking."""

    medicine = models.ForeignKey(
        Medicine, on_delete=models.CASCADE, related_name='stocks'
    )
    hospital = models.ForeignKey(
        'hospitals.Hospital', on_delete=models.CASCADE, related_name='medicine_stocks'
    )
    quantity_available = models.PositiveIntegerField(default=0)
    reorder_level = models.PositiveIntegerField(
        default=50, help_text='Alert when stock falls below this level'
    )
    batch_number = models.CharField(max_length=50, blank=True)
    expiry_date = models.DateField(null=True, blank=True)
    last_restocked = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'medicine_stock'
        unique_together = ('medicine', 'hospital', 'batch_number')
        ordering = ['medicine__name']

    def __str__(self):
        return f"{self.medicine.name} @ {self.hospital.name} — Qty: {self.quantity_available}"

    @property
    def is_low_stock(self):
        return self.quantity_available <= self.reorder_level


class Prescription(models.Model):
    """Digital prescription issued by a doctor after consultation."""

    class Status(models.TextChoices):
        ISSUED = 'ISSUED', 'Issued'
        VERIFIED = 'VERIFIED', 'Verified'
        PARTIALLY_DISPENSED = 'PARTIALLY_DISPENSED', 'Partially Dispensed'
        DISPENSED = 'DISPENSED', 'Dispensed'

    appointment = models.OneToOneField(
        'appointments.Appointment',
        on_delete=models.CASCADE,
        related_name='prescription',
    )
    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='prescriptions',
        limit_choices_to={'role': 'PATIENT'},
    )
    doctor = models.ForeignKey(
        'hospitals.DoctorProfile',
        on_delete=models.CASCADE,
        related_name='issued_prescriptions',
    )
    diagnosis = models.TextField()
    notes = models.TextField(blank=True)
    status = models.CharField(
        max_length=25, choices=Status.choices, default=Status.ISSUED
    )
    issued_at = models.DateTimeField(auto_now_add=True)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='verified_prescriptions',
        limit_choices_to={'role': 'PHARMACIST'},
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    dispensed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='dispensed_prescriptions',
        limit_choices_to={'role': 'PHARMACIST'},
    )
    dispensed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'prescriptions'
        ordering = ['-issued_at']

    def __str__(self):
        return f"Rx #{self.id} — {self.patient.full_name} by Dr. {self.doctor.user.full_name}"


class PrescriptionItem(models.Model):
    """Individual medicine line in a prescription."""

    prescription = models.ForeignKey(
        Prescription, on_delete=models.CASCADE, related_name='items'
    )
    medicine = models.ForeignKey(
        Medicine, on_delete=models.CASCADE, related_name='prescription_items'
    )
    dosage = models.CharField(max_length=100, help_text='e.g. 1 tablet')
    frequency = models.CharField(max_length=100, help_text='e.g. 3 times a day')
    duration_days = models.PositiveIntegerField(help_text='Number of days')
    quantity = models.PositiveIntegerField(help_text='Total quantity to dispense')
    instructions = models.TextField(blank=True, help_text='e.g. Take after meals')
    is_dispensed = models.BooleanField(default=False)

    class Meta:
        db_table = 'prescription_items'

    def __str__(self):
        return f"{self.medicine.name} — {self.dosage} x {self.frequency}"


class DispenseLog(models.Model):
    """Audit log for medicine dispensing transactions."""

    prescription_item = models.ForeignKey(
        PrescriptionItem, on_delete=models.CASCADE, related_name='dispense_logs'
    )
    dispensed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='dispense_actions',
        limit_choices_to={'role': 'PHARMACIST'},
    )
    quantity_dispensed = models.PositiveIntegerField()
    dispensed_at = models.DateTimeField(auto_now_add=True)
    notes = models.TextField(blank=True)

    class Meta:
        db_table = 'dispense_logs'
        ordering = ['-dispensed_at']

    def __str__(self):
        return (
            f"Dispensed {self.quantity_dispensed}x "
            f"{self.prescription_item.medicine.name} "
            f"by {self.dispensed_by}"
        )
