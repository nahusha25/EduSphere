import json

import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate, nowdate, today


def _require_admin():
    from education.education.portal_api import _require_role

    return _require_role("admin")


def _current_week_bounds():
    d = getdate(nowdate())
    monday = add_days(d, -d.weekday())
    friday = add_days(monday, 4)
    return str(monday), str(friday)


PORTAL_STAFF_ROLES = {"System Manager", "Education Manager", "Academics User"}


def ensure_email_available_for(email: str, role: str):
    """Refuse to reuse the login of someone with a different portal role.

    Reusing it would reset that person's password and change which portal they land in.
    """
    if email.lower() in ("administrator", "guest"):
        frappe.throw(_("{0} is a reserved account.").format(email))
    if not frappe.db.exists("User", email):
        return
    roles = set(frappe.get_all("Has Role", filters={"parent": email, "parenttype": "User"}, pluck="role"))
    other_role = "Instructor" if role == "Student" else "Student"
    if role not in roles and roles.intersection(PORTAL_STAFF_ROLES | {other_role}):
        frappe.throw(
            _("{0} already belongs to another portal account. Please use a different email address.").format(email)
        )


def _parse_json_list(val):
    if val is None:
        return None
    if isinstance(val, str):
        val = val.strip()
        if not val:
            return []
        return json.loads(val)
    return list(val)


@frappe.whitelist(allow_guest=True)
def get_academics_programs_courses():
    """Return Programs with mapped courses (Program Course), all Courses (with Course Topic), Topics, and Departments."""
    _require_admin()

    programs = []
    for p in frappe.get_all(
        "Program",
        fields=["name", "program_name", "department", "program_abbreviation"],
        order_by="program_name asc",
    ):
        p_doc = frappe.get_doc("Program", p.name)
        mapped = []
        for pc in p_doc.courses:
            c_name = frappe.db.get_value("Course", pc.course, "course_name") or pc.course
            mapped.append(
                {
                    "course": pc.course,
                    "course_name": c_name,
                    "required": int(pc.required or 0),
                }
            )
        programs.append({**p, "courses": mapped})

    course_to_progs = {}
    for p in programs:
        for c in p["courses"]:
            course_to_progs.setdefault(c["course"], []).append(p["name"])

    all_courses = frappe.get_all(
        "Course",
        fields=["name", "course_name", "department", "description"],
        order_by="course_name asc",
    )
    for c in all_courses:
        c["programs"] = course_to_progs.get(c["name"], [])
        c_doc = frappe.get_doc("Course", c["name"])
        c["topics"] = [
            {
                "topic": t.topic,
                "topic_name": t.topic_name or frappe.db.get_value("Topic", t.topic, "topic_name") or t.topic,
            }
            for t in c_doc.topics
        ]

    departments = frappe.get_all(
        "Department",
        filters={"is_group": 0},
        pluck="name",
        order_by="name asc",
    )
    all_topics = frappe.get_all(
        "Topic",
        fields=["name", "topic_name", "description"],
        order_by="topic_name asc",
    )

    return {
        "programs": programs,
        "courses": all_courses,
        "departments": departments,
        "all_topics": all_topics,
    }


@frappe.whitelist(allow_guest=True)
def save_program(
    program_name: str,
    department: str | None = None,
    program_abbreviation: str | None = None,
    original_name: str | None = None,
    courses: list | str | None = None,
):
    """Create or update a Program and its Program Course child table."""
    _require_admin()
    program_name = (program_name or "").strip()
    if not program_name:
        frappe.throw(_("Program Name is required."))

    parsed_courses = _parse_json_list(courses)

    if original_name and frappe.db.exists("Program", original_name):
        target_name = original_name
        if original_name != program_name:
            frappe.rename_doc("Program", original_name, program_name, force=True)
            target_name = program_name
        doc = frappe.get_doc("Program", target_name)
        doc.program_name = program_name
        doc.department = department or None
        if program_abbreviation is not None:
            doc.program_abbreviation = (program_abbreviation or "").strip() or None
        if parsed_courses is not None:
            doc.set("courses", [])
            for row in parsed_courses:
                c_id = row.get("course") if isinstance(row, dict) else row
                req = int(row.get("required", 1)) if isinstance(row, dict) else 1
                if c_id and frappe.db.exists("Course", c_id):
                    doc.append("courses", {"course": c_id, "required": req})
        doc.save(ignore_permissions=True)
    else:
        if frappe.db.exists("Program", program_name):
            frappe.throw(_("Program '{0}' already exists.").format(program_name))
        doc = frappe.get_doc(
            {
                "doctype": "Program",
                "program_name": program_name,
                "department": department or None,
                "program_abbreviation": (program_abbreviation or "").strip() or None,
            }
        )
        for row in parsed_courses or []:
            c_id = row.get("course") if isinstance(row, dict) else row
            req = int(row.get("required", 1)) if isinstance(row, dict) else 1
            if c_id and frappe.db.exists("Course", c_id):
                doc.append("courses", {"course": c_id, "required": req})
        doc.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"name": doc.name, "program_name": doc.program_name, "department": doc.department}


@frappe.whitelist(allow_guest=True)
def toggle_program_course_required(program: str, course: str, required: int = 1):
    """Toggle required flag on a Program Course child row."""
    _require_admin()
    if not frappe.db.exists("Program", program):
        frappe.throw(_("Program '{0}' not found.").format(program))
    prog_doc = frappe.get_doc("Program", program)
    updated = False
    for row in prog_doc.courses:
        if row.course == course:
            row.required = int(required or 0)
            updated = True
    if not updated:
        frappe.throw(_("Course '{0}' is not attached to Program '{1}'.").format(course, program))
    prog_doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True, "required": int(required or 0)}


