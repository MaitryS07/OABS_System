from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Appointment, AppointmentStatusLog
from hospitals.models import DoctorProfile

@login_required
def appointment_list_view(request):
    user = request.user
    
    if user.role == 'PATIENT':
        appointments = Appointment.objects.filter(patient=user)
    elif user.role == 'DOCTOR':
        appointments = Appointment.objects.filter(doctor__user=user)
    else:
        appointments = Appointment.objects.all()
        
    status_filter = request.GET.get('status')
    if status_filter:
        appointments = appointments.filter(status=status_filter)
        
    appointments = appointments.order_by('-date', '-time_slot_start')
    
    return render(request, 'appointments/appointment_list.html', {
        'appointments': appointments,
        'status_choices': Appointment.Status.choices
    })

@login_required
def appointment_book_view(request):
    if request.user.role != 'PATIENT':
        messages.error(request, 'Only patients can book appointments.')
        return redirect('dashboard')
        
    if request.method == 'POST':
        doctor_id = request.POST.get('doctor_id')
        date = request.POST.get('date')
        time_slot = request.POST.get('time_slot')
        reason = request.POST.get('reason_for_visit')
        
        doctor = get_object_or_404(DoctorProfile, id=doctor_id)
        
        # In a real app, validate availability here...
        
        appointment = Appointment.objects.create(
            patient=request.user,
            doctor=doctor,
            date=date,
            time_slot_start=time_slot,
            time_slot_end=time_slot, # Simplified for UI
            reason_for_visit=reason,
            status='PENDING'
        )
        
        AppointmentStatusLog.objects.create(
            appointment=appointment,
            status='PENDING',
            changed_by=request.user,
            notes="Initial booking"
        )
        
        messages.success(request, 'Appointment booked successfully!')
        return redirect('appointments:detail', pk=appointment.id)
        
    doctor_id = request.GET.get('doctor')
    selected_doctor = None
    if doctor_id:
        selected_doctor = get_object_or_404(DoctorProfile, id=doctor_id)
        
    return render(request, 'appointments/appointment_book.html', {
        'doctors': DoctorProfile.objects.filter(is_available=True),
        'selected_doctor': selected_doctor
    })

@login_required
def appointment_detail_view(request, pk):
    appointment = get_object_or_404(Appointment, pk=pk)
    
    # Security check
    if request.user.role == 'PATIENT' and appointment.patient != request.user:
        messages.error(request, 'Access denied.')
        return redirect('appointments:list')
    if request.user.role == 'DOCTOR' and appointment.doctor.user != request.user:
        messages.error(request, 'Access denied.')
        return redirect('appointments:list')
        
    if request.method == 'POST':
        action = request.POST.get('action')
        notes = request.POST.get('notes', '')
        
        if action == 'cancel' and appointment.status in ['PENDING', 'CONFIRMED']:
            appointment.status = 'CANCELLED'
            appointment.cancellation_reason = notes or "Cancelled by user"
            appointment.save()
            
            AppointmentStatusLog.objects.create(
                appointment=appointment,
                status='CANCELLED',
                changed_by=request.user,
                notes=appointment.cancellation_reason
            )
            messages.success(request, 'Appointment cancelled.')
            
        elif action == 'confirm' and request.user.role == 'DOCTOR' and appointment.status == 'PENDING':
            appointment.status = 'CONFIRMED'
            appointment.save()
            AppointmentStatusLog.objects.create(
                appointment=appointment, status='CONFIRMED', changed_by=request.user
            )
            messages.success(request, 'Appointment confirmed.')
            
        elif action == 'complete' and request.user.role == 'DOCTOR' and appointment.status == 'CONFIRMED':
            appointment.status = 'COMPLETED'
            appointment.save()
            AppointmentStatusLog.objects.create(
                appointment=appointment, status='COMPLETED', changed_by=request.user
            )
            messages.success(request, 'Appointment marked as completed.')
            
        return redirect('appointments:detail', pk=appointment.id)
        
    logs = appointment.status_logs.all().order_by('-created_at')
    
    return render(request, 'appointments/appointment_detail.html', {
        'appointment': appointment,
        'logs': logs
    })
