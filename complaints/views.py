import csv
import datetime
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.http import HttpResponse, Http404
from django.contrib.auth.models import User
from django.core.mail import send_mail

from .models import Department, Profile, ComplaintCategory, Complaint, ComplaintStatusHistory, Notification, Feedback
from .forms import (
    StudentRegistrationForm, ComplaintForm, StatusUpdateForm, 
    AssignmentForm, FeedbackForm, DepartmentForm, StaffCreationForm
)

# Custom Role-Based Decorators
def student_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if request.user.profile.role != 'STUDENT':
            messages.error(request, "Access denied. Student permissions required.")
            return redirect('dashboard_redirect')
        return view_func(request, *args, **kwargs)
    return wrapper

def staff_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if request.user.profile.role not in ['STAFF', 'ADMIN']:
            messages.error(request, "Access denied. Staff/Admin permissions required.")
            return redirect('dashboard_redirect')
        return view_func(request, *args, **kwargs)
    return wrapper

def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('login')
        if request.user.profile.role != 'ADMIN':
            messages.error(request, "Access denied. Admin permissions required.")
            return redirect('dashboard_redirect')
        return view_func(request, *args, **kwargs)
    return wrapper


# Email Notification Helper
def send_complaint_notification(user, complaint, message):
    if user and user.email:
        # Create database notification
        Notification.objects.create(user=user, complaint=complaint, message=message)
        # Send Email
        try:
            subject = f"CampusCare - Complaint #{complaint.complaint_id} Update"
            send_mail(
                subject,
                message,
                'campuscare-system@college.edu',
                [user.email],
                fail_silently=True
            )
        except Exception:
            pass


# 1. Landing Page View
def landing(request):
    # Public stats for landing page hero
    total_complaints = Complaint.objects.count()
    resolved_complaints = Complaint.objects.filter(status='RESOLVED').count() + Complaint.objects.filter(status='CLOSED').count()
    active_complaints = Complaint.objects.filter(status__in=['PENDING', 'ASSIGNED', 'IN_PROGRESS']).count()
    
    context = {
        'total_complaints': total_complaints,
        'resolved_complaints': resolved_complaints,
        'active_complaints': active_complaints,
    }
    return render(request, 'landing.html', context)


# 2. Registration Page View (Student)
def register_student(request):
    if request.user.is_authenticated:
        return redirect('dashboard_redirect')
    
    if request.method == 'POST':
        form = StudentRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Registration successful! You can now log in.")
            return redirect('login')
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = StudentRegistrationForm()
    
    return render(request, 'register.html', {'form': form})


# 3. Custom Redirect Helper based on User Role
@login_required
def dashboard_redirect(request):
    role = request.user.profile.role
    if role == 'STUDENT':
        return redirect('dashboard_student')
    elif role == 'STAFF':
        return redirect('dashboard_staff')
    elif role == 'ADMIN':
        return redirect('dashboard_admin')
    else:
        # Fallback
        return redirect('landing')


# 4. Student Dashboard View
@login_required
@student_required
def dashboard_student(request):
    complaints = Complaint.objects.filter(submitted_by=request.user)
    
    total = complaints.count()
    pending = complaints.filter(status='PENDING').count()
    in_progress = complaints.filter(status='IN_PROGRESS').count()
    resolved = complaints.filter(status__in=['RESOLVED', 'CLOSED']).count()
    
    recent_complaints = complaints.order_by('-created_at')[:5]
    
    context = {
        'total': total,
        'pending': pending,
        'in_progress': in_progress,
        'resolved': resolved,
        'recent_complaints': recent_complaints,
    }
    return render(request, 'dashboard_student.html', context)


