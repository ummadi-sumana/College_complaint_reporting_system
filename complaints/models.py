import datetime
from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver

class Department(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Profile(models.Model):
    ROLE_CHOICES = (
        ('STUDENT', 'Student'),
        ('STAFF', 'Staff'),
        ('ADMIN', 'Admin'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='STUDENT')
    mobile = models.CharField(max_length=15, blank=True, null=True)
    student_id = models.CharField(max_length=50, blank=True, null=True, verbose_name="Student ID")
    staff_id = models.CharField(max_length=50, blank=True, null=True, verbose_name="Staff ID")
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, blank=True, null=True, related_name='members')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)
    try:
        instance.profile.save()
    except Profile.DoesNotExist:
        Profile.objects.create(user=instance)

class ComplaintCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    icon_class = models.CharField(max_length=50, default='fa-circle')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Complaint Categories"

    def __str__(self):
        return self.name

class Complaint(models.Model):
    STATUS_CHOICES = (
        ('PENDING', 'Pending'),
        ('ASSIGNED', 'Assigned'),
        ('IN_PROGRESS', 'In Progress'),
        ('RESOLVED', 'Resolved'),
        ('CLOSED', 'Closed'),
    )
    PRIORITY_CHOICES = (
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('EMERGENCY', 'Emergency'),
    )
    complaint_id = models.CharField(max_length=30, unique=True, editable=False)
    title = models.CharField(max_length=200)
    description = models.TextField()
    category = models.ForeignKey(ComplaintCategory, on_delete=models.PROTECT, related_name='complaints')
    location = models.CharField(max_length=200)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='MEDIUM')
    image = models.ImageField(upload_to='complaints/evidence/', blank=True, null=True)
    submitted_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name='submitted_complaints')
    is_anonymous = models.BooleanField(default=False)
    assigned_department = models.ForeignKey(Department, on_delete=models.SET_NULL, blank=True, null=True, related_name='assigned_complaints')
    assigned_staff = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, limit_choices_to={'profile__role': 'STAFF'}, related_name='staff_complaints')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    resolution_details = models.TextField(blank=True, null=True)
    resolution_proof = models.ImageField(upload_to='complaints/resolutions/', blank=True, null=True)

    def save(self, *args, **kwargs):
        if not self.complaint_id:
            today_str = datetime.date.today().strftime("%Y%m%d")
            count = Complaint.objects.filter(complaint_id__startswith=f"CC-{today_str}-").count() + 1
            unique_id = f"CC-{today_str}-{count:04d}"
            while Complaint.objects.filter(complaint_id=unique_id).exists():
                count += 1
                unique_id = f"CC-{today_str}-{count:04d}"
            self.complaint_id = unique_id
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.complaint_id} - {self.title}"

class ComplaintStatusHistory(models.Model):
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='status_history')
    status = models.CharField(max_length=20, choices=Complaint.STATUS_CHOICES)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True)
    updated_at = models.DateTimeField(auto_now_add=True)
    comments = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name_plural = "Complaint Status Histories"
        ordering = ['-updated_at']

    def __str__(self):
        return f"{self.complaint.complaint_id} changed to {self.status} at {self.updated_at}"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    complaint = models.ForeignKey(Complaint, on_delete=models.CASCADE, related_name='notifications')
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Notification for {self.user.username} - Read: {self.is_read}"

class Feedback(models.Model):
    complaint = models.OneToOneField(Complaint, on_delete=models.CASCADE, related_name='feedback')
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 6)])
    comments = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Feedback for {self.complaint.complaint_id} - Rating: {self.rating}"
