"""
API views for Prescription, Medicine, Stock, and Dispensing workflows.
"""
from rest_framework import viewsets, generics, status
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.utils import timezone
from django.db import transaction

from .models import Medicine, MedicineStock, Prescription, PrescriptionItem, DispenseLog
from .serializers import (
    MedicineSerializer,
    MedicineStockSerializer,
    PrescriptionCreateSerializer,
    PrescriptionDetailSerializer,
    PrescriptionVerifySerializer,
    DispenseSerializer,
    DispenseLogSerializer,
)
from accounts.permissions import (
    IsAdmin,
    IsAdminOrReadOnly,
    IsDoctorOrAdmin,
    IsPharmacistOrAdmin,
)


class MedicineViewSet(viewsets.ModelViewSet):
    """
    Medicine catalog management.
    - GET: Public (search/browse medicines)
    - POST/PUT/DELETE: Admin only
    """
    queryset = Medicine.objects.filter(is_active=True)
    serializer_class = MedicineSerializer
    filterset_fields = ['dosage_form', 'requires_prescription', 'is_active']
    search_fields = ['name', 'generic_name', 'manufacturer']
    ordering_fields = ['name', 'price']

    def get_permissions(self):
        if self.action in ('list', 'retrieve'):
            return [AllowAny()]
        return [IsAuthenticated(), IsAdmin()]


class MedicineStockViewSet(viewsets.ModelViewSet):
    """
    Per-hospital medicine stock management.
    - Admin and Pharmacist access only.
    """
    queryset = MedicineStock.objects.select_related('medicine', 'hospital')
    serializer_class = MedicineStockSerializer
    permission_classes = [IsAuthenticated, IsPharmacistOrAdmin]
    filterset_fields = ['hospital', 'medicine']
    search_fields = ['medicine__name']

    @action(detail=False, methods=['get'], url_path='low-stock')
    def low_stock(self, request):
        """List medicines with stock below reorder level."""
        from django.db.models import F
        low = self.get_queryset().filter(quantity_available__lte=F('reorder_level'))
        hospital_id = request.query_params.get('hospital')
        if hospital_id:
            low = low.filter(hospital_id=hospital_id)
        page = self.paginate_queryset(low)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = self.get_serializer(low, many=True)
        return Response(serializer.data)


class PrescriptionViewSet(viewsets.ModelViewSet):
    """
    Prescription management.
    - Doctors: Create prescriptions
    - Pharmacists: Verify and dispense
    - Patients: View own prescriptions
    - Admins: Full access
    """
    permission_classes = [IsAuthenticated]
    filterset_fields = ['status', 'patient', 'doctor']
    search_fields = ['patient__first_name', 'patient__last_name', 'diagnosis']

    def get_serializer_class(self):
        if self.action == 'create':
            return PrescriptionCreateSerializer
        return PrescriptionDetailSerializer

    def get_queryset(self):
        user = self.request.user
        qs = Prescription.objects.select_related(
            'patient', 'doctor__user', 'appointment', 'verified_by', 'dispensed_by'
        ).prefetch_related('items__medicine')

        if user.role == 'ADMIN':
            return qs
        elif user.role == 'DOCTOR':
            return qs.filter(doctor__user=user)
        elif user.role == 'PHARMACIST':
            return qs  # Pharmacists can see all to verify/dispense
        else:
            return qs.filter(patient=user)

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsDoctorOrAdmin()]
        return [IsAuthenticated()]

    @action(detail=True, methods=['post'], url_path='verify',
            permission_classes=[IsAuthenticated, IsPharmacistOrAdmin])
    def verify(self, request, pk=None):
        """Pharmacist verifies a prescription before dispensing."""
        prescription = self.get_object()

        if prescription.status != Prescription.Status.ISSUED:
            return Response(
                {'detail': f'Cannot verify — current status is "{prescription.status}".'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = PrescriptionVerifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        prescription.status = Prescription.Status.VERIFIED
        prescription.verified_by = request.user
        prescription.verified_at = timezone.now()
        if serializer.validated_data.get('notes'):
            prescription.notes += f"\n[Pharmacist] {serializer.validated_data['notes']}"
        prescription.save()

        return Response(
            PrescriptionDetailSerializer(prescription).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=True, methods=['post'], url_path='dispense',
            permission_classes=[IsAuthenticated, IsPharmacistOrAdmin])
    def dispense(self, request, pk=None):
        """
        Pharmacist dispenses medicines from a verified prescription.
        Auto-decrements stock and creates dispense logs.
        """
        prescription = self.get_object()

        if prescription.status not in (
            Prescription.Status.VERIFIED,
            Prescription.Status.PARTIALLY_DISPENSED,
        ):
            return Response(
                {'detail': 'Prescription must be verified before dispensing.'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = DispenseSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        with transaction.atomic():
            for item_data in serializer.validated_data['items']:
                try:
                    rx_item = PrescriptionItem.objects.get(
                        id=item_data['prescription_item_id'],
                        prescription=prescription,
                    )
                except PrescriptionItem.DoesNotExist:
                    return Response(
                        {'detail': f'Item {item_data["prescription_item_id"]} not found.'},
                        status=status.HTTP_404_NOT_FOUND,
                    )

                qty = item_data['quantity']

                # Decrement stock
                stock = MedicineStock.objects.filter(
                    medicine=rx_item.medicine,
                    hospital=prescription.appointment.hospital,
                    quantity_available__gte=qty,
                ).first()

                if not stock:
                    return Response(
                        {'detail': f'Insufficient stock for {rx_item.medicine.name}.'},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                stock.quantity_available -= qty
                stock.save()

                # Create dispense log
                DispenseLog.objects.create(
                    prescription_item=rx_item,
                    dispensed_by=request.user,
                    quantity_dispensed=qty,
                    notes=item_data.get('notes', ''),
                )

                rx_item.is_dispensed = True
                rx_item.save()

            # Update prescription status
            all_dispensed = not prescription.items.filter(is_dispensed=False).exists()
            prescription.status = (
                Prescription.Status.DISPENSED
                if all_dispensed
                else Prescription.Status.PARTIALLY_DISPENSED
            )
            prescription.dispensed_by = request.user
            prescription.dispensed_at = timezone.now()
            prescription.save()

        return Response(
            PrescriptionDetailSerializer(prescription).data,
            status=status.HTTP_200_OK,
        )

    @action(detail=False, methods=['get'], url_path='patient/(?P<patient_id>[^/.]+)')
    def patient_prescriptions(self, request, patient_id=None):
        """Get prescription history for a specific patient."""
        qs = self.get_queryset().filter(patient_id=patient_id)
        page = self.paginate_queryset(qs)
        if page is not None:
            serializer = PrescriptionDetailSerializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        serializer = PrescriptionDetailSerializer(qs, many=True)
        return Response(serializer.data)
