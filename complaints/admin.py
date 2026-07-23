from django.contrib import admin
from .models import Department, Profile, ComplaintCategory, Complaint, ComplaintStatusHistory, Notification, Feedback

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'created_at')
    search_fields = ('name', 'code')

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'student_id', 'staff_id', 'department')
    list_filter = ('role', 'department')
    search_fields = ('user__username', 'student_id', 'staff_id')

@admin.register(ComplaintCategory)
class ComplaintCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'icon_class', 'created_at')
    search_fields = ('name',)

@admin.register(Complaint)
class ComplaintAdmin(admin.ModelAdmin):
    list_display = ('complaint_id', 'title', 'category', 'priority', 'status', 'submitted_by', 'assigned_department', 'created_at')
    list_filter = ('status', 'priority', 'category', 'assigned_department')
    search_fields = ('complaint_id', 'title', 'description', 'location')
    readonly_fields = ('complaint_id', 'created_at', 'updated_at')

@admin.register(ComplaintStatusHistory)
class ComplaintStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'status', 'updated_by', 'updated_at')
    list_filter = ('status', 'updated_at')
    search_fields = ('complaint__complaint_id', 'comments')

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'complaint', 'message', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('user__username', 'message')

@admin.register(Feedback)
class FeedbackAdmin(admin.ModelAdmin):
    list_display = ('complaint', 'rating', 'comments', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('complaint__complaint_id', 'comments')
