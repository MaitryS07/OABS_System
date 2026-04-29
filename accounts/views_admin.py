from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction

from accounts.models import User
from hospitals.models import Hospital, Department, DoctorProfile

def is_admin(user):
    return user.is_authenticated and user.role == 'ADMIN'

@login_required
def admin_hospitals_view(request):
    if not is_admin(request.user):
        messages.error(request, 'Access Denied.')
        return redirect('dashboard')
        
    if request.method == 'POST':
        name = request.POST.get('name')
        hospital_type = request.POST.get('hospital_type')
        address = request.POST.get('address')
        city = request.POST.get('city')
        state = request.POST.get('state')
        pincode = request.POST.get('pincode')
        phone = request.POST.get('phone')
        total_beds = request.POST.get('total_beds', 0)
        
        try:
            Hospital.objects.create(
                name=name, hospital_type=hospital_type, address=address,
                city=city, state=state, pincode=pincode, phone=phone,
                total_beds=total_beds
            )
            messages.success(request, 'Hospital added successfully.')
        except Exception as e:
            messages.error(request, f'Error adding hospital: {e}')
            
        return redirect('admin_hospitals')
        
    hospitals = Hospital.objects.all().order_by('-created_at')
    return render(request, 'admin_panel/hospitals.html', {
        'hospitals': hospitals,
        'types': Hospital.HospitalType.choices
    })





@login_required
def admin_users_view(request):
    if not is_admin(request.user):
        messages.error(request, 'Access Denied.')
        return redirect('dashboard')
        
    if request.method == 'POST':
        email = request.POST.get('email')
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        role = request.POST.get('role')
        password = request.POST.get('password')
        
        try:
            with transaction.atomic():
                user = User.objects.create_user(
                    email=email, password=password,
                    first_name=first_name, last_name=last_name, role=role
                )
                
                if role == 'DOCTOR':
                    hospital_id = request.POST.get('hospital')
                    dept_id = request.POST.get('department')
                    specialization = request.POST.get('specialization')
                    fee = request.POST.get('fee', 0)
                    
                    DoctorProfile.objects.create(
                        user=user,
                        hospital_id=hospital_id,
                        department_id=dept_id if dept_id else None,
                        specialization=specialization,
                        consultation_fee=fee
                    )
            messages.success(request, f'{role} account created successfully.')
        except Exception as e:
            messages.error(request, f'Error creating user: {e}')
            
        return redirect('admin_users')
        
    staff_users = User.objects.filter(role__in=['DOCTOR', 'PHARMACIST', 'LAB_TECH', 'ADMIN']).order_by('-date_joined')
    return render(request, 'admin_panel/users.html', {
        'staff_users': staff_users,
        'hospitals': Hospital.objects.filter(is_active=True),
        'departments': Department.objects.all(),
        'roles': [c for c in User.Role.choices if c[0] != 'PATIENT']
    })