# 5. Staff Dashboard View
@login_required
@staff_required
def dashboard_staff(request):
    # Staff can see complaints assigned to them, or assigned to their department
    staff_profile = request.user.profile
    assigned_complaints = Complaint.objects.filter(
        Q(assigned_staff=request.user) | 
        Q(assigned_department=staff_profile.department, assigned_staff=None)
    )
    
    total_assigned = assigned_complaints.count()
    high_priority = assigned_complaints.filter(priority__in=['HIGH', 'EMERGENCY']).count()
    pending_tasks = assigned_complaints.filter(status__in=['PENDING', 'ASSIGNED', 'IN_PROGRESS']).count()
    resolved_tasks = assigned_complaints.filter(status__in=['RESOLVED', 'CLOSED']).count()
    
    # Filtering query parameters
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    
    filtered_complaints = assigned_complaints
    if status_filter:
        filtered_complaints = filtered_complaints.filter(status=status_filter)
    if priority_filter:
        filtered_complaints = filtered_complaints.filter(priority=priority_filter)
        
    filtered_complaints = filtered_complaints.order_by('-updated_at')
    
    context = {
        'total_assigned': total_assigned,
        'high_priority': high_priority,
        'pending_tasks': pending_tasks,
        'resolved_tasks': resolved_tasks,
        'complaints': filtered_complaints,
        'status_filter': status_filter,
        'priority_filter': priority_filter,
    }
    return render(request, 'dashboard_staff.html', context)


# 6. Admin Dashboard View
@login_required
@admin_required
def dashboard_admin(request):
    all_complaints = Complaint.objects.all()
    
    total = all_complaints.count()
    pending = all_complaints.filter(status='PENDING').count()
    in_progress = all_complaints.filter(status='IN_PROGRESS').count()
    resolved = all_complaints.filter(status__in=['RESOLVED', 'CLOSED']).count()
    emergency = all_complaints.filter(priority='EMERGENCY').count()
    
    # Department-wise statistics
    dept_stats = Department.objects.annotate(
        count=Count('assigned_complaints')
    ).values('name', 'count')
    
    # Category-wise statistics
    cat_stats = ComplaintCategory.objects.annotate(
        count=Count('complaints')
    ).values('name', 'count')
    
    # Recent complaints
    recent_complaints = all_complaints.order_by('-created_at')[:8]
    
    # For Monthly Trends Chart (Past 6 months including current)
    monthly_data = []
    today = datetime.date.today()
    for i in range(5, -1, -1):
        # Calculate month date boundaries
        year = today.year
        month = today.month - i
        if month <= 0:
            month += 12
            year -= 1
        
        month_name = datetime.date(year, month, 1).strftime("%B %Y")
        count = all_complaints.filter(created_at__year=year, created_at__month=month).count()
        monthly_data.append({'month': month_name, 'count': count})
        
    context = {
        'total': total,
        'pending': pending,
        'in_progress': in_progress,
        'resolved': resolved,
        'emergency': emergency,
        'dept_stats': list(dept_stats),
        'cat_stats': list(cat_stats),
        'monthly_data': monthly_data,
        'recent_complaints': recent_complaints,
    }
    return render(request, 'dashboard_admin.html', context)


# 7. Submit Complaint Page (Student)
@login_required
@student_required
def submit_complaint(request):
    if request.method == 'POST':
        form = ComplaintForm(request.POST, request.FILES)
        if form.is_valid():
            complaint = form.save(commit=False)
            complaint.submitted_by = request.user
            complaint.status = 'PENDING'
            complaint.save()
            
            # Create Status History
            ComplaintStatusHistory.objects.create(
                complaint=complaint,
                status='PENDING',
                updated_by=request.user,
                comments="Complaint submitted successfully."
            )
            
            # Send dynamic notifications
            if not complaint.is_anonymous:
                send_complaint_notification(
                    request.user, 
                    complaint, 
                    f"Hi {request.user.first_name}, your complaint '{complaint.title}' has been successfully registered with ID {complaint.complaint_id}."
                )
            
            # Alert Admins of new Emergency complaint
            if complaint.priority == 'EMERGENCY':
                admins = User.objects.filter(profile__role='ADMIN')
                for admin in admins:
                    send_complaint_notification(
                        admin,
                        complaint,
                        f"ALERT: A new EMERGENCY priority complaint '{complaint.title}' (ID: {complaint.complaint_id}) has been submitted."
                    )
            
            messages.success(request, f"Complaint submitted successfully! Ticket ID: {complaint.complaint_id}")
            return redirect('my_complaints')
        else:
            messages.error(request, "Failed to submit complaint. Please check your form input.")
    else:
        form = ComplaintForm()
    
    return render(request, 'complaint_submit.html', {'form': form})