@frappe.whitelist(allow_guest=True)
def save_course(
    course_name: str,
    original_name: str | None = None,
    department: str | None = None,
    program: str | None = None,
    required: int = 1,
    description: str | None = None,
    topics: list | str | None = None,
):
    """Create or update a Course (with optional Course Topic rows) and optionally attach it to a Program."""
    _require_admin()
    course_name = (course_name or "").strip()
    if not course_name:
        frappe.throw(_("Course Name is required."))

    parsed_topics = _parse_json_list(topics)

    if original_name and frappe.db.exists("Course", original_name):
        target_name = original_name
        if original_name != course_name:
            frappe.rename_doc("Course", original_name, course_name, force=True)
            target_name = course_name
        doc = frappe.get_doc("Course", target_name)
        if department is not None:
            doc.department = department or None
        if description is not None:
            doc.description = description
        doc.course_name = course_name
        if parsed_topics is not None:
            _apply_course_topics(doc, parsed_topics)
        doc.save(ignore_permissions=True)
    else:
        if frappe.db.exists("Course", course_name):
            frappe.throw(_("Course '{0}' already exists.").format(course_name))
        doc = frappe.get_doc(
            {
                "doctype": "Course",
                "course_name": course_name,
                "department": department or None,
                "description": description or "",
            }
        )
        if parsed_topics:
            _apply_course_topics(doc, parsed_topics)
        doc.insert(ignore_permissions=True)

    if program and frappe.db.exists("Program", program):
        prog_doc = frappe.get_doc("Program", program)
        if not any(c.course == doc.name for c in prog_doc.courses):
            prog_doc.append("courses", {"course": doc.name, "required": int(required or 0)})
            prog_doc.save(ignore_permissions=True)

    frappe.db.commit()
    return {"name": doc.name, "course_name": doc.course_name, "department": doc.department}


def _ensure_topic(topic_name: str, description: str = "") -> str:
    topic_name = (topic_name or "").strip()
    if not topic_name:
        frappe.throw(_("Topic Name is required."))
    if not frappe.db.exists("Topic", topic_name):
        t = frappe.get_doc(
            {
                "doctype": "Topic",
                "topic_name": topic_name,
                "description": (description or "").strip(),
            }
        )
        t.insert(ignore_permissions=True)
        return t.name
    return topic_name


def _apply_course_topics(course_doc, topics_list):
    course_doc.set("topics", [])
    seen = set()
    for item in topics_list:
        t_name = (item.get("topic_name") or item.get("topic") if isinstance(item, dict) else item) or ""
        t_desc = item.get("description", "") if isinstance(item, dict) else ""
        t_name = t_name.strip()
        if not t_name or t_name in seen:
            continue
        seen.add(t_name)
        topic_id = _ensure_topic(t_name, t_desc)
        course_doc.append("topics", {"topic": topic_id, "topic_name": topic_id})


@frappe.whitelist(allow_guest=True)
def add_course_topic(course: str, topic_name: str, description: str = ""):
    """Create/link a native Topic into Course.topics (Course Topic)."""
    _require_admin()
    if not frappe.db.exists("Course", course):
        frappe.throw(_("Course '{0}' not found.").format(course))
    topic_id = _ensure_topic(topic_name, description)
    c_doc = frappe.get_doc("Course", course)
    if not any(t.topic == topic_id for t in c_doc.topics):
        c_doc.append("topics", {"topic": topic_id, "topic_name": topic_id})
        c_doc.save(ignore_permissions=True)
        frappe.db.commit()
    return {"ok": True, "topic": topic_id}


@frappe.whitelist(allow_guest=True)
def remove_course_topic(course: str, topic: str):
    """Remove a Course Topic row from Course.topics."""
    _require_admin()
    if not frappe.db.exists("Course", course):
        frappe.throw(_("Course '{0}' not found.").format(course))
    c_doc = frappe.get_doc("Course", course)
    c_doc.topics = [t for t in c_doc.topics if t.topic != topic]
    c_doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True}


@frappe.whitelist(allow_guest=True)
def attach_course_to_program(program: str, course: str, required: int = 1):
    """Attach an existing Course to a Program."""
    _require_admin()
    if not frappe.db.exists("Program", program):
        frappe.throw(_("Program '{0}' not found.").format(program))
    if not frappe.db.exists("Course", course):
        frappe.throw(_("Course '{0}' not found.").format(course))

    prog_doc = frappe.get_doc("Program", program)
    if not any(c.course == course for c in prog_doc.courses):
        prog_doc.append("courses", {"course": course, "required": int(required or 0)})
        prog_doc.save(ignore_permissions=True)
        frappe.db.commit()
    return {"ok": True}


@frappe.whitelist(allow_guest=True)
def detach_course_from_program(program: str, course: str):
    """Detach a Course from a Program."""
    _require_admin()
    if not frappe.db.exists("Program", program):
        frappe.throw(_("Program '{0}' not found.").format(program))

    prog_doc = frappe.get_doc("Program", program)
    prog_doc.courses = [c for c in prog_doc.courses if c.course != course]
    prog_doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {"ok": True}


