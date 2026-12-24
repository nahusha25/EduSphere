from datetime import date, timedelta

import frappe
from frappe.utils.password import update_password


def _delete_all(doctype: str):
    """Cancel submitted docs if needed and delete all records of a DocType."""
    if not frappe.db.exists("DocType", doctype):
        return
    meta = frappe.get_meta(doctype)
    rows = frappe.get_all(doctype, fields=["name"] + (["docstatus"] if meta.is_submittable else []))
    for r in rows:
        try:
            if meta.is_submittable and r.get("docstatus") == 1:
                doc = frappe.get_doc(doctype, r.name)
                doc.flags.ignore_permissions = True
                doc.cancel()
            frappe.delete_doc(doctype, r.name, force=1, ignore_permissions=True)
        except Exception:
            frappe.db.sql(f"DELETE FROM `tab{doctype}` WHERE name=%s", (r.name,))


def purge_demo_data():
    """Wipe all previously seeded demo Education records without breaking core/ERPNext master setup."""
    # Delete seeded Campus Notices (Note)
    for note_name in frappe.get_all(
        "Note",
        filters={"content": ["like", "%<!-- EDU-NOTICE:%"]},
        pluck="name",
    ):
        frappe.delete_doc("Note", note_name, force=1, ignore_permissions=True)

    # Cancel & delete Payment Entries linked to Sales Invoices
    for pe_name in frappe.get_all("Payment Entry", pluck="name"):
        doc = frappe.get_doc("Payment Entry", pe_name)
        if doc.docstatus == 1:
            doc.flags.ignore_permissions = True
            doc.cancel()
        frappe.delete_doc("Payment Entry", pe_name, force=1, ignore_permissions=True)

    # Cancel & delete Sales Invoices linked to students/fees
    for si_name in frappe.get_all("Sales Invoice", pluck="name"):
        doc = frappe.get_doc("Sales Invoice", si_name)
        if doc.docstatus == 1:
            doc.flags.ignore_permissions = True
            doc.cancel()
        frappe.delete_doc("Sales Invoice", si_name, force=1, ignore_permissions=True)

    for dt in [
        "Payment Record",
        "Fees",
        "Fee Schedule",
        "Fee Structure",
        "Fee Category",
        "Assessment Result",
        "Assessment Plan",
        "Assessment Criteria",
        "Grading Scale",
        "Student Leave Application",
        "Student Attendance",
        "Student Log",
        "Course Schedule",
        "Student Group",
        "Student Batch Name",
        "Program Enrollment",
        "Course Enrollment",
        "Quiz Activity",
        "Topic",
        "Article",
        "Quiz",
        "Question",
        "Student Applicant",
        "Student Admission",
        "Guardian",
        "Instructor",
        "Student",
        "Course",
        "Program",
        "Classroom",
        "Academic Term",
        "Academic Year",
    ]:
        _delete_all(dt)

    # Remove old @demo.edu users cleanly
    for u in frappe.get_all("User", filters={"email": ["like", "%@demo.edu"]}, pluck="name"):
        frappe.delete_doc("User", u, force=1, ignore_permissions=True)

    # Clear any cached portal tokens in Redis
    frappe.db.commit()


def _ensure_user(email: str, first_name: str, last_name: str, roles: list[str], is_portal_only: bool):
    if not frappe.db.exists("User", email):
        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "enabled": 1,
                "send_welcome_email": 0,
                "user_type": "Website User" if is_portal_only else "System User",
            }
        )
        for r in roles:
            if frappe.db.exists("Role", r):
                user.append("roles", {"role": r})
        user.insert(ignore_permissions=True)
    else:
        user = frappe.get_doc("User", email)
        user.user_type = "Website User" if is_portal_only else "System User"
        user.set("roles", [{"role": r} for r in roles if frappe.db.exists("Role", r)])
        user.save(ignore_permissions=True)
    update_password(email, "Demo@1234")
    return email