# 8. Complaint Details Page & Processing Panel (All Roles)
@login_required
def complaint_detail(request, complaint_id):
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    profile = request.user.profile
    
    # Security/Access control:
    # Students can only see their own complaint (unless it is anonymous, but they submitted it).
    # If the student submitted anonymously, they can still view it, but only they can view it.
    if profile.role == 'STUDENT' and complaint.submitted_by != request.user:
        raise Http404("You do not have access to view this complaint.")
        
    history = complaint.status_history.all().order_by('updated_at')
    
    # Initialize Forms
    status_form = None
    assign_form = None
    feedback_form = None
    
    # Process Actions based on Roles
    if request.method == 'POST':
        # 1. Staff Status Updates
        if 'update_status' in request.POST and profile.role in ['STAFF', 'ADMIN']:
            status_form = StatusUpdateForm(request.POST, request.FILES)
            if status_form.is_valid():
                new_status = status_form.cleaned_data['status']
                comments = status_form.cleaned_data['comments']
                proof = status_form.cleaned_data['resolution_proof']
                
                complaint.status = new_status
                if new_status == 'RESOLVED':
                    complaint.resolution_details = comments
                    if proof:
                        complaint.resolution_proof = proof
                complaint.save()
                
                ComplaintStatusHistory.objects.create(
                    complaint=complaint,
                    status=new_status,
                    updated_by=request.user,
                    comments=comments
                )
                
                # Notify Student (if not anonymous)
                if complaint.submitted_by and not complaint.is_anonymous:
                    send_complaint_notification(
                        complaint.submitted_by,
                        complaint,
                        f"Your complaint #{complaint.complaint_id} status has been updated to {complaint.get_status_display()} by staff. Updates: {comments or 'No notes added.'}"
                    )
                
                messages.success(request, f"Complaint status updated to {new_status} successfully.")
                return redirect('complaint_detail', complaint_id=complaint.complaint_id)
        
        # 2. Admin Assignment / Priority update
        elif 'update_assignment' in request.POST and profile.role == 'ADMIN':
            assign_form = AssignmentForm(request.POST, instance=complaint)
            if assign_form.is_valid():
                complaint = assign_form.save(commit=False)
                # Automatically move from PENDING to ASSIGNED if department/staff is assigned
                if complaint.status == 'PENDING' and (complaint.assigned_department or complaint.assigned_staff):
                    complaint.status = 'ASSIGNED'
                
                complaint.save()
                
                # Record Assignment in History
                staff_name = complaint.assigned_staff.get_full_name() if complaint.assigned_staff else "None"
                dept_name = complaint.assigned_department.name if complaint.assigned_department else "None"
                note = f"Assigned to Department: {dept_name}, Staff: {staff_name}. Priority set to {complaint.get_priority_display()}."
                
                ComplaintStatusHistory.objects.create(
                    complaint=complaint,
                    status=complaint.status,
                    updated_by=request.user,
                    comments=note
                )
                
                # Notify Assigned Staff
                if complaint.assigned_staff:
                    send_complaint_notification(
                        complaint.assigned_staff,
                        complaint,
                        f"New Task: Complaint #{complaint.complaint_id} ('{complaint.title}') has been assigned to you by the administrator."
                    )
                
                # Notify Student
                if complaint.submitted_by and not complaint.is_anonymous:
                    send_complaint_notification(
                        complaint.submitted_by,
                        complaint,
                        f"Your complaint #{complaint.complaint_id} has been assigned to {dept_name}. Priority: {complaint.get_priority_display()}."
                    )
                
                messages.success(request, "Complaint assignments and priority updated.")
                return redirect('complaint_detail', complaint_id=complaint.complaint_id)
                
        # 3. Student Rating Feedback
        elif 'submit_feedback' in request.POST and profile.role == 'STUDENT' and complaint.status == 'RESOLVED':
            feedback_form = FeedbackForm(request.POST)
            if feedback_form.is_valid():
                feedback = feedback_form.save(commit=False)
                feedback.complaint = complaint
                feedback.save()
                
                # Automatically close complaint after receiving feedback
                complaint.status = 'CLOSED'
                complaint.save()
                
                ComplaintStatusHistory.objects.create(
                    complaint=complaint,
                    status='CLOSED',
                    updated_by=request.user,
                    comments=f"Feedback submitted. Complaint closed. Rating: {feedback.rating}/5 stars."
                )
                
                # Notify Staff assigned to complaint
                if complaint.assigned_staff:
                    send_complaint_notification(
                        complaint.assigned_staff,
                        complaint,
                        f"Feedback Received: The student has reviewed and rated complaint #{complaint.complaint_id} as {feedback.rating}/5 stars."
                    )
                
                messages.success(request, "Thank you for your feedback! The ticket has been closed.")
                return redirect('complaint_detail', complaint_id=complaint.complaint_id)
    
    # Standard Form Initializations if GET request
    if profile.role in ['STAFF', 'ADMIN']:
        status_form = StatusUpdateForm(initial={'status': complaint.status})
    if profile.role == 'ADMIN':
        assign_form = AssignmentForm(instance=complaint)
    if profile.role == 'STUDENT' and complaint.status == 'RESOLVED':
        feedback_form = FeedbackForm()
        
    context = {
        'complaint': complaint,
        'history': history,
        'status_form': status_form,
        'assign_form': assign_form,
        'feedback_form': feedback_form,
    }
    return render(request, 'complaint_detail.html', context)