@frappe.whitelist(allow_guest=True)
def get_academics_sections():
    """Return Student Groups with roster, instructors, batch, and options."""
    _require_admin()

    sections = []
    for sg in frappe.get_all(
        "Student Group",
        fields=[
            "name",
            "student_group_name",
            "program",
            "batch",
            "group_based_on",
            "academic_year",
            "academic_term",
            "max_strength",
        ],
        order_by="student_group_name asc",
    ):
        sg_doc = frappe.get_doc("Student Group", sg.name)
        roster = []
        for s in sg_doc.students:
            if not s.active:
                continue
            email = frappe.db.get_value("Student", s.student, "student_email_id") or ""
            roster.append(
                {
                    "student": s.student,
                    "student_name": s.student_name or frappe.db.get_value("Student", s.student, "student_name"),
                    "group_roll_number": s.group_roll_number,
                    "email": email,
                }
            )
        instructors = []
        for inst in sg_doc.instructors:
            inst_name = frappe.db.get_value("Instructor", inst.instructor, "instructor_name") or inst.instructor
            instructors.append({"instructor": inst.instructor, "instructor_name": inst_name})

        sections.append(
            {
                **sg,
                "student_count": len(roster),
                "roster": roster,
                "instructors": instructors,
            }
        )

    all_students = frappe.get_all(
        "Student",
        filters={"enabled": 1},
        fields=["name", "student_name", "student_email_id"],
        order_by="student_name asc",
    )
    enrollments = frappe.get_all(
        "Program Enrollment",
        filters={"docstatus": 1},
        fields=["student", "program"],
        order_by="creation desc",
    )
    prog_by_student = {}
    for e in enrollments:
        prog_by_student.setdefault(e.student, e.program)

    for st in all_students:
        st["program"] = prog_by_student.get(st["name"], "")

    programs = frappe.get_all("Program", pluck="name", order_by="program_name asc")
    batches = frappe.get_all("Student Batch Name", pluck="name", order_by="batch_name asc")
    academic_years = frappe.get_all("Academic Year", pluck="name", order_by="year_start_date desc")
    academic_terms = frappe.get_all(
        "Academic Term",
        fields=["name", "term_name", "academic_year"],
        order_by="term_start_date desc",
    )
    all_instructors = frappe.get_all(
        "Instructor", fields=["name", "instructor_name"], order_by="instructor_name asc"
    )
    settings = frappe.get_single("Education Settings")

    return {
        "sections": sections,
        "all_students": all_students,
        "programs": programs,
        "batches": batches,
        "academic_years": academic_years,
        "academic_terms": academic_terms,
        "instructors": all_instructors,
        "defaults": {
            "academic_year": settings.current_academic_year or "2026-27",
            "academic_term": settings.current_academic_term or "",
        },
    }


@frappe.whitelist(allow_guest=True)
def create_section(
    student_group_name: str,
    program: str,
    academic_year: str = "2026-27",
    academic_term: str | None = None,
    batch: str | None = None,
    group_based_on: str = "Batch",
    max_strength: int = 30,
    instructors: list[str] | str | None = None,
):
    """Create a new Student Group (Section)."""
    return save_section(
        student_group_name=student_group_name,
        program=program,
        academic_year=academic_year,
        academic_term=academic_term,
        batch=batch,
        group_based_on=group_based_on,
        max_strength=max_strength,
        instructors=instructors,
    )


@frappe.whitelist(allow_guest=True)
def save_section(
    student_group_name: str,
    program: str,
    original_name: str | None = None,
    academic_year: str | None = None,
    academic_term: str | None = None,
    batch: str | None = None,
    group_based_on: str = "Batch",
    max_strength: int = 30,
    instructors: list[str] | str | None = None,
):
    """Create or update a Student Group (Section) with native links and instructors child table."""
    _require_admin()
    student_group_name = (student_group_name or "").strip()
    if not student_group_name or not program:
        frappe.throw(_("Section Name and Program are required."))

    settings = frappe.get_single("Education Settings")
    ay = academic_year or settings.current_academic_year or "2026-27"
    at = academic_term if academic_term is not None else (settings.current_academic_term or None)
    gb = group_based_on if group_based_on in ("Batch", "Course", "Activity") else "Batch"
    parsed_instructors = _parse_json_list(instructors)

    if original_name and frappe.db.exists("Student Group", original_name):
        target = original_name
        if original_name != student_group_name:
            frappe.rename_doc("Student Group", original_name, student_group_name, force=True)
            target = student_group_name
        sg = frappe.get_doc("Student Group", target)
        sg.student_group_name = student_group_name
        sg.program = program
        sg.academic_year = ay
        sg.academic_term = at or None
        sg.batch = batch or None
        sg.group_based_on = gb
        sg.max_strength = int(max_strength or 30)
        if parsed_instructors is not None:
            sg.set("instructors", [])
            for inst_id in parsed_instructors:
                if frappe.db.exists("Instructor", inst_id):
                    sg.append("instructors", {"instructor": inst_id})
        sg.save(ignore_permissions=True)
    else:
        if frappe.db.exists("Student Group", student_group_name):
            frappe.throw(_("Section '{0}' already exists.").format(student_group_name))
        sg = frappe.get_doc(
            {
                "doctype": "Student Group",
                "student_group_name": student_group_name,
                "group_based_on": gb,
                "program": program,
                "batch": batch or None,
                "academic_year": ay,
                "academic_term": at or None,
                "max_strength": int(max_strength or 30),
            }
        )
        for inst_id in parsed_instructors or []:
            if frappe.db.exists("Instructor", inst_id):
                sg.append("instructors", {"instructor": inst_id})
        sg.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"name": sg.name, "student_group_name": sg.student_group_name}


