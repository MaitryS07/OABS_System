"""
Serializers for Medicine, Prescription, Stock, and Dispensing workflows.
"""
from rest_framework import serializers
from django.utils import timezone

from .models import Medicine, MedicineStock, Prescription, PrescriptionItem, DispenseLog


class MedicineSerializer(serializers.ModelSerializer):
    """Serializer for the medicine catalog."""

    class Meta:
        model = Medicine
        fields = [
            'id', 'name', 'generic_name', 'manufacturer', 'dosage_form',
            'strength', 'price', 'description', 'requires_prescription',
            'is_active', 'created_at', 'updated_at',
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class MedicineStockSerializer(serializers.ModelSerializer):
    """Serializer for per-hospital medicine stock."""

    medicine_name = serializers.CharField(source='medicine.name', read_only=True)
    hospital_name = serializers.CharField(source='hospital.name', read_only=True)
    is_low_stock = serializers.BooleanField(read_only=True)

    class Meta:
        model = MedicineStock
        fields = [
            'id', 'medicine', 'medicine_name', 'hospital', 'hospital_name',
            'quantity_available', 'reorder_level', 'batch_number',
            'expiry_date', 'last_restocked', 'is_low_stock', 'updated_at',
        ]
        read_only_fields = ['id', 'updated_at']


class PrescriptionItemSerializer(serializers.ModelSerializer):
    """Serializer for individual medicine in a prescription."""

    medicine_name = serializers.CharField(source='medicine.name', read_only=True)
    medicine_strength = serializers.CharField(source='medicine.strength', read_only=True)

    class Meta:
        model = PrescriptionItem
        fields = [
            'id', 'medicine', 'medicine_name', 'medicine_strength',
            'dosage', 'frequency', 'duration_days', 'quantity',
            'instructions', 'is_dispensed',
        ]
        read_only_fields = ['id', 'is_dispensed']


class PrescriptionCreateSerializer(serializers.ModelSerializer):
    """Serializer for doctors to create prescriptions with nested items."""

    items = PrescriptionItemSerializer(many=True)

    class Meta:
        model = Prescription
        fields = [
            'id', 'appointment', 'diagnosis', 'notes', 'items',
            'status', 'issued_at',
        ]
        read_only_fields = ['id', 'status', 'issued_at']

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        request = self.context['request']
        # Auto-fill doctor and patient from appointment
        appointment = validated_data['appointment']
        validated_data['patient'] = appointment.patient
        validated_data['doctor'] = appointment.doctor
        prescription = Prescription.objects.create(**validated_data)

        for item_data in items_data:
            PrescriptionItem.objects.create(prescription=prescription, **item_data)

        return prescription

    def validate_appointment(self, value):
        if hasattr(value, 'prescription'):
            raise serializers.ValidationError(
                'A prescription already exists for this appointment.'
            )
        if value.status != 'COMPLETED':
            raise serializers.ValidationError(
                'Prescription can only be issued for completed appointments.'
            )
        return value


class PrescriptionDetailSerializer(serializers.ModelSerializer):
    """Full prescription view with nested items and user info."""

    items = PrescriptionItemSerializer(many=True, read_only=True)
    patient_name = serializers.CharField(source='patient.full_name', read_only=True)
    doctor_name = serializers.SerializerMethodField()
    verified_by_name = serializers.CharField(
        source='verified_by.full_name', read_only=True, default=None
    )
    dispensed_by_name = serializers.CharField(
        source='dispensed_by.full_name', read_only=True, default=None
    )

    class Meta:
        model = Prescription
        fields = [
            'id', 'appointment', 'patient', 'patient_name', 'doctor',
            'doctor_name', 'diagnosis', 'notes', 'status', 'items',
            'issued_at', 'verified_by', 'verified_by_name', 'verified_at',
            'dispensed_by', 'dispensed_by_name', 'dispensed_at', 'updated_at',
        ]
        read_only_fields = fields

    def get_doctor_name(self, obj):
        return f"Dr. {obj.doctor.user.full_name}"


class PrescriptionVerifySerializer(serializers.Serializer):
    """Serializer for pharmacist verification of a prescription."""

    notes = serializers.CharField(required=False, allow_blank=True, default='')


class DispenseLogSerializer(serializers.ModelSerializer):
    """Serializer for dispense log entries."""

    dispensed_by_name = serializers.CharField(
        source='dispensed_by.full_name', read_only=True, default=None
    )

    class Meta:
        model = DispenseLog
        fields = [
            'id', 'prescription_item', 'dispensed_by', 'dispensed_by_name',
            'quantity_dispensed', 'dispensed_at', 'notes',
        ]
        read_only_fields = ['id', 'dispensed_at']


class DispenseSerializer(serializers.Serializer):
    """
    Serializer for dispensing medicines from a prescription.
    Accepts a list of items to dispense with quantities.
    """

    class ItemDispense(serializers.Serializer):
        prescription_item_id = serializers.IntegerField()
        quantity = serializers.IntegerField(min_value=1)
        notes = serializers.CharField(required=False, allow_blank=True, default='')

    items = ItemDispense(many=True)