# 9. Reopen Complaint (Student Only)
@login_required
@student_required
def reopen_complaint(request, complaint_id):
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    
    if complaint.submitted_by != request.user:
        messages.error(request, "Permission denied.")
        return redirect('dashboard_redirect')
        
    if complaint.status not in ['RESOLVED', 'CLOSED']:
        messages.error(request, "Only resolved or closed complaints can be reopened.")
        return redirect('complaint_detail', complaint_id=complaint.complaint_id)
        
    if request.method == 'POST':
        reason = request.POST.get('reopen_reason', 'No reason specified.')
        
        # Reset resolution info and change status back to IN_PROGRESS
        complaint.status = 'IN_PROGRESS'
        complaint.resolution_details = None
        if complaint.resolution_proof:
            complaint.resolution_proof.delete(save=False)
            complaint.resolution_proof = None
            
        # Delete existing feedback if present, to allow fresh submission later
        if hasattr(complaint, 'feedback'):
            complaint.feedback.delete()
            
        complaint.save()
        
        # Log History
        ComplaintStatusHistory.objects.create(
            complaint=complaint,
            status='IN_PROGRESS',
            updated_by=request.user,
            comments=f"Complaint REOPENED by student. Reason: {reason}"
        )
        
        # Notify assigned staff
        if complaint.assigned_staff:
            send_complaint_notification(
                complaint.assigned_staff,
                complaint,
                f"REOPENED: Complaint #{complaint.complaint_id} has been reopened by the student. Reason: {reason}"
            )
            
        # Notify admin department
        elif complaint.assigned_department:
            admins = User.objects.filter(profile__role='ADMIN')
            for admin in admins:
                send_complaint_notification(
                    admin,
                    complaint,
                    f"REOPENED: Complaint #{complaint.complaint_id} in {complaint.assigned_department.name} was reopened by the student."
                )
                
        messages.success(request, f"Complaint #{complaint.complaint_id} has been reopened.")
        return redirect('complaint_detail', complaint_id=complaint.complaint_id)
        
    return render(request, 'complaint_reopen.html', {'complaint': complaint})