@frappe.whitelist(allow_guest=True)
def update_section_roster(
    student_group: str,
    add_student: str | None = None,
    remove_student: str | None = None,
    add_instructor: str | None = None,
    remove_instructor: str | None = None,
):
    """Add or remove students (Student Group Student) and instructors (Student Group Instructor) on a Student Group."""
    _require_admin()
    if not frappe.db.exists("Student Group", student_group):
        frappe.throw(_("Section '{0}' not found.").format(student_group))

    sg_doc = frappe.get_doc("Student Group", student_group)

    if add_student:
        if not frappe.db.exists("Student", add_student):
            frappe.throw(_("Student '{0}' not found.").format(add_student))
        if any(s.student == add_student and s.active for s in sg_doc.students):
            frappe.throw(_("Student is already in this section."))
        # A student who left earlier may still have an inactive row; replace it
        sg_doc.students = [s for s in sg_doc.students if s.student != add_student]
        st_name = frappe.db.get_value("Student", add_student, "student_name")
        next_roll = max([s.group_roll_number or 0 for s in sg_doc.students], default=0) + 1
        sg_doc.append(
            "students",
            {
                "student": add_student,
                "student_name": st_name,
                "group_roll_number": next_roll,
                "active": 1,
            },
        )

    if remove_student:
        sg_doc.students = [s for s in sg_doc.students if s.student != remove_student]

    if add_instructor:
        if not frappe.db.exists("Instructor", add_instructor):
            frappe.throw(_("Instructor '{0}' not found.").format(add_instructor))
        if any(i.instructor == add_instructor for i in sg_doc.instructors):
            frappe.throw(_("Instructor is already assigned to this section."))
        sg_doc.append("instructors", {"instructor": add_instructor})

    if remove_instructor:
        sg_doc.instructors = [i for i in sg_doc.instructors if i.instructor != remove_instructor]

    sg_doc.save(ignore_permissions=True)
    frappe.db.commit()
    return {
        "ok": True,
        "student_count": sum(1 for s in sg_doc.students if s.active),
        "instructor_count": len(sg_doc.instructors),
    }


@frappe.whitelist(allow_guest=True)
def get_academics_students(
    search: str | None = None,
    program: str | None = None,
    section: str | None = None,
):
    """Searchable directory of all students filterable by Program and Section, plus form options."""
    _require_admin()

    students = frappe.get_all(
        "Student",
        fields=[
            "name",
            "first_name",
            "last_name",
            "student_name",
            "student_email_id",
            "student_mobile_number",
            "gender",
            "date_of_birth",
            "joining_date",
            "enabled",
            "image",
        ],
        order_by="student_name asc",
    )

    enrollments = frappe.get_all(
        "Program Enrollment",
        filters={"docstatus": 1},
        fields=["student", "program", "academic_year"],
        order_by="creation desc",
    )
    prog_map = {}
    for e in enrollments:
        prog_map.setdefault(e.student, e.program)

    sg_rows = frappe.get_all(
        "Student Group Student",
        filters={"active": 1, "parenttype": "Student Group"},
        fields=["student", "parent"],
    )
    sec_map = {}
    for r in sg_rows:
        sec_map.setdefault(r.student, r.parent)

    result = []
    q = (search or "").strip().lower()
    for st in students:
        st_prog = prog_map.get(st.name, "")
        st_sec = sec_map.get(st.name, "")
        if program and program != "All" and st_prog != program:
            continue
        if section and section != "All" and st_sec != section:
            continue
        if q and not (
            q in (st.student_name or "").lower()
            or q in (st.name or "").lower()
            or q in (st.student_email_id or "").lower()
            or q in st_sec.lower()
        ):
            continue
        result.append(
            {
                **st,
                "program": st_prog,
                "section": st_sec,
                "date_of_birth": str(st.date_of_birth or ""),
                "joining_date": str(st.joining_date or ""),
            }
        )

    sections_detail = frappe.get_all(
        "Student Group",
        fields=["name", "student_group_name", "program", "academic_year", "academic_term", "max_strength"],
        order_by="student_group_name asc",
    )
    sections = [s["name"] for s in sections_detail]
    programs = frappe.get_all("Program", pluck="name", order_by="program_name asc")
    academic_years = frappe.get_all("Academic Year", pluck="name", order_by="year_start_date desc")
    academic_terms = frappe.get_all(
        "Academic Term",
        fields=["name", "term_name", "academic_year"],
        order_by="term_start_date desc",
    )
    genders = frappe.get_all("Gender", pluck="name", order_by="name asc") or ["Male", "Female", "Other"]
    settings = frappe.get_single("Education Settings")

    return {
        "students": result,
        "total": len(result),
        "programs": programs,
        "sections": sections,
        "sections_detail": sections_detail,
        "academic_years": academic_years,
        "academic_terms": academic_terms,
        "genders": genders,
        "defaults": {
            "academic_year": settings.current_academic_year or "2026-27",
            "academic_term": settings.current_academic_term or "",
        },
    }