def _ensure_company_and_inr():
    """Ensure Demo University company, INR currency, and ERPNext accounts exist."""
    if frappe.db.exists("Currency", "INR"):
        frappe.db.set_value("Currency", "INR", "enabled", 1)

    if not frappe.get_all("Company"):
        from erpnext.setup.setup_wizard.setup_wizard import setup_complete

        setup_complete(
            frappe._dict(
                {
                    "company_name": "Demo University",
                    "company_abbr": "DU",
                    "currency": "INR",
                    "country": "India",
                    "fy_start_date": "2026-01-01",
                    "fy_end_date": "2026-12-31",
                    "language": "english",
                    "full_name": "Administrator",
                    "email": "admin@demo.edu",
                }
            )
        )

    company = frappe.get_all("Company", pluck="name")[0]
    abbr = frappe.db.get_value("Company", company, "abbr")

    if not frappe.db.exists("Holiday List", "2026-27 Holidays"):
        frappe.get_doc(
            {
                "doctype": "Holiday List",
                "holiday_list_name": "2026-27 Holidays",
                "from_date": "2026-01-01",
                "to_date": "2027-12-31",
            }
        ).insert(ignore_permissions=True)

    frappe.db.set_value(
        "Company",
        company,
        {
            "default_currency": "INR",
            "default_holiday_list": "2026-27 Holidays",
            "default_income_account": f"Service - {abbr}",
            "round_off_account": f"Round Off - {abbr}",
            "round_off_cost_center": f"Main - {abbr}",
        },
    )
    frappe.db.set_single_value("Global Defaults", "default_currency", "INR")
    frappe.db.sql(
        "UPDATE `tabAccount` SET account_currency='INR' WHERE company=%s AND account_currency='USD'",
        (company,),
    )
    frappe.db.sql(
        "UPDATE `tabCustomer` SET default_currency='INR' WHERE default_currency='USD'"
    )

    if not frappe.db.exists("Price List", "Standard Selling"):
        frappe.get_doc(
            {
                "doctype": "Price List",
                "price_list_name": "Standard Selling",
                "currency": "INR",
                "selling": 1,
                "enabled": 1,
            }
        ).insert(ignore_permissions=True)
    else:
        frappe.db.set_value("Price List", "Standard Selling", "currency", "INR")

    selling_settings = frappe.get_single("Selling Settings")
    selling_settings.selling_price_list = "Standard Selling"
    selling_settings.save(ignore_permissions=True)

    stock_settings = frappe.get_single("Stock Settings")
    if not stock_settings.stock_uom:
        stock_settings.stock_uom = "Nos"
        stock_settings.save(ignore_permissions=True)

    return company, abbr


