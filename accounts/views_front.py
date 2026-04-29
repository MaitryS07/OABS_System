from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import TemplateView

from .models import User, PatientProfile
from appointments.models import Appointment
from prescriptions.models import Prescription


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
        
    if request.method == 'POST':
        email = request.POST.get('username')
        password = request.POST.get('password')
        
        try:
            user = User.objects.get(email=email)
            if user.check_password(password):
                login(request, user)
                messages.success(request, f'Welcome back, {user.first_name}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid email or password.')
        except User.DoesNotExist:
            messages.error(request, 'Invalid email or password.')
            
    return render(request, 'accounts/login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
        
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        phone = request.POST.get('phone')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        
        if password != password_confirm:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'accounts/register.html')
            
        if User.objects.filter(email=email).exists():
            messages.error(request, 'Email is already registered.')
            return render(request, 'accounts/register.html')
            
        user = User.objects.create_user(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            phone=phone,
            role=User.Role.PATIENT
        )
        PatientProfile.objects.create(user=user)
        
        login(request, user)
        messages.success(request, 'Account created successfully! Welcome to OABS.')
        return redirect('dashboard')
        
    return render(request, 'accounts/register.html')


@login_required
def dashboard_view(request):
    context = {}
    user = request.user
    
    if user.role == 'PATIENT':
        appointments = Appointment.objects.filter(patient=user)
        context['upcoming_count'] = appointments.filter(
            status__in=['PENDING', 'CONFIRMED']
        ).count()
        context['prescription_count'] = Prescription.objects.filter(patient=user).count()
        context['recent_appointments'] = appointments.order_by('-date', '-time_slot_start')[:5]
        
    elif user.role == 'DOCTOR':
        from django.utils import timezone
        today = timezone.now().date()
        appointments = Appointment.objects.filter(doctor__user=user)
        
        context['today_appointments'] = appointments.filter(date=today).count()
        context['pending_count'] = appointments.filter(status='PENDING').count()
        context['recent_appointments'] = appointments.filter(
            date__gte=today
        ).order_by('date', 'time_slot_start')[:5]
        
    elif user.role == 'ADMIN':
        context['stats'] = {
            'total_users': User.objects.count()
        }
        context['recent_appointments'] = Appointment.objects.all().order_by('-created_at')[:5]
        
    elif user.role == 'PHARMACIST':
        from prescriptions.models import MedicineStock
        context['pending_count'] = Prescription.objects.filter(status='ISSUED').count()
        context['low_stock_count'] = len([s for s in MedicineStock.objects.all() if s.is_low_stock])
        context['recent_prescriptions'] = Prescription.objects.all().order_by('-issued_at')[:5]
        
    return render(request, 'accounts/dashboard.html', context)


@login_required
def profile_view(request):
    user = request.user
    profile = None
    
    if user.role == 'PATIENT':
        profile, _ = PatientProfile.objects.get_or_create(user=user)
        
    if request.method == 'POST':
        if 'update_personal' in request.POST:
            user.first_name = request.POST.get('first_name', user.first_name)
            user.last_name = request.POST.get('last_name', user.last_name)
            user.phone = request.POST.get('phone', user.phone)
            user.address = request.POST.get('address', user.address)
            
            if 'profile_picture' in request.FILES:
                user.profile_picture = request.FILES['profile_picture']
                
            user.save()
            messages.success(request, 'Personal information updated.')
            
        elif 'update_medical' in request.POST and profile:
            profile.blood_group = request.POST.get('blood_group', profile.blood_group)
            profile.insurance_id = request.POST.get('insurance_id', profile.insurance_id)
            profile.allergies = request.POST.get('allergies', profile.allergies)
            profile.chronic_conditions = request.POST.get('chronic_conditions', profile.chronic_conditions)
            profile.current_medications = request.POST.get('current_medications', profile.current_medications)
            profile.emergency_contact_name = request.POST.get('emergency_contact_name', profile.emergency_contact_name)
            profile.emergency_contact_phone = request.POST.get('emergency_contact_phone', profile.emergency_contact_phone)
            profile.save()
            messages.success(request, 'Medical history updated.')
            
        return redirect('profile')
        
    return render(request, 'accounts/profile.html', {
        'user': user,
        'profile': profile,
        'blood_groups': PatientProfile.BloodGroup.choices
    })