@frappe.whitelist(allow_guest=True)
def get_student_detail(student_id: str):
    """Detailed drawer payload for a single student: Enrollment, Section, Attendance %, Fee Status."""
    _require_admin()
    if not frappe.db.exists("Student", student_id):
        frappe.throw(_("Student '{0}' not found.").format(student_id))

    st = frappe.db.get_value(
        "Student",
        student_id,
        [
            "name",
            "first_name",
            "last_name",
            "student_name",
            "student_email_id",
            "student_mobile_number",
            "gender",
            "date_of_birth",
            "joining_date",
            "enabled",
            "image",
        ],
        as_dict=True,
    )
    st["date_of_birth"] = str(st.get("date_of_birth") or "")
    st["joining_date"] = str(st.get("joining_date") or "")

    pe_name = frappe.db.get_value(
        "Program Enrollment",
        {"student": student_id, "docstatus": 1},
        "name",
        order_by="creation desc",
    )
    enrollment = None
    if pe_name:
        pe_doc = frappe.get_doc("Program Enrollment", pe_name)
        enrollment = {
            "name": pe_doc.name,
            "program": pe_doc.program,
            "academic_year": pe_doc.academic_year,
            "academic_term": pe_doc.academic_term,
            "enrollment_date": str(pe_doc.enrollment_date or ""),
            "courses": [c.course for c in pe_doc.courses],
        }

    section = frappe.db.get_value(
        "Student Group Student",
        {"student": student_id, "active": 1, "parenttype": "Student Group"},
        "parent",
    )

    att_rows = frappe.get_all(
        "Student Attendance",
        filters={"student": student_id, "docstatus": 1},
        fields=["status"],
    )
    total_att = len(att_rows)
    present_att = sum(1 for a in att_rows if a.status == "Present")
    att_pct = round((present_att / total_att) * 100, 1) if total_att else 0.0

    invoices = frappe.get_all(
        "Sales Invoice",
        filters={"student": student_id, "docstatus": 1},
        fields=["name", "grand_total", "outstanding_amount", "due_date", "status"],
        order_by="due_date desc",
    )
    total_invoiced = sum(flt(i.grand_total) for i in invoices)
    pending_amount = sum(flt(i.outstanding_amount) for i in invoices)
    paid_amount = total_invoiced - pending_amount
    for inv in invoices:
        inv["due_date"] = str(inv.due_date or "")

    fee_status = "No Invoices"
    if invoices:
        fee_status = "Paid" if pending_amount <= 0 else "Pending"

    return {
        "student": st,
        "enrollment": enrollment,
        "section": section or "",
        "attendance": {
            "present": present_att,
            "absent": sum(1 for a in att_rows if a.status == "Absent"),
            "leave": sum(1 for a in att_rows if a.status == "Leave"),
            "total": total_att,
            "percentage": att_pct,
        },
        "fees": {
            "status": fee_status,
            "total_invoiced": total_invoiced,
            "paid_amount": paid_amount,
            "pending_amount": pending_amount,
            "invoices": invoices,
        },
    }


@frappe.whitelist(allow_guest=True)
def create_student_direct(
    first_name: str,
    student_email_id: str,
    program: str,
    student_group: str,
    last_name: str = "",
    student_mobile_number: str = "",
    gender: str = "",
    date_of_birth: str = "",
    academic_year: str = "",
    academic_term: str = "",
    password: str = "Demo@1234",
):
    """Directly create User -> Student -> submitted Program Enrollment (with Program Enrollment Course) -> Student Group Student."""
    ctx = _require_admin()
    prev_user = frappe.session.user
    frappe.set_user(ctx["user"])
    try:
        return _create_student_direct_impl(
            first_name=first_name,
            student_email_id=student_email_id,
            program=program,
            student_group=student_group,
            last_name=last_name,
            student_mobile_number=student_mobile_number,
            gender=gender,
            date_of_birth=date_of_birth,
            academic_year=academic_year,
            academic_term=academic_term,
            password=password,
        )
    finally:
        frappe.set_user(prev_user)


