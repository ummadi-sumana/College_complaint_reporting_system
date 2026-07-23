from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from complaints.models import Department, ComplaintCategory, Complaint, Profile, Notification, Feedback

class CampusCareTests(TestCase):
    def setUp(self):
        self.client = Client()
        
        # 1. Setup departments & categories
        self.dept = Department.objects.create(name="Maintenance", code="MAINTENANCE")
        self.cat = ComplaintCategory.objects.create(name="Electricity", icon_class="fa-bolt")
        
        # 2. Setup user accounts
        self.student_user = User.objects.create_user(username="teststudent", email="student@test.com", password="password")
        self.student_user.profile.role = 'STUDENT'
        self.student_user.profile.student_id = "STU123"
        self.student_user.profile.save()
        
        self.staff_user = User.objects.create_user(username="teststaff", email="staff@test.com", password="password")
        self.staff_user.profile.role = 'STAFF'
        self.staff_user.profile.department = self.dept
        self.staff_user.profile.save()
        
        self.admin_user = User.objects.create_user(username="testadmin", email="admin@test.com", password="password")
        self.admin_user.profile.role = 'ADMIN'
        self.admin_user.profile.save()

    def test_student_profile_created_automatically(self):
        """Verify that a UserProfile is automatically created when a User is created."""
        new_user = User.objects.create_user(username="autouser", password="password")
        self.assertIsNotNone(new_user.profile)
        self.assertEqual(new_user.profile.role, 'STUDENT')  # default role

    def test_complaint_id_auto_generation(self):
        """Verify that complaint ticket IDs generate in the CC-YYYYMMDD-XXXX format."""
        complaint = Complaint.objects.create(
            title="Broken Lightbulb",
            description="The classroom light is flickering.",
            category=self.cat,
            location="Room 201",
            priority="LOW",
            submitted_by=self.student_user
        )
        self.assertTrue(complaint.complaint_id.startswith("CC-"))
        self.assertEqual(len(complaint.complaint_id.split("-")), 3)

    def test_role_based_access_control(self):
        """Verify dashboard access restrictions for students vs staff vs admins."""
        # 1. Student Dashboard access
        self.client.login(username="teststudent", password="password")
        response = self.client.get(reverse('dashboard_student'))
        self.assertEqual(response.status_code, 200)
        
        # Student trying to access Admin dashboard -> should redirect
        response = self.client.get(reverse('dashboard_admin'))
        self.assertEqual(response.status_code, 302)
        
        # 2. Staff Dashboard access
        self.client.login(username="teststaff", password="password")
        response = self.client.get(reverse('dashboard_staff'))
        self.assertEqual(response.status_code, 200)
        
        # Staff trying to access Admin user management -> redirect
        response = self.client.get(reverse('manage_users'))
        self.assertEqual(response.status_code, 302)
        
        # 3. Admin Dashboard access
        self.client.login(username="testadmin", password="password")
        response = self.client.get(reverse('dashboard_admin'))
        self.assertEqual(response.status_code, 200)

    def test_complaint_submission(self):
        """Verify that students can successfully submit a complaint."""
        self.client.login(username="teststudent", password="password")
        url = reverse('submit_complaint')
        data = {
            'title': 'Leaking Tap',
            'description': 'Water is leaking from the second floor sink.',
            'category': self.cat.id,
            'location': 'Hostel Block C',
            'priority': 'MEDIUM',
            'is_anonymous': False
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302) # Redirects to my_complaints
        self.assertEqual(Complaint.objects.filter(title='Leaking Tap').count(), 1)
        
        # Check that notification was generated
        complaint = Complaint.objects.get(title='Leaking Tap')
        self.assertEqual(Notification.objects.filter(user=self.student_user, complaint=complaint).count(), 1)
