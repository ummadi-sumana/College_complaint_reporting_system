from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.landing, name='landing'),
    path('register/', views.register_student, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='landing'), name='logout'),
    path('dashboard/redirect/', views.dashboard_redirect, name='dashboard_redirect'),
    
    # Dashboards
    path('dashboard/student/', views.dashboard_student, name='dashboard_student'),
    path('dashboard/staff/', views.dashboard_staff, name='dashboard_staff'),
    path('dashboard/admin/', views.dashboard_admin, name='dashboard_admin'),
    
    # Complaints
    path('complaint/submit/', views.submit_complaint, name='submit_complaint'),
    path('complaint/detail/<str:complaint_id>/', views.complaint_detail, name='complaint_detail'),
    path('complaint/reopen/<str:complaint_id>/', views.reopen_complaint, name='reopen_complaint'),
    path('complaints/my/', views.my_complaints, name='my_complaints'),
    path('complaints/manage/', views.manage_complaints, name='manage_complaints'),
    path('complaint/delete/<str:complaint_id>/', views.delete_complaint, name='delete_complaint'),
    path('complaints/export/', views.export_complaints_csv, name='export_complaints_csv'),
    
    # Admin portals
    path('admin/users/', views.manage_users, name='manage_users'),
    path('admin/users/toggle/<int:user_id>/', views.toggle_user_status, name='toggle_user_status'),
    path('admin/departments/', views.manage_departments, name='manage_departments'),
    path('admin/analytics/', views.analytics_view, name='analytics_view'),
    
    # Notifications
    path('notifications/', views.notifications_list, name='notifications_list'),
    path('notifications/read/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
]