def _create_student_direct_impl(
    first_name: str,
    student_email_id: str,
    program: str,
    student_group: str,
    last_name: str = "",
    student_mobile_number: str = "",
    gender: str = "",
    date_of_birth: str = "",
    academic_year: str = "",
    academic_term: str = "",
    password: str = "Demo@1234",
):
    first_name = (first_name or "").strip()
    last_name = (last_name or "").strip()
    email = (student_email_id or "").strip().lower()
    program = (program or "").strip()
    student_group = (student_group or "").strip()
    pwd = (password or "").strip() or "Demo@1234"

    if not first_name or not email or not program or not student_group:
        frappe.throw(_("First Name, Email, Program, and Target Section are required."))

    if not frappe.db.exists("Program", program):
        frappe.throw(_("Program '{0}' not found.").format(program))
    if not frappe.db.exists("Student Group", student_group):
        frappe.throw(_("Section '{0}' not found.").format(student_group))

    if frappe.db.exists("Student", {"student_email_id": email}):
        frappe.throw(_("A student with email {0} already exists.").format(email))
    ensure_email_available_for(email, "Student")

    settings = frappe.get_single("Education Settings")
    ay = (academic_year or "").strip() or settings.current_academic_year or "2026-27"
    at = (academic_term or "").strip() or settings.current_academic_term or None

    sg_doc = frappe.get_doc("Student Group", student_group)
    if sg_doc.program and sg_doc.program != program:
        frappe.throw(_("Section {0} belongs to {1}, not {2}.").format(student_group, sg_doc.program, program))

    if gender and not frappe.db.exists("Gender", gender):
        gender = ""

    # 1. Create or update Frappe User (portal-only Website User with Student role)
    if frappe.db.exists("User", email):
        user_doc = frappe.get_doc("User", email)
        user_doc.first_name = first_name
        user_doc.last_name = last_name
        user_doc.enabled = 1
        user_doc.user_type = "Website User"
        if not any(r.role == "Student" for r in user_doc.roles):
            user_doc.append("roles", {"role": "Student"})
        user_doc.new_password = pwd
        user_doc.save(ignore_permissions=True)
    else:
        user_doc = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": first_name,
                "last_name": last_name,
                "enabled": 1,
                "user_type": "Website User",
                "send_welcome_email": 0,
                "new_password": pwd,
                "roles": [{"role": "Student"}],
            }
        )
        user_doc.insert(ignore_permissions=True)

    # 2. Create Student record linked to User
    student_doc = frappe.get_doc(
        {
            "doctype": "Student",
            "first_name": first_name,
            "last_name": last_name,
            "student_email_id": email,
            "student_mobile_number": (student_mobile_number or "").strip(),
            "gender": gender or None,
            "date_of_birth": date_of_birth or None,
            "user": email,
            "joining_date": today(),
            "enabled": 1,
        }
    )
    student_doc.insert(ignore_permissions=True)

    # 3. Create & submit Program Enrollment with Program Enrollment Course child rows
    prog_doc = frappe.get_doc("Program", program)
    pe = frappe.get_doc(
        {
            "doctype": "Program Enrollment",
            "student": student_doc.name,
            "program": program,
            "academic_year": ay,
            "academic_term": at or sg_doc.academic_term,
            "enrollment_date": today(),
        }
    )
    for pc in prog_doc.courses:
        pe.append("courses", {"course": pc.course})
    pe.insert(ignore_permissions=True)
    pe.submit()

    # 4. Append student row into Student Group.students
    if not any(s.student == student_doc.name for s in sg_doc.students):
        next_roll = max([s.group_roll_number or 0 for s in sg_doc.students], default=0) + 1
        sg_doc.append(
            "students",
            {
                "student": student_doc.name,
                "student_name": student_doc.student_name,
                "group_roll_number": next_roll,
                "active": 1,
            },
        )
        sg_doc.save(ignore_permissions=True)

    # 5. Ensure Course Enrollment exists for every course in the Program Enrollment
    for pc in pe.courses:
        if not frappe.db.exists(
            "Course Enrollment",
            {"student": student_doc.name, "course": pc.course, "program_enrollment": pe.name},
        ):
            ce = frappe.get_doc(
                {
                    "doctype": "Course Enrollment",
                    "program_enrollment": pe.name,
                    "student": student_doc.name,
                    "course": pc.course,
                    "enrollment_date": today(),
                }
            )
            ce.insert(ignore_permissions=True)

    # 6. Auto-generate fee Sales Invoice from the program's submitted Fee Structure
    fee_invoice = None
    try:
        from education.education.portal_fees import ensure_student_fee_invoice

        frappe.db.savepoint("auto_fee_invoice")
        fee_invoice = ensure_student_fee_invoice(
            student_doc=student_doc,
            program=program,
            academic_year=ay,
            academic_term=at or sg_doc.academic_term,
            student_group=sg_doc.name,
        )
    except Exception:
        # Keep the enrollment, but drop any half-created invoice
        frappe.db.rollback(save_point="auto_fee_invoice")
        frappe.clear_messages()
        frappe.log_error(frappe.get_traceback(), "Auto Fee Invoice on Direct Student Creation Failed")

    frappe.db.commit()
    return {
        "student": student_doc.name,
        "student_name": student_doc.student_name,
        "user": email,
        "program_enrollment": pe.name,
        "courses_count": len(pe.courses),
        "student_group": sg_doc.name,
        "fee_invoice": fee_invoice,
    }


@frappe.whitelist(allow_guest=True)
def update_student_direct(
    student_id: str,
    first_name: str,
    last_name: str = "",
    student_mobile_number: str = "",
    gender: str = "",
    date_of_birth: str = "",
    enabled: int = 1,
    student_group: str | None = None,
):
    """Update Student profile fields and optionally transfer/update their Student Group."""
    _require_admin()
    # Saving a Student also saves the linked Customer, which a Guest request may not do
    prev_user = frappe.session.user
    frappe.set_user("Administrator")
    try:
        return _update_student_direct_impl(
            student_id=student_id,
            first_name=first_name,
            last_name=last_name,
            student_mobile_number=student_mobile_number,
            gender=gender,
            date_of_birth=date_of_birth,
            enabled=enabled,
            student_group=student_group,
        )
    finally:
        frappe.set_user(prev_user)


def _set_membership_active(student_id: str, active: int):
    """Keep section rosters in step with Student.enabled; a disabled member blocks saving the section."""
    frappe.db.set_value(
        "Student Group Student",
        {"student": student_id, "parenttype": "Student Group"},
        "active",
        active,
        update_modified=False,
    )


