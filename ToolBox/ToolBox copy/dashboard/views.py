from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login
from django.contrib.admin.views.decorators import staff_member_required
from services.models import Booking, Technician, ServiceCategory
from django.db.models import Sum
from django.contrib import messages

def admin_login(request):
    if request.method == 'POST':
        username_or_email = request.POST.get('username')
        password = request.POST.get('password')

        # Authenticate by username
        user = authenticate(request, username=username_or_email, password=password)

        # If username fails, try email
        if not user:
            from django.contrib.auth.models import User
            try:
                user_obj = User.objects.get(email=username_or_email)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user and user.is_staff:
            login(request, user)
            return redirect('admin_dashboard')
        else:
            messages.error(request, "Invalid credentials or not an admin.")

    return render(request, 'admin_login.html')


@staff_member_required
def admin_dashboard(request):
    bookings = Booking.objects.all().order_by('-created_at')
    technicians = Technician.objects.all()
    categories = ServiceCategory.objects.all()

    # Determine which action the POST request is for
    if request.method == 'POST':
        action = request.POST.get('action')

        # Add Technician
        if action == 'add_tech':
            Technician.objects.create(
                name=request.POST['name'],
                role_id=request.POST['role'],
                phone=request.POST['phone']
            )
            messages.success(request, "Technician added successfully.")

        # Assign or Change Technician
        elif action == 'assign_tech':
            booking = Booking.objects.get(id=request.POST['booking_id'])
            tech = Technician.objects.get(id=request.POST['tech'])
            booking.technician = tech
            booking.status = 'Assigned'
            booking.save()
            messages.success(request, f"{tech.name} assigned to booking.")

        # Mark Booking as Done
        elif action == 'mark_done':
            booking = Booking.objects.get(id=request.POST['booking_id'])
            booking.status = 'Done'
            booking.save()
            messages.success(request, f"Booking marked as Done.")

        return redirect('admin_dashboard')  # avoid resubmission on refresh

    # Technician stats
    tech_stats = []
    for t in technicians:
        completed_bookings = Booking.objects.filter(technician=t, status='Done')
        total_tasks = completed_bookings.count()
        total_earned = completed_bookings.aggregate(Sum('service__price'))['service__price__sum'] or 0
        tech_stats.append({
            'technician': t,
            'total_tasks': total_tasks,
            'total_earned': total_earned
        })

    return render(request, 'admin_dashboard.html', {
        'bookings': bookings,
        'categories': categories,
        'tech_stats': tech_stats
    })
