from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import Prescription, PrescriptionItem, Medicine, MedicineStock, DispenseLog
from appointments.models import Appointment
from accounts.models import User
from hospitals.models import Hospital

def is_pharmacist(user):
    return user.is_authenticated and user.role in ['PHARMACIST', 'ADMIN']

@login_required
def pharmacy_medicines_view(request):
    if not is_pharmacist(request.user):
        messages.error(request, 'Access Denied.')
        return redirect('dashboard')
        
    if request.method == 'POST':
        name = request.POST.get('name')
        generic_name = request.POST.get('generic_name')
        manufacturer = request.POST.get('manufacturer')
        price = request.POST.get('price')
        dosage_form = request.POST.get('dosage_form')
        strength = request.POST.get('strength')
        initial_stock = int(request.POST.get('initial_stock', 0))
        reorder_level = int(request.POST.get('reorder_level', 100))
        hospital_id = request.POST.get('hospital_id')
        
        try:
            with transaction.atomic():
                medicine, created = Medicine.objects.get_or_create(
                    name=name, strength=strength, dosage_form=dosage_form,
                    defaults={
                        'generic_name': generic_name,
                        'manufacturer': manufacturer,
                        'price': price
                    }
                )
                
                if hospital_id:
                    hospital = Hospital.objects.get(id=hospital_id)
                    stock, created = MedicineStock.objects.get_or_create(
                        medicine=medicine, hospital=hospital,
                        defaults={
                            'quantity_available': initial_stock,
                            'reorder_level': reorder_level
                        }
                    )
                    if not created:
                        stock.quantity_available += initial_stock
                        stock.save()
                    
            messages.success(request, 'Medicine and stock updated successfully.')
        except Exception as e:
            messages.error(request, f'Error: {e}')
            
        return redirect('prescriptions:pharmacy_medicines')
        
    medicines = Medicine.objects.all().order_by('-created_at')
    hospitals = Hospital.objects.filter(is_active=True)
    return render(request, 'prescriptions/pharmacy_medicines.html', {
        'medicines': medicines,
        'hospitals': hospitals,
        'dosage_forms': Medicine.DosageForm.choices
    })

@login_required
def prescription_list_view(request):
    user = request.user
    
    if user.role == 'PATIENT':
        prescriptions = Prescription.objects.filter(patient=user)
    elif user.role == 'DOCTOR':
        prescriptions = Prescription.objects.filter(doctor__user=user)
    elif user.role == 'PHARMACIST':
        prescriptions = Prescription.objects.all()
    else:
        prescriptions = Prescription.objects.all()
        
    status_filter = request.GET.get('status')
    if status_filter:
        prescriptions = prescriptions.filter(status=status_filter)
        
    prescriptions = prescriptions.order_by('-issued_at')
    
    return render(request, 'prescriptions/prescription_list.html', {
        'prescriptions': prescriptions,
        'status_choices': Prescription.Status.choices
    })

@login_required
def prescription_detail_view(request, pk):
    prescription = get_object_or_404(Prescription, pk=pk)
    
    # Dispense logic for pharmacist
    if request.method == 'POST' and request.user.role == 'PHARMACIST':
        if prescription.status == 'DISPENSED':
            messages.error(request, 'Already dispensed.')
        else:
            try:
                with transaction.atomic():
                    # Process each item
                    for item in prescription.items.all():
                        medicine = item.medicine
                        stock = MedicineStock.objects.get(medicine=medicine)
                        
                        if stock.quantity_available < item.quantity:
                            raise ValueError(f"Insufficient stock for {medicine.name}. Have {stock.quantity_available}, need {item.quantity}")
                            
                        # Decrease stock
                        stock.quantity_available -= item.quantity
                        stock.save()
                        
                        # Log dispense
                        DispenseLog.objects.create(
                            prescription=prescription,
                            medicine=medicine,
                            dispensed_by=request.user,
                            quantity=item.quantity
                        )
                        
                    # Mark prescription as dispensed
                    prescription.status = 'DISPENSED'
                    prescription.save()
                    messages.success(request, 'Prescription successfully dispensed and stock updated.')
            except Exception as e:
                messages.error(request, f'Dispense failed: {str(e)}')
                
        return redirect('prescriptions:detail', pk=prescription.id)
        
    return render(request, 'prescriptions/prescription_detail.html', {
        'prescription': prescription
    })

@login_required
def issue_prescription_view(request):
    if request.user.role != 'DOCTOR':
        messages.error(request, 'Only doctors can issue prescriptions.')
        return redirect('dashboard')
        
    if request.method == 'POST':
        patient_id = request.POST.get('patient')
        appointment_id = request.POST.get('appointment')
        notes = request.POST.get('notes')
        
        patient = get_object_or_404(User, id=patient_id, role='PATIENT')
        appointment = get_object_or_404(Appointment, id=appointment_id) if appointment_id else None
        
        try:
            with transaction.atomic():
                prescription = Prescription.objects.create(
                    patient=patient,
                    doctor=request.user.doctor_profile,
                    appointment=appointment,
                    notes=notes,
                    status='PENDING'
                )
                
                # Process items
                medicines = request.POST.getlist('medicine[]')
                dosages = request.POST.getlist('dosage[]')
                durations = request.POST.getlist('duration_days[]')
                quantities = request.POST.getlist('quantity[]')
                
                for i in range(len(medicines)):
                    if medicines[i]:
                        PrescriptionItem.objects.create(
                            prescription=prescription,
                            medicine_id=medicines[i],
                            dosage=dosages[i],
                            duration_days=durations[i] or 1,
                            quantity=quantities[i] or 1
                        )
                messages.success(request, 'Prescription issued successfully.')
                return redirect('prescriptions:detail', pk=prescription.id)
        except Exception as e:
            messages.error(request, f"Error: {str(e)}")
            
    # GET context
    recent_patients = User.objects.filter(role='PATIENT') # Simplify for UI
    medicines = Medicine.objects.filter(is_active=True).order_by('name')
    
    # Pre-fill from query params if available
    prefill_patient = request.GET.get('patient')
    prefill_apt = request.GET.get('appointment')
    
    return render(request, 'prescriptions/prescription_issue.html', {
        'patients': recent_patients,
        'medicines': medicines,
        'prefill_patient': int(prefill_patient) if prefill_patient else None,
        'prefill_apt': int(prefill_apt) if prefill_apt else None
    })