def reset_and_seed_demo():
    """Wipe legacy demo records and seed the complete Phase 1 Demo University (2026-27) dataset."""
    frappe.set_user("Administrator")
    purge_demo_data()

    company, abbr = _ensure_company_and_inr()

    # Ensure Student and Instructor roles are portal-only (Website Users, no Desk)
    for role_name in ("Student", "Instructor"):
        if frappe.db.exists("Role", role_name):
            frappe.db.set_value("Role", role_name, "desk_access", 0)

    # Admin user
    _ensure_user(
        "admin@demo.edu",
        "Campus",
        "Administrator",
        ["System Manager", "Academics User", "Education Manager", "Accounts Manager", "HR Manager"],
        is_portal_only=False,
    )

    # Departments
    root_dept = frappe.db.get_value("Department", {"department_name": "All Departments"}, "name")
    if not root_dept:
        root_dept = frappe.get_doc(
            {
                "doctype": "Department",
                "department_name": "All Departments",
                "company": company,
                "is_group": 1,
            }
        ).insert(ignore_permissions=True).name

    dept_map = {}
    for d_name in ("Computer Applications", "Business Administration"):
        existing = frappe.db.get_value("Department", {"department_name": d_name, "company": company}, "name")
        if not existing:
            existing = frappe.get_doc(
                {
                    "doctype": "Department",
                    "department_name": d_name,
                    "company": company,
                    "parent_department": root_dept,
                }
            ).insert(ignore_permissions=True).name
        dept_map[d_name] = existing

    # 1. Academic Year & Term
    # Classes and exams are seeded around today, so the term must always cover the coming weeks
    term_end = max(date(2026, 12, 20), date.today() + timedelta(weeks=6))
    next_term_start = term_end + timedelta(weeks=3)
    next_term_end = next_term_start + timedelta(days=135)
    ay_name = "2026-27"
    frappe.get_doc(
        {
            "doctype": "Academic Year",
            "academic_year_name": ay_name,
            "year_start_date": "2026-08-01",
            "year_end_date": max(date(2027, 5, 31), next_term_end).isoformat(),
        }
    ).insert(ignore_permissions=True)

    term_doc = frappe.get_doc(
        {
            "doctype": "Academic Term",
            "academic_year": ay_name,
            "term_name": "Fall 2026",
            "term_start_date": "2026-08-01",
            "term_end_date": term_end.isoformat(),
        }
    ).insert(ignore_permissions=True)
    term_name = term_doc.name

    # Upcoming term for Admin Batch Term Promotion demos
    frappe.get_doc(
        {
            "doctype": "Academic Term",
            "academic_year": ay_name,
            "term_name": "Spring 2027",
            "term_start_date": next_term_start.isoformat(),
            "term_end_date": next_term_end.isoformat(),
        }
    ).insert(ignore_permissions=True)

    edu_settings = frappe.get_single("Education Settings")
    edu_settings.current_academic_year = ay_name
    edu_settings.current_academic_term = term_name
    edu_settings.school_college_name_abbreviation = "Demo University"
    edu_settings.save(ignore_permissions=True)

    # 1b. Student Batch Names
    for b_name in ("2026-A", "2026-B"):
        if not frappe.db.exists("Student Batch Name", b_name):
            frappe.get_doc({"doctype": "Student Batch Name", "batch_name": b_name}).insert(
                ignore_permissions=True
            )

    # 2. Rooms (5, capacity 30)
    room_by_name = {}
    for r_name in ("BCA-101", "BCA-102", "BBA-201", "BBA-202", "CS-LAB-1"):
        r_doc = frappe.get_doc(
            {
                "doctype": "Classroom",
                "room_name": r_name,
                "room_number": r_name,
                "seating_capacity": 30,
            }
        ).insert(ignore_permissions=True)
        room_by_name[r_name] = r_doc.name

    # 3. Instructors (6)
    instructors_spec = [
        ("teacher1@demo.edu", "Prof. Rajesh", "Kulkarni", "Computer Applications"),
        ("teacher2@demo.edu", "Prof. Sneha", "Nair", "Computer Applications"),
        ("teacher3@demo.edu", "Prof. Arjun", "Mehta", "Computer Applications"),
        ("teacher4@demo.edu", "Prof. Meera", "Iyer", "Business Administration"),
        ("teacher5@demo.edu", "Prof. Vikram", "Desai", "Business Administration"),
        ("teacher6@demo.edu", "Prof. Kavita", "Rao", "Business Administration"),
    ]
    instructor_by_key = {}
    for email, fn, ln, dept in instructors_spec:
        _ensure_user(email, fn, ln, ["Instructor"], is_portal_only=True)
        full_name = f"{fn} {ln}"
        inst = frappe.get_doc(
            {
                "doctype": "Instructor",
                "instructor_name": full_name,
                "department": dept_map[dept],
            }
        ).insert(ignore_permissions=True)
        instructor_by_key[full_name] = inst.name

    # 4. Courses (10) + Native Topics (Course Topic)
    courses_spec = [
        ("BCA-101 Data Structures & Algorithms", "DSA", "Computer Applications", "Prof. Rajesh Kulkarni", ["Arrays & Linked Lists", "Trees & Graphs", "Sorting & Searching"]),
        ("BCA-102 Database Management Systems", "DBMS", "Computer Applications", "Prof. Rajesh Kulkarni", ["ER Modeling & Normalization", "SQL Queries & Joins", "Transactions & Indexing"]),
        ("BCA-103 Operating Systems", "OS", "Computer Applications", "Prof. Sneha Nair", ["Process Scheduling", "Memory Management & Paging", "File Systems"]),
        ("BCA-104 Web Development", "Web Dev", "Computer Applications", "Prof. Sneha Nair", ["HTML5 & Semantic CSS", "Modern JavaScript & DOM", "REST APIs & Vue.js"]),
        ("BCA-105 Python Programming", "Python", "Computer Applications", "Prof. Arjun Mehta", ["Control Flow & Functions", "OOP in Python", "Data Handling & Modules"]),
        ("BBA-101 Financial Accounting", "Fin Acc", "Business Administration", "Prof. Meera Iyer", ["Double-Entry Bookkeeping", "Trial Balance & Ledger", "Financial Statements"]),
        ("BBA-102 Business Economics", "Econ", "Business Administration", "Prof. Meera Iyer", ["Demand & Supply Elasticity", "Market Structures", "Macroeconomic Policy"]),
        ("BBA-103 Marketing Management", "Mktg", "Business Administration", "Prof. Vikram Desai", ["Segmentation & Targeting", "4Ps Marketing Mix", "Digital Brand Strategy"]),
        ("BBA-104 Organizational Behavior", "OB", "Business Administration", "Prof. Vikram Desai", ["Motivation & Leadership", "Group Dynamics", "Organizational Culture"]),
        ("BBA-105 Business Statistics & Analytics", "Stats", "Business Administration", "Prof. Kavita Rao", ["Descriptive Statistics", "Probability Distributions", "Hypothesis Testing"]),
    ]
    course_by_short = {}
    course_instructor = {}
    for c_name, short, dept, inst_name, topic_titles in courses_spec:
        c_doc = frappe.get_doc(
            {
                "doctype": "Course",
                "course_name": c_name,
                "department": dept_map[dept],
            }
        )
        for t_title in topic_titles:
            if not frappe.db.exists("Topic", t_title):
                frappe.get_doc({"doctype": "Topic", "topic_name": t_title}).insert(ignore_permissions=True)
            c_doc.append("topics", {"topic": t_title, "topic_name": t_title})
        c_doc.insert(ignore_permissions=True)
        course_by_short[short] = c_name
        course_instructor[short] = instructor_by_key[inst_name]

    # 5. Programs (2: BCA, BBA)
    programs_spec = [
        ("BCA", "BCA", "Computer Applications", ["DSA", "DBMS", "OS", "Web Dev", "Python"]),
        ("BBA", "BBA", "Business Administration", ["Fin Acc", "Econ", "Mktg", "OB", "Stats"]),
    ]
    for p_name, p_code, dept, short_list in programs_spec:
        prog = frappe.get_doc(
            {
                "doctype": "Program",
                "program_name": p_name,
                "program_code": p_code,
                "department": dept_map[dept],
            }
        )
        for s in short_list:
            prog.append("courses", {"course": course_by_short[s], "required": 1})
        prog.insert(ignore_permissions=True)

    # 6. Students (40: 20 BCA, 20 BBA) + Program Enrollments
    bca_names = [
        ("Aaradhya", "Sharma"), ("Rohan", "Verma"), ("Diya", "Patel"), ("Kabir", "Malhotra"),
        ("Vivaan", "Nair"), ("Anika", "Joshi"), ("Siddharth", "Menon"), ("Ishita", "Chatterjee"),
        ("Pranav", "Kulkarni"), ("Tanvi", "Deshpande"),
        ("Aditya", "Hegde"), ("Zoya", "Khan"), ("Devansh", "Kapoor"), ("Nandini", "Bose"),
        ("Arnav", "Tiwari"), ("Myra", "Saxena"), ("Reyansh", "Bhat"), ("Kiara", "Agarwal"),
        ("Shaurya", "Chauhan"), ("Meera", "Sinha"),
    ]
    bba_names = [
        ("Kavya", "Reddy"), ("Aryan", "Gupta"), ("Sanya", "Mishra"), ("Vihaan", "Jain"),
        ("Riya", "Banerjee"), ("Dhruv", "Chopra"), ("Ananya", "Pillai"), ("Karan", "Sethi"),
        ("Nisha", "Kaur"), ("Yash", "Bhatia"),
        ("Pooja", "Nambiar"), ("Harsh", "Rathore"), ("Shreya", "Gokhale"), ("Manav", "Khanna"),
        ("Aditi", "Sood"), ("Nikhil", "Bansal"), ("Simran", "Gill"), ("Tarun", "Dutta"),
        ("Kritika", "Jha"), ("Omkar", "Shinde"),
    ]

    students_info = []  # list of dicts: {email, id, name, program, section}
    idx_counter = 1
    for prog, names_list, sec_a, sec_b in [
        ("BCA", bca_names, "BCA-2026-A", "BCA-2026-B"),
        ("BBA", bba_names, "BBA-2026-A", "BBA-2026-B"),
    ]:
        for i, (fn, ln) in enumerate(names_list):
            email = f"student{idx_counter}@demo.edu"
            idx_counter += 1
            section = sec_a if i < 10 else sec_b
            _ensure_user(email, fn, ln, ["Student"], is_portal_only=True)
            st = frappe.get_doc(
                {
                    "doctype": "Student",
                    "first_name": fn,
                    "last_name": ln,
                    "student_email_id": email,
                    "user": email,
                    "joining_date": "2026-08-01",
                    "enabled": 1,
                }
            ).insert(ignore_permissions=True)

            pe = frappe.get_doc(
                {
                    "doctype": "Program Enrollment",
                    "student": st.name,
                    "program": prog,
                    "academic_year": ay_name,
                    "academic_term": term_name,
                    "enrollment_date": "2026-08-01",
                }
            )
            short_list = ["DSA", "DBMS", "OS", "Web Dev", "Python"] if prog == "BCA" else ["Fin Acc", "Econ", "Mktg", "OB", "Stats"]
            for s in short_list:
                pe.append("courses", {"course": course_by_short[s]})
            pe.insert(ignore_permissions=True)
            pe.submit()

            students_info.append(
                {
                    "email": email,
                    "id": st.name,
                    "name": f"{fn} {ln}",
                    "program": prog,
                    "section": section,
                }
            )

    # 7. Student Groups (4 sections)
    section_instructors = {
        "BCA-2026-A": [instructor_by_key["Prof. Rajesh Kulkarni"], instructor_by_key["Prof. Sneha Nair"], instructor_by_key["Prof. Arjun Mehta"]],
        "BCA-2026-B": [instructor_by_key["Prof. Rajesh Kulkarni"], instructor_by_key["Prof. Sneha Nair"], instructor_by_key["Prof. Arjun Mehta"]],
        "BBA-2026-A": [instructor_by_key["Prof. Meera Iyer"], instructor_by_key["Prof. Vikram Desai"], instructor_by_key["Prof. Kavita Rao"]],
        "BBA-2026-B": [instructor_by_key["Prof. Meera Iyer"], instructor_by_key["Prof. Vikram Desai"], instructor_by_key["Prof. Kavita Rao"]],
    }
    for sec_name, prog in [
        ("BCA-2026-A", "BCA"),
        ("BCA-2026-B", "BCA"),
        ("BBA-2026-A", "BBA"),
        ("BBA-2026-B", "BBA"),
    ]:
        sg = frappe.get_doc(
            {
                "doctype": "Student Group",
                "student_group_name": sec_name,
                "group_based_on": "Batch",
                "program": prog,
                "batch": "2026-A" if sec_name.endswith("-A") else "2026-B",
                "academic_year": ay_name,
                "academic_term": term_name,
                "max_strength": 30,
            }
        )
        sec_students = [s for s in students_info if s["section"] == sec_name]
        for roll_no, st in enumerate(sec_students, start=1):
            sg.append(
                "students",
                {
                    "student": st["id"],
                    "student_name": st["name"],
                    "group_roll_number": roll_no,
                    "active": 1,
                },
            )
        for inst_id in section_instructors[sec_name]:
            sg.append("instructors", {"instructor": inst_id})
        sg.insert(ignore_permissions=True)

    # 7b. Populate Instructor.instructor_log (Instructor Log child table)
    for c_name, short, dept, inst_name, _topics in courses_spec:
        prog_code = "BCA" if c_name.startswith("BCA") else "BBA"
        inst_doc = frappe.get_doc("Instructor", instructor_by_key[inst_name])
        for sec_suffix in ("2026-A", "2026-B"):
            inst_doc.append(
                "instructor_log",
                {
                    "academic_year": ay_name,
                    "academic_term": term_name,
                    "department": dept_map[dept],
                    "program": prog_code,
                    "course": c_name,
                    "student_group": f"{prog_code}-{sec_suffix}",
                },
            )
        inst_doc.save(ignore_permissions=True)

    # 8. Conflict-Free Full-Week Timetable (80 sessions/week, current week + next week)
    periods = [
        ("09:00:00", "10:00:00"),
        ("10:15:00", "11:15:00"),
        ("11:30:00", "12:30:00"),
        ("13:30:00", "14:30:00"),
    ]
    default_room = {
        "BCA-2026-A": "BCA-101",
        "BCA-2026-B": "BCA-102",
        "BBA-2026-A": "BBA-201",
        "BBA-2026-B": "BBA-202",
    }
    weekly_grid = {
        "BCA-2026-A": [
            [("DSA", None), ("OS", None), ("DBMS", None), ("Python", "CS-LAB-1")],
            [("Web Dev", None), ("DSA", None), ("Python", None), ("DBMS", None)],
            [("OS", None), ("DBMS", "CS-LAB-1"), ("DSA", None), ("Web Dev", None)],
            [("Python", None), ("OS", None), ("DSA", None), ("Web Dev", None)],
            [("DBMS", None), ("OS", None), ("Python", "CS-LAB-1"), ("Web Dev", None)],
        ],
        "BCA-2026-B": [
            [("OS", None), ("DSA", None), ("Python", "CS-LAB-1"), ("Web Dev", None)],
            [("DBMS", None), ("Web Dev", None), ("OS", None), ("Python", "CS-LAB-1")],
            [("DSA", None), ("Web Dev", None), ("Python", None), ("DBMS", "CS-LAB-1")],
            [("Web Dev", None), ("DBMS", None), ("OS", None), ("DSA", None)],
            [("OS", None), ("DBMS", None), ("DSA", None), ("Python", None)],
        ],
        "BBA-2026-A": [
            [("Fin Acc", None), ("Mktg", None), ("Econ", None), ("Stats", None)],
            [("OB", None), ("Fin Acc", None), ("Stats", "CS-LAB-1"), ("Econ", None)],
            [("Mktg", None), ("Econ", None), ("Fin Acc", None), ("OB", None)],
            [("Stats", "CS-LAB-1"), ("Mktg", None), ("Fin Acc", None), ("OB", None)],
            [("Econ", None), ("Mktg", None), ("Stats", None), ("OB", None)],
        ],
        "BBA-2026-B": [
            [("Mktg", None), ("Fin Acc", None), ("Stats", None), ("OB", None)],
            [("Econ", None), ("OB", None), ("Mktg", None), ("Stats", None)],
            [("Fin Acc", None), ("OB", None), ("Stats", "CS-LAB-1"), ("Econ", None)],
            [("OB", None), ("Econ", None), ("Mktg", None), ("Fin Acc", None)],
            [("Mktg", None), ("Econ", None), ("Fin Acc", None), ("Stats", "CS-LAB-1")],
        ],
    }

    today = date.today()
    monday = today - timedelta(days=today.weekday())
    colors = ["blue", "green", "purple", "orange", "cyan"]

    for week_offset in (0, 7):
        for day_idx in range(5):  # Mon - Fri
            sched_date = (monday + timedelta(days=week_offset + day_idx)).isoformat()
            for sec_name, days in weekly_grid.items():
                for p_idx, (short_course, override_room) in enumerate(days[day_idx]):
                    f_time, t_time = periods[p_idx]
                    room_name = override_room or default_room[sec_name]
                    frappe.get_doc(
                        {
                            "doctype": "Course Schedule",
                            "student_group": sec_name,
                            "course": course_by_short[short_course],
                            "instructor": course_instructor[short_course],
                            "room": room_by_name[room_name],
                            "schedule_date": sched_date,
                            "from_time": f_time,
                            "to_time": t_time,
                            "class_schedule_color": colors[p_idx % len(colors)],
                        }
                    ).insert(ignore_permissions=True)

    # 9. Attendance: past 10 working days (~32 students 80-96%, 8 defaulters 58-73%)
    working_days = []
    cursor = today - timedelta(days=1)
    while len(working_days) < 10:
        if cursor.weekday() < 5:
            working_days.append(cursor.isoformat())
        cursor -= timedelta(days=1)

    for s_idx, st in enumerate(students_info):
        is_defaulter = (s_idx % 5 == 4)  # 8 out of 40 students (indices 4, 9, 14, 19, 24, 29, 34, 39)
        for d_idx, att_date in enumerate(working_days):
            if is_defaulter:
                # 6 or 7 present out of 10 -> 60% or 70%
                status = "Absent" if d_idx in (1, 4, 7) or (s_idx % 2 == 0 and d_idx == 9) else "Present"
            else:
                # 8, 9, or 10 present out of 10 -> 80-100%
                status = "Absent" if (d_idx == (s_idx % 10) and s_idx % 3 != 0) else "Present"

            att = frappe.get_doc(
                {
                    "doctype": "Student Attendance",
                    "student": st["id"],
                    "student_group": st["section"],
                    "date": att_date,
                    "status": status,
                }
            )
            att.insert(ignore_permissions=True)
            att.submit()

    # 10. Leave Applications: 7 total (4 Pending: 2 BCA, 2 BBA; 3 Approved)
    leave_specs = [
        (0, 2, 3, "Family function out of town", False),   # student1 (BCA-A) Pending
        (10, 4, 4, "Medical checkup", False),              # BCA-B Pending
        (20, 1, 2, "Sister's wedding", False),             # BBA-A Pending
        (30, 3, 4, "Sports tournament", False),            # BBA-B Pending
        (1, -5, -4, "Viral fever", True),                  # BCA-A Approved
        (21, -6, -6, "Passport appointment", True),        # BBA-A Approved
        (12, -3, -3, "Dental surgery", True),              # BCA-B Approved
    ]
    for st_idx, off_start, off_end, reason, approve in leave_specs:
        st = students_info[st_idx]
        la = frappe.get_doc(
            {
                "doctype": "Student Leave Application",
                "student": st["id"],
                "attendance_based_on": "Student Group",
                "student_group": st["section"],
                "from_date": (today + timedelta(days=off_start)).isoformat(),
                "to_date": (today + timedelta(days=off_end)).isoformat(),
                "reason": reason,
            }
        )
        la.insert(ignore_permissions=True)
        if approve:
            la.submit()

    # 11. Assessments: Grading Scale, Criteria, Mid-Term Plans + Results (all 10 courses), 1 Upcoming Final Plan
    for crit in ("Mid-Term Exam", "Final Exam", "Lab / Practical", "Internal Assignment"):
        frappe.get_doc({"doctype": "Assessment Criteria", "assessment_criteria": crit}).insert(
            ignore_permissions=True
        )

    gs = frappe.get_doc({"doctype": "Grading Scale", "grading_scale_name": "Standard Grading"})
    for code, thresh in [("A+", 90), ("A", 80), ("B+", 70), ("B", 60), ("C", 50), ("D", 40), ("F", 0)]:
        gs.append("intervals", {"grade_code": code, "threshold": thresh})
    gs.insert(ignore_permissions=True)
    gs.submit()

    for grp in ("Fall 2026", "Mid-Term", "Final Exam"):
        if not frappe.db.exists("Assessment Group", grp):
            frappe.get_doc(
                {
                    "doctype": "Assessment Group",
                    "assessment_group_name": grp,
                    "parent_assessment_group": "All Assessment Groups",
                }
            ).insert(ignore_permissions=True)

    # Seed Mid-Term Assessment Plan + Results for all 10 courses (Section A of each program)
    for c_idx, (c_name, short, _, _, _) in enumerate(courses_spec):
        prog = "BCA" if c_name.startswith("BCA") else "BBA"
        sec = "BCA-2026-A" if prog == "BCA" else "BBA-2026-A"
        ap = frappe.get_doc(
            {
                "doctype": "Assessment Plan",
                "assessment_name": f"{short} Mid-Term",
                "student_group": sec,
                "program": prog,
                "course": c_name,
                "academic_year": ay_name,
                "academic_term": term_name,
                "assessment_group": "Fall 2026",
                "grading_scale": "Standard Grading",
                "schedule_date": (today - timedelta(days=12 - (c_idx % 5))).isoformat(),
                "from_time": "10:00:00",
                "to_time": "11:30:00",
                "examiner": course_instructor[short],
                "maximum_assessment_score": 100,
                "assessment_criteria": [{"assessment_criteria": "Mid-Term Exam", "maximum_score": 100}],
            }
        )
        ap.insert(ignore_permissions=True)
        ap.submit()

        sec_students = [s for s in students_info if s["section"] == sec]
        for s_i, st in enumerate(sec_students):
            score = 62 + ((s_i * 7 + c_idx * 3) % 35)  # 62..96
            ar = frappe.get_doc(
                {
                    "doctype": "Assessment Result",
                    "student": st["id"],
                    "assessment_plan": ap.name,
                    "details": [{"assessment_criteria": "Mid-Term Exam", "score": score}],
                }
            )
            ar.insert(ignore_permissions=True)
            ar.submit()

    # 1 Upcoming Final Exam Assessment Plan
    final_ap = frappe.get_doc(
        {
            "doctype": "Assessment Plan",
            "assessment_name": "DSA Final Exam",
            "student_group": "BCA-2026-A",
            "program": "BCA",
            "course": course_by_short["DSA"],
            "academic_year": ay_name,
            "academic_term": term_name,
            "assessment_group": "Fall 2026",
            "grading_scale": "Standard Grading",
            "schedule_date": (today + timedelta(days=14)).isoformat(),
            "from_time": "09:00:00",
            "to_time": "12:00:00",
            "examiner": course_instructor["DSA"],
            "maximum_assessment_score": 100,
            "assessment_criteria": [{"assessment_criteria": "Final Exam", "maximum_score": 100}],
        }
    )
    final_ap.insert(ignore_permissions=True)
    final_ap.submit()

    # 12. Fees (Fee Categories, Fee Structures, Fee Schedules, Sales Invoices: 24 Paid, 10 Pending, 6 Overdue)
    for fc in ("Tuition Fee", "Lab Fee", "Library & Case Fee", "Exam Fee"):
        frappe.get_doc({"doctype": "Fee Category", "category_name": fc}).insert(ignore_permissions=True)

    fee_configs = [
        ("BCA", ["BCA-2026-A", "BCA-2026-B"], [("Tuition Fee", 38000), ("Lab Fee", 5000), ("Exam Fee", 2000)]),
        ("BBA", ["BBA-2026-A", "BBA-2026-B"], [("Tuition Fee", 33000), ("Library & Case Fee", 3000), ("Exam Fee", 2000)]),
    ]
    for prog, sec_list, comps in fee_configs:
        fs = frappe.get_doc(
            {
                "doctype": "Fee Structure",
                "program": prog,
                "academic_year": ay_name,
                "academic_term": term_name,
                "company": company,
                "currency": "INR",
                "receivable_account": f"Debtors - {abbr}",
                "components": [{"fees_category": c, "item": c, "amount": amt, "total": amt} for c, amt in comps],
            }
        )
        fs.insert(ignore_permissions=True)
        fs.submit()

        for sec in sec_list:
            fsched = frappe.get_doc(
                {
                    "doctype": "Fee Schedule",
                    "fee_structure": fs.name,
                    "program": prog,
                    "academic_year": ay_name,
                    "academic_term": term_name,
                    "company": company,
                    "currency": "INR",
                    "receivable_account": f"Debtors - {abbr}",
                    "income_account": f"Service - {abbr}",
                    "posting_date": (today - timedelta(days=20)).isoformat(),
                    "due_date": (today + timedelta(days=15)).isoformat(),
                    "student_groups": [{"student_group": sec, "total_students": 10}],
                    "components": [{"fees_category": c, "item": c, "amount": amt, "total": amt} for c, amt in comps],
                }
            )
            fsched.insert(ignore_permissions=True)
            fsched.submit()
            fsched.create_fees()

    # Submit all 40 Sales Invoices and partition into 24 Paid, 10 Pending (incl. student1), 6 Overdue
    from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

    pending_emails = {f"student{i}@demo.edu" for i in [1, 2, 11, 12, 21, 22, 23, 31, 32, 33]}
    overdue_emails = {f"student{i}@demo.edu" for i in [5, 15, 20, 25, 35, 40]}
    email_by_student_id = {s["id"]: s["email"] for s in students_info}

    all_invoices = frappe.get_all("Sales Invoice", filters={"docstatus": 0}, fields=["name", "student"])
    for inv_row in all_invoices:
        inv = frappe.get_doc("Sales Invoice", inv_row.name)
        st_email = email_by_student_id.get(inv.student)
        if st_email in overdue_emails:
            inv.set_posting_time = 1
            inv.posting_date = (today - timedelta(days=25)).isoformat()
            inv.due_date = (today - timedelta(days=10)).isoformat()
        inv.save(ignore_permissions=True)
        inv.submit()
        if st_email in overdue_emails:
            frappe.db.set_value(
                "Sales Invoice",
                inv.name,
                {"due_date": (today - timedelta(days=10)).isoformat()},
            )

        if st_email not in pending_emails and st_email not in overdue_emails:
            pe = get_payment_entry("Sales Invoice", inv.name)
            pe.paid_to = f"Cash - {abbr}"
            pe.reference_no = f"DEMO-FEE-{inv.name}"
            pe.reference_date = today.isoformat()
            pe.insert(ignore_permissions=True)
            pe.submit()

    # 13. Student Applicants (4: 2 Applied, 1 Approved, 1 Admitted across BCA & BBA)
    applicants = [
        ("applicant1@demo.edu", "Aarav", "Desai", "BCA", "Applied"),
        ("applicant2@demo.edu", "Sana", "Mirza", "BBA", "Applied"),
        ("applicant3@demo.edu", "Rishabh", "Pant", "BCA", "Approved"),
        ("applicant4@demo.edu", "Neha", "Kulkarni", "BBA", "Admitted"),
    ]
    for app_email, fn, ln, prog, status in applicants:
        frappe.get_doc(
            {
                "doctype": "Student Applicant",
                "first_name": fn,
                "last_name": ln,
                "student_email_id": app_email,
                "program": prog,
                "academic_year": ay_name,
                "academic_term": term_name,
                "application_status": status,
            }
        ).insert(ignore_permissions=True)

    # 14. Campus Notices (4 Note records)
    from education.education.portal_notices import _pack_content

    notices_spec = [
        (
            "Fall 2026 Final Exam Schedule Published",
            "Final examination timetables for BCA and BBA sections have been published. Students are advised to check their Timetable & Grades portal for room and timing details.",
            "All",
            "Important",
            "Campus Administration",
        ),
        (
            "Tuition Fee Second Installment Reminder",
            "Students with pending or overdue Fall 2026 fee invoices are requested to complete payment via the Student Fees portal before the due date to avoid late fines.",
            "Students",
            "Important",
            "Accounts Office",
        ),
        (
            "CS-LAB-1 Extended Practice Hours",
            "CS-LAB-1 will remain open until 6:30 PM on weekdays for BCA students preparing for Data Structures and DBMS practical assessments.",
            "BCA",
            "Normal",
            "Dept. of Computer Applications",
        ),
        (
            "BBA Industry Case Study Submission",
            "All BBA-2026-A and BBA-2026-B teams must submit their Financial Accounting & Marketing Mix case study decks by Friday 5:00 PM.",
            "BBA",
            "Normal",
            "Dept. of Business Administration",
        ),
    ]
    for title, body, audience, priority, author in notices_spec:
        frappe.get_doc(
            {
                "doctype": "Note",
                "title": title,
                "public": 1,
                "content": _pack_content({"audience": audience, "priority": priority, "author": author}, body),
            }
        ).insert(ignore_permissions=True)

    frappe.db.commit()
    print("SEED_PHASE1_OK")