# 10. My Complaints Page (Student)
@login_required
@student_required
def my_complaints(request):
    complaints = Complaint.objects.filter(submitted_by=request.user)
    
    # Sorting & Filters
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    priority_filter = request.GET.get('priority', '')
    
    if status_filter:
        complaints = complaints.filter(status=status_filter)
    if category_filter:
        complaints = complaints.filter(category_id=category_filter)
    if priority_filter:
        complaints = complaints.filter(priority=priority_filter)
        
    complaints = complaints.order_by('-created_at')
    
    categories = ComplaintCategory.objects.all()
    
    context = {
        'complaints': complaints,
        'categories': categories,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'priority_filter': priority_filter,
    }
    return render(request, 'complaint_list.html', context)


# 11. Manage Complaints (Admin View)
@login_required
@admin_required
def manage_complaints(request):
    complaints = Complaint.objects.all()
    
    # Search query
    search_query = request.GET.get('search', '')
    if search_query:
        complaints = complaints.filter(
            Q(complaint_id__icontains=search_query) |
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(location__icontains=search_query)
        )
        
    # Filters
    status_filter = request.GET.get('status', '')
    category_filter = request.GET.get('category', '')
    priority_filter = request.GET.get('priority', '')
    dept_filter = request.GET.get('department', '')
    
    if status_filter:
        complaints = complaints.filter(status=status_filter)
    if category_filter:
        complaints = complaints.filter(category_id=category_filter)
    if priority_filter:
        complaints = complaints.filter(priority=priority_filter)
    if dept_filter:
        complaints = complaints.filter(assigned_department_id=dept_filter)
        
    complaints = complaints.order_by('-created_at')
    
    categories = ComplaintCategory.objects.all()
    departments = Department.objects.all()
    
    context = {
        'complaints': complaints,
        'categories': categories,
        'departments': departments,
        'search_query': search_query,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'priority_filter': priority_filter,
        'dept_filter': dept_filter,
    }
    return render(request, 'complaint_list.html', context)


# 12. Delete Complaint (Admin Only)
@login_required
@admin_required
def delete_complaint(request, complaint_id):
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    if request.method == 'POST':
        # Clean up image evidence and resolution files if they exist
        if complaint.image:
            complaint.image.delete(save=False)
        if complaint.resolution_proof:
            complaint.resolution_proof.delete(save=False)
        
        cid = complaint.complaint_id
        complaint.delete()
        messages.success(request, f"Complaint {cid} deleted successfully.")
        return redirect('manage_complaints')
    return render(request, 'complaint_delete_confirm.html', {'complaint': complaint})


# 13. Notifications Listing
@login_required
def notifications_list(request):
    notifications = Notification.objects.filter(user=request.user)
    
    context = {
        'notifications': notifications,
    }
    return render(request, 'notifications.html', context)


# 14. Mark Notification Read API
@login_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(Notification, id=notification_id, user=request.user)
    notification.is_read = True
    notification.save()
    
    # Redirect back to referring page or notifications list
    return redirect(request.META.get('HTTP_REFERER', 'notifications_list'))


@login_required
def mark_all_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    messages.success(request, "All notifications marked as read.")
    return redirect('notifications_list')


# 15. Manage Departments (Admin View)
@login_required
@admin_required
def manage_departments(request):
    departments = Department.objects.annotate(
        member_count=Count('members'),
        complaint_count=Count('assigned_complaints')
    ).order_by('name')
    
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "New department created successfully.")
            return redirect('manage_departments')
        else:
            messages.error(request, "Failed to create department. Please check details.")
    else:
        form = DepartmentForm()
        
    return render(request, 'manage_departments.html', {'departments': departments, 'form': form})


