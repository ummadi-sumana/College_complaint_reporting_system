import os
import django
import datetime

# Configure django environment settings
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'campuscare_project.settings')
django.setup()

from django.contrib.auth.models import User
from complaints.models import Department, Profile, ComplaintCategory, Complaint, ComplaintStatusHistory, Feedback

def populate():
    print("Starting database population...")

    # 1. Create Departments
    departments = [
        {"name": "Facilities & Maintenance", "code": "MAINTENANCE"},
        {"name": "IT & Campus Net Infrastructure", "code": "IT_SUPPORT"},
        {"name": "Hostel Administration Office", "code": "HOSTEL_OFFICE"},
        {"name": "Campus Security & Safety", "code": "SECURITY"},
        {"name": "Library Services", "code": "LIBRARY"},
        {"name": "Academic Support Wing", "code": "ACADEMIC"},
    ]

    dept_objs = {}
    for d in departments:
        obj, created = Department.objects.get_or_create(name=d["name"], code=d["code"])
        dept_objs[d["code"]] = obj
        if created:
            print(f"Created Department: {obj.name}")

    # 2. Create Complaint Categories
    categories = [
        {"name": "Classroom", "icon_class": "fa-chalkboard-user"},
        {"name": "Hostel", "icon_class": "fa-hotel"},
        {"name": "Laboratory", "icon_class": "fa-flask"},
        {"name": "Library", "icon_class": "fa-book-open"},
        {"name": "Wi-Fi and Internet", "icon_class": "fa-wifi"},
        {"name": "Electricity", "icon_class": "fa-bolt"},
        {"name": "Water and Plumbing", "icon_class": "fa-faucet"},
        {"name": "Cleanliness and Garbage", "icon_class": "fa-trash"},
        {"name": "Canteen", "icon_class": "fa-utensils"},
        {"name": "Transportation", "icon_class": "fa-bus"},
        {"name": "Security", "icon_class": "fa-shield-halved"},
        {"name": "Other", "icon_class": "fa-circle-question"},
    ]

    cat_objs = {}
    for c in categories:
        obj, created = ComplaintCategory.objects.get_or_create(name=c["name"], icon_class=c["icon_class"])
        cat_objs[c["name"]] = obj
        if created:
            print(f"Created Category: {obj.name}")

    # 3. Create Users
    # Admin User
    admin_user, created = User.objects.get_or_create(username="admin", email="admin@campuscare.edu")
    if created:
        admin_user.set_password("password123")
        admin_user.first_name = "Chief"
        admin_user.last_name = "Admin"
        admin_user.save()
        profile = admin_user.profile
        profile.role = "ADMIN"
        profile.staff_id = "ADM-0001"
        profile.save()
        print("Created Admin user: 'admin' (password: password123)")

    # Staff User
    staff_user, created = User.objects.get_or_create(username="staff", email="staff@campuscare.edu")
    if created:
        staff_user.set_password("password123")
        staff_user.first_name = "John"
        staff_user.last_name = "Wrench"
        staff_user.save()
        profile = staff_user.profile
        profile.role = "STAFF"
        profile.staff_id = "STF-0010"
        profile.department = dept_objs["MAINTENANCE"]
        profile.save()
        print("Created Staff user: 'staff' (password: password123)")

    # Student User
    student_user, created = User.objects.get_or_create(username="student", email="student@campuscare.edu")
    if created:
        student_user.set_password("password123")
        student_user.first_name = "Jane"
        student_user.last_name = "Doe"
        student_user.save()
        profile = student_user.profile
        profile.role = "STUDENT"
        profile.student_id = "STU-1209"
        profile.save()
        print("Created Student user: 'student' (password: password123)")

    # 4. Create Seed Complaints
    complaints = [
        {
            "title": "Broken Ceiling Fan in Room 302",
            "description": "The center ceiling fan in classroom Block A, Room 302 makes a grinding sound and operates at an extremely low speed even at regulator setting 5.",
            "category": cat_objs["Electricity"],
            "location": "Block A, Room 302",
            "priority": "MEDIUM",
            "status": "PENDING",
            "submitted_by": student_user,
            "is_anonymous": False,
        },
        {
            "title": "Water leaking from Hostel Block B washroom",
            "description": "A pipe underneath the sink in the ground floor common washroom is cracked and water is constantly leaking, creating a slippery hazard.",
            "category": cat_objs["Water and Plumbing"],
            "location": "Hostel Block B, Ground Floor",
            "priority": "HIGH",
            "status": "ASSIGNED",
            "assigned_department": dept_objs["MAINTENANCE"],
            "submitted_by": student_user,
            "is_anonymous": False,
        },
        {
            "title": "Library 2nd Floor Wi-Fi disconnects frequently",
            "description": "The Campus Wi-Fi SSID disconnects every 2-3 minutes when sitting in the central study area on the library's second floor.",
            "category": cat_objs["Wi-Fi and Internet"],
            "location": "Library 2nd Floor Reading Room",
            "priority": "LOW",
            "status": "IN_PROGRESS",
            "assigned_department": dept_objs["IT_SUPPORT"],
            "submitted_by": student_user,
            "is_anonymous": True,
        },
        {
            "title": "Burned out projector lamp in physics lab",
            "description": "The overhead multimedia projector lamp has burned out. Lab instructors cannot show experiments to the students.",
            "category": cat_objs["Laboratory"],
            "location": "Newton Physics Lab, Main Building",
            "priority": "HIGH",
            "status": "RESOLVED",
            "assigned_department": dept_objs["MAINTENANCE"],
            "assigned_staff": staff_user,
            "submitted_by": student_user,
            "is_anonymous": False,
            "resolution_details": "Replaced the damaged projector lamp with a new spare unit from inventory. Verified project displays are functional.",
        },
        {
            "title": "Broken bench desk in Auditorium",
            "description": "Row F Seat 4 bench has detached rivets, making it loose and unsafe to sit on during guest lectures.",
            "category": cat_objs["Classroom"],
            "location": "Main Campus Auditorium",
            "priority": "LOW",
            "status": "CLOSED",
            "assigned_department": dept_objs["MAINTENANCE"],
            "assigned_staff": staff_user,
            "submitted_by": student_user,
            "is_anonymous": False,
            "resolution_details": "Welded the loose rivets back to the support frame. The auditorium seat is now fully stable.",
            "rating": 5,
            "feedback_comments": "Prompt resolution, thank you!",
        },
        {
            "title": "EMERGENCY: Exposed electrical wire near hostel entrance",
            "description": "There is a cut/exposed electrical cable hanging near the main entrance door frame of Hostel Block A. Sparking was observed during rain.",
            "category": cat_objs["Electricity"],
            "location": "Hostel Block A Front Entrance",
            "priority": "EMERGENCY",
            "status": "PENDING",
            "submitted_by": student_user,
            "is_anonymous": False,
        }
    ]

    for comp in complaints:
        # Check if already created
        if Complaint.objects.filter(title=comp["title"]).exists():
            continue
            
        c_obj = Complaint.objects.create(
            title=comp["title"],
            description=comp["description"],
            category=comp["category"],
            location=comp["location"],
            priority=comp["priority"],
            status=comp["status"],
            submitted_by=comp["submitted_by"],
            is_anonymous=comp["is_anonymous"]
        )
        
        # Set optional assignments/resolutions
        if "assigned_department" in comp:
            c_obj.assigned_department = comp["assigned_department"]
        if "assigned_staff" in comp:
            c_obj.assigned_staff = comp["assigned_staff"]
        if "resolution_details" in comp:
            c_obj.resolution_details = comp["resolution_details"]
        c_obj.save()
        
        # Create History Logs
        ComplaintStatusHistory.objects.create(
            complaint=c_obj,
            status="PENDING",
            updated_by=student_user,
            comments="Ticket reported."
        )
        
        if c_obj.status != "PENDING":
            log_status = c_obj.status
            if log_status == "CLOSED":
                log_status = "RESOLVED"
            
            # Log assigned/in-progress status
            ComplaintStatusHistory.objects.create(
                complaint=c_obj,
                status=log_status,
                updated_by=admin_user,
                comments=f"Routed and assigned to support teams."
            )
            
            if c_obj.status in ["RESOLVED", "CLOSED"]:
                ComplaintStatusHistory.objects.create(
                    complaint=c_obj,
                    status="RESOLVED",
                    updated_by=staff_user,
                    comments=f"Fixed: {c_obj.resolution_details}"
                )
                
            if c_obj.status == "CLOSED" and "rating" in comp:
                Feedback.objects.create(
                    complaint=c_obj,
                    rating=comp["rating"],
                    comments=comp["feedback_comments"]
                )
                ComplaintStatusHistory.objects.create(
                    complaint=c_obj,
                    status="CLOSED",
                    updated_by=student_user,
                    comments=f"Closed with {comp['rating']}-star review rating."
                )

        print(f"Created Complaint Ticket: {c_obj.complaint_id} - {c_obj.title}")

    print("Database seeding completed successfully!")

if __name__ == '__main__':
    populate()