def _update_student_direct_impl(
    student_id: str,
    first_name: str,
    last_name: str = "",
    student_mobile_number: str = "",
    gender: str = "",
    date_of_birth: str = "",
    enabled: int = 1,
    student_group: str | None = None,
):
    if not frappe.db.exists("Student", student_id):
        frappe.throw(_("Student '{0}' not found.").format(student_id))

    first_name = (first_name or "").strip()
    last_name = (last_name or "").strip()
    if not first_name:
        frappe.throw(_("First Name is required."))

    st = frappe.get_doc("Student", student_id)
    was_enabled = int(st.enabled or 0)
    st.first_name = first_name
    st.last_name = last_name
    st.student_mobile_number = (student_mobile_number or "").strip()
    st.gender = gender or None if (not gender or frappe.db.exists("Gender", gender)) else st.gender
    st.date_of_birth = date_of_birth or None
    st.enabled = int(enabled if enabled is not None else 1)
    st.save(ignore_permissions=True)

    if st.user and frappe.db.exists("User", st.user):
        u = frappe.get_doc("User", st.user)
        u.first_name = first_name
        u.last_name = last_name
        u.enabled = st.enabled
        u.save(ignore_permissions=True)

    if int(st.enabled) != was_enabled:
        _set_membership_active(student_id, int(st.enabled))

    if student_group is not None:
        target_sg = (student_group or "").strip()
        current_sgs = frappe.get_all(
            "Student Group Student",
            filters={"student": student_id, "parenttype": "Student Group"},
            pluck="parent",
        )
        for old_sg in current_sgs:
            if old_sg != target_sg:
                old_doc = frappe.get_doc("Student Group", old_sg)
                old_doc.students = [s for s in old_doc.students if s.student != student_id]
                old_doc.save(ignore_permissions=True)

        if target_sg:
            if not frappe.db.exists("Student Group", target_sg):
                frappe.throw(_("Section '{0}' not found.").format(target_sg))
            new_doc = frappe.get_doc("Student Group", target_sg)
            if not any(s.student == student_id for s in new_doc.students):
                next_roll = max([s.group_roll_number or 0 for s in new_doc.students], default=0) + 1
                new_doc.append(
                    "students",
                    {
                        "student": student_id,
                        "student_name": st.student_name,
                        "group_roll_number": next_roll,
                        "active": int(st.enabled),
                    },
                )
                new_doc.save(ignore_permissions=True)

    frappe.db.commit()
    return {"ok": True, "student": st.name, "student_name": st.student_name}


@frappe.whitelist(allow_guest=True)
def get_academics_instructors():
    """Return all Instructors with email, Instructor Log child rows, sections, weekly hours, and log options."""
    _require_admin()

    week_start, week_end = _current_week_bounds()
    instructors = frappe.get_all(
        "Instructor",
        fields=["name", "instructor_name", "department", "employee", "status", "gender", "image"],
        order_by="instructor_name asc",
    )

    for inst in instructors:
        email = ""
        if inst.employee:
            email = frappe.db.get_value("Employee", inst.employee, "user_id") or ""
        if not email:
            email = frappe.db.get_value("User", {"full_name": inst.instructor_name}, "name") or ""
        inst["email"] = email

        inst_doc = frappe.get_doc("Instructor", inst.name)
        inst["instructor_log"] = [
            {
                "name": row.name,
                "academic_year": row.academic_year or "",
                "academic_term": row.academic_term or "",
                "department": row.department or "",
                "program": row.program or "",
                "course": row.course or "",
                "student_group": row.student_group or "",
                "other_details": row.other_details or "",
            }
            for row in inst_doc.instructor_log
        ]

        inst["sections"] = frappe.get_all(
            "Student Group Instructor",
            filters={"instructor": inst.name, "parenttype": "Student Group"},
            pluck="parent",
        )
        courses = frappe.get_all(
            "Course Schedule",
            filters={"instructor": inst.name},
            distinct=True,
            pluck="course",
        )
        # Include courses from instructor_log as well
        log_courses = [r["course"] for r in inst["instructor_log"] if r["course"]]
        inst["courses"] = list(dict.fromkeys(courses + log_courses))

        week_scheds = frappe.get_all(
            "Course Schedule",
            filters={
                "instructor": inst.name,
                "schedule_date": ["between", [week_start, week_end]],
            },
            fields=["from_time", "to_time"],
        )
        total_hours = 0.0
        for s in week_scheds:
            try:
                t1 = frappe.utils.to_timedelta(str(s.from_time))
                t2 = frappe.utils.to_timedelta(str(s.to_time))
                diff = (t2 - t1).total_seconds() / 3600.0
                if diff > 0:
                    total_hours += diff
            except Exception:
                total_hours += 1.0
        inst["weekly_hours"] = round(total_hours, 1)

    departments = frappe.get_all(
        "Department", filters={"is_group": 0}, pluck="name", order_by="name asc"
    )
    academic_years = frappe.get_all("Academic Year", pluck="name", order_by="year_start_date desc")
    academic_terms = frappe.get_all(
        "Academic Term",
        fields=["name", "term_name", "academic_year"],
        order_by="term_start_date desc",
    )
    programs = frappe.get_all("Program", pluck="name", order_by="program_name asc")
    all_courses = frappe.get_all("Course", pluck="name", order_by="course_name asc")
    sections = frappe.get_all("Student Group", pluck="name", order_by="student_group_name asc")
    genders = frappe.get_all("Gender", pluck="name", order_by="name asc") or ["Male", "Female", "Other"]
    settings = frappe.get_single("Education Settings")

    return {
        "instructors": instructors,
        "departments": departments,
        "academic_years": academic_years,
        "academic_terms": academic_terms,
        "programs": programs,
        "courses": all_courses,
        "sections": sections,
        "genders": genders,
        "defaults": {
            "academic_year": settings.current_academic_year or "2026-27",
            "academic_term": settings.current_academic_term or "",
        },
    }