# 16. Manage Users (Admin View)
@login_required
@admin_required
def manage_users(request):
    profiles = Profile.objects.select_related('user', 'department').order_by('role', 'user__username')
    
    # Search and Filter
    search_query = request.GET.get('search', '')
    role_filter = request.GET.get('role', '')
    
    if search_query:
        profiles = profiles.filter(
            Q(user__username__icontains=search_query) |
            Q(user__first_name__icontains=search_query) |
            Q(user__last_name__icontains=search_query) |
            Q(student_id__icontains=search_query) |
            Q(staff_id__icontains=search_query)
        )
    if role_filter:
        profiles = profiles.filter(role=role_filter)
        
    # Department Form and User/Staff addition Form
    if request.method == 'POST' and 'add_staff' in request.POST:
        form = StaffCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Staff/Admin registered successfully.")
            return redirect('manage_users')
        else:
            messages.error(request, "Failed to add user. Ensure username is unique and passwords match.")
    else:
        form = StaffCreationForm()
        
    context = {
        'profiles': profiles,
        'form': form,
        'search_query': search_query,
        'role_filter': role_filter,
        'departments': Department.objects.all(),
    }
    return render(request, 'manage_users.html', context)


# Toggle user active status
@login_required
@admin_required
def toggle_user_status(request, user_id):
    target_user = get_object_or_404(User, id=user_id)
    if target_user == request.user:
        messages.error(request, "You cannot deactivate your own admin account.")
    else:
        target_user.is_active = not target_user.is_active
        target_user.save()
        status_str = "activated" if target_user.is_active else "deactivated"
        messages.success(request, f"User {target_user.username} has been {status_str}.")
    return redirect('manage_users')


# 17. Analytics and Reports (Admin View)
@login_required
@admin_required
def analytics_view(request):
    # Category chart data
    cat_data = ComplaintCategory.objects.annotate(
        count=Count('complaints')
    ).values('name', 'count')
    
    # Department chart data
    dept_data = Department.objects.annotate(
        count=Count('assigned_complaints')
    ).values('name', 'count')
    
    # Priority chart data
    priority_data = Complaint.objects.values('priority').annotate(count=Count('id'))
    
    # Status chart data
    status_data = Complaint.objects.values('status').annotate(count=Count('id'))
    
    context = {
        'cat_data': list(cat_data),
        'dept_data': list(dept_data),
        'priority_data': list(priority_data),
        'status_data': list(status_data),
    }
    return render(request, 'analytics.html', context)


# 18. Export Complaints to CSV File (Admin View)
@login_required
@admin_required
def export_complaints_csv(request):
    # Fetch complaints with filters applied (if any)
    complaints = Complaint.objects.all().order_by('-created_at')
    
    status_filter = request.GET.get('status', '')
    priority_filter = request.GET.get('priority', '')
    if status_filter:
        complaints = complaints.filter(status=status_filter)
    if priority_filter:
        complaints = complaints.filter(priority=priority_filter)
        
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="CampusCare_Complaints_{datetime.date.today()}.csv"'
    
    writer = csv.writer(response)
    # Header Row
    writer.writerow([
        'Complaint ID', 'Title', 'Description', 'Category', 'Location', 
        'Priority', 'Submitted By', 'Anonymous', 'Assigned Dept', 
        'Assigned Staff', 'Status', 'Created Date', 'Updated Date', 'Resolution Details'
    ])
    
    for c in complaints:
        student = c.submitted_by.username if c.submitted_by else 'Unknown'
        if c.is_anonymous:
            student = 'Anonymous'
            
        dept = c.assigned_department.name if c.assigned_department else 'Unassigned'
        staff = c.assigned_staff.get_full_name() if c.assigned_staff else 'Unassigned'
        
        writer.writerow([
            c.complaint_id,
            c.title,
            c.description,
            c.category.name,
            c.location,
            c.get_priority_display(),
            student,
            'Yes' if c.is_anonymous else 'No',
            dept,
            staff,
            c.get_status_display(),
            c.created_at.strftime('%Y-%m-%d %H:%M:%S'),
            c.updated_at.strftime('%Y-%m-%d %H:%M:%S'),
            c.resolution_details or ''
        ])
        
    return response
