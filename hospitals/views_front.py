from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Hospital, DoctorProfile, Department

@login_required
def hospital_list_view(request):
    hospitals = Hospital.objects.filter(is_active=True).order_by('name')
    return render(request, 'hospitals/hospital_list.html', {
        'hospitals': hospitals
    })

@login_required
def doctor_list_view(request):
    doctors = DoctorProfile.objects.filter(is_available=True).select_related(
        'user', 'hospital', 'department'
    )
    
    # Optional filtering
    hospital_id = request.GET.get('hospital')
    if hospital_id:
        doctors = doctors.filter(hospital_id=hospital_id)
        
    specialization = request.GET.get('specialization')
    if specialization:
        doctors = doctors.filter(specialization__icontains=specialization)
        
    return render(request, 'hospitals/doctor_list.html', {
        'doctors': doctors,
        'hospitals': Hospital.objects.filter(is_active=True)
    })

@login_required
def doctor_detail_view(request, pk):
    doctor = get_object_or_404(DoctorProfile, pk=pk)
    # Get active availability slots for this doctor
    slots = doctor.availability_slots.filter(is_active=True).order_by('day_of_week', 'start_time')
    
    return render(request, 'hospitals/doctor_detail.html', {
        'doctor': doctor,
        'slots': slots
    })