@frappe.whitelist(allow_guest=True)
def save_instructor(
    instructor_name: str,
    instructor_id: str | None = None,
    department: str | None = None,
    status: str | None = None,
    gender: str | None = None,
    email: str | None = None,
    password: str | None = None,
    instructor_log: list | str | None = None,
):
    """Create or update an Instructor with native Instructor Log child table and Student Group sync."""
    _require_admin()
    instructor_name = (instructor_name or "").strip()
    if not instructor_name:
        frappe.throw(_("Instructor Name is required."))

    parsed_logs = _parse_json_list(instructor_log)
    clean_email = (email or "").strip().lower()
    if clean_email:
        ensure_email_available_for(clean_email, "Instructor")

    if instructor_id and frappe.db.exists("Instructor", instructor_id):
        doc = frappe.get_doc("Instructor", instructor_id)
        doc.instructor_name = instructor_name
        doc.department = department or None
        if status in ("Active", "Left"):
            doc.status = status
        doc.gender = gender or None if (not gender or frappe.db.exists("Gender", gender)) else doc.gender
    else:
        doc = frappe.get_doc(
            {
                "doctype": "Instructor",
                "instructor_name": instructor_name,
                "department": department or None,
                "status": status if status in ("Active", "Left") else "Active",
                "gender": gender or None if (not gender or frappe.db.exists("Gender", gender)) else None,
            }
        )

    if parsed_logs is not None:
        settings = frappe.get_single("Education Settings")
        doc.set("instructor_log", [])
        for row in parsed_logs:
            if not isinstance(row, dict):
                continue
            ay = (row.get("academic_year") or "").strip() or settings.current_academic_year
            prog = (row.get("program") or "").strip()
            if not ay or not prog:
                frappe.throw(_("Each Instructor Log row requires Academic Year and Program."))
            doc.append(
                "instructor_log",
                {
                    "academic_year": ay,
                    "academic_term": (row.get("academic_term") or "").strip() or None,
                    "department": (row.get("department") or "").strip() or department or None,
                    "program": prog,
                    "course": (row.get("course") or "").strip() or None,
                    "student_group": (row.get("student_group") or "").strip() or None,
                    "other_details": (row.get("other_details") or "").strip() or None,
                },
            )

    if doc.is_new():
        doc.insert(ignore_permissions=True)
    else:
        doc.save(ignore_permissions=True)

    # Sync Student Group.instructors for any student_group listed in instructor_log
    if parsed_logs is not None:
        target_sgs = {r.get("student_group") for r in parsed_logs if isinstance(r, dict) and r.get("student_group")}
        for sg_name in target_sgs:
            if frappe.db.exists("Student Group", sg_name):
                sg_doc = frappe.get_doc("Student Group", sg_name)
                if not any(i.instructor == doc.name for i in sg_doc.instructors):
                    sg_doc.append("instructors", {"instructor": doc.name})
                    sg_doc.save(ignore_permissions=True)

    if clean_email:
        user_enabled = 1 if doc.status == "Active" else 0
        parts = instructor_name.split(" ", 1)
        fn = parts[0]
        ln = parts[1] if len(parts) > 1 else ""
        if frappe.db.exists("User", clean_email):
            u = frappe.get_doc("User", clean_email)
            u.first_name = fn
            u.last_name = ln
            u.enabled = user_enabled
            if not any(r.role == "Instructor" for r in u.roles):
                u.append("roles", {"role": "Instructor"})
            if password:
                u.new_password = password
            u.save(ignore_permissions=True)
        else:
            u = frappe.get_doc(
                {
                    "doctype": "User",
                    "email": clean_email,
                    "first_name": fn,
                    "last_name": ln,
                    "enabled": user_enabled,
                    "user_type": "Website User",
                    "send_welcome_email": 0,
                    "new_password": password or "Demo@1234",
                    "roles": [{"role": "Instructor"}],
                }
            )
            u.insert(ignore_permissions=True)

    frappe.db.commit()
    return {"name": doc.name, "instructor_name": doc.instructor_name}


@frappe.whitelist(allow_guest=True)
def get_academics_rooms():
    """Return all Rooms with room_name, room_number, seating_capacity, and Lab/Classroom badge."""
    _require_admin()
    rooms = frappe.get_all(
        "Classroom",
        fields=["name", "room_name", "room_number", "seating_capacity"],
        order_by="room_name asc",
    )
    for r in rooms:
        r["is_lab"] = "LAB" in (r.get("room_name") or "").upper()
    return {"rooms": rooms}


@frappe.whitelist(allow_guest=True)
def save_room(
    room_name: str,
    room_number: str | None = None,
    seating_capacity: int = 30,
    room_id: str | None = None,
):
    """Create or update a Room."""
    _require_admin()
    room_name = (room_name or "").strip()
    if not room_name:
        frappe.throw(_("Room Name is required."))

    if room_id and frappe.db.exists("Classroom", room_id):
        doc = frappe.get_doc("Classroom", room_id)
        doc.room_name = room_name
        doc.room_number = (room_number or room_name).strip()
        doc.seating_capacity = int(seating_capacity or 30)
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc(
            {
                "doctype": "Classroom",
                "room_name": room_name,
                "room_number": (room_number or room_name).strip(),
                "seating_capacity": int(seating_capacity or 30),
            }
        )
        doc.insert(ignore_permissions=True)

    frappe.db.commit()
    return {
        "name": doc.name,
        "room_name": doc.room_name,
        "room_number": doc.room_number,
        "seating_capacity": doc.seating_capacity,
    }
