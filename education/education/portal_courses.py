import frappe

from education.education.portal_timetable import _fmt_time


@frappe.whitelist(allow_guest=True)
def get_student_courses():
    """Return the logged-in student's courses with syllabus, faculty, attendance and next class."""
    from education.education.portal_api import _require_role

    ctx = _require_role("student")
    student_id = ctx["profile_id"]
    section = ctx.get("section")

    enrollment = frappe.db.get_value(
        "Program Enrollment",
        {"student": student_id, "docstatus": 1},
        ["name", "program", "academic_year", "academic_term"],
        order_by="enrollment_date desc, creation desc",
        as_dict=True,
    )
    if not enrollment:
        return {"program": ctx.get("program") or "", "academic_year": "", "academic_term": "", "courses": []}

    # Electives are stored on the enrollment; fall back to the program's own course list
    course_ids = frappe.get_all(
        "Program Enrollment Course",
        filters={"parent": enrollment.name, "parenttype": "Program Enrollment"},
        pluck="course",
        order_by="idx asc",
    )
    program_courses = frappe.get_all(
        "Program Course",
        filters={"parent": enrollment.program, "parenttype": "Program"},
        fields=["course", "required"],
        order_by="idx asc",
    )
    required = {c.course: int(c.required or 0) for c in program_courses}
    course_ids = list(dict.fromkeys(course_ids or [c.course for c in program_courses]))

    schedules = (
        frappe.get_all(
            "Course Schedule",
            filters={"student_group": section, "course": ["in", course_ids]},
            fields=["name", "course", "instructor_name", "room", "schedule_date", "from_time", "to_time"],
            order_by="schedule_date asc, from_time asc",
        )
        if section and course_ids
        else []
    )
    schedule_course = {s.name: s.course for s in schedules}

    attendance = {}
    for row in frappe.get_all(
        "Student Attendance",
        filters={"student": student_id, "docstatus": 1, "course_schedule": ["is", "set"]},
        fields=["course_schedule", "status"],
    ):
        course = schedule_course.get(row.course_schedule)
        if course:
            stat = attendance.setdefault(course, {"present": 0, "total": 0})
            stat["total"] += 1
            stat["present"] += row.status == "Present"

    now = frappe.utils.now_datetime()
    today_str, now_time = str(now.date()), now.strftime("%H:%M")
    courses = []
    for course_id in course_ids:
        course = frappe.db.get_value(
            "Course", course_id, ["name", "course_name", "description", "department"], as_dict=True
        )
        if not course:
            continue

        rows = [s for s in schedules if s.course == course_id]
        upcoming = next(
            (s for s in rows if (str(s.schedule_date), _fmt_time(s.to_time)) >= (today_str, now_time)),
            None,
        )
        stat = attendance.get(course_id, {"present": 0, "total": 0})
        courses.append(
            {
                "course": course.name,
                "course_name": course.course_name or course.name,
                "description": course.description or "",
                "required": required.get(course_id, 0),
                "instructors": list(dict.fromkeys(s.instructor_name for s in rows if s.instructor_name)),
                "topics": _get_topics(course_id),
                "present": stat["present"],
                "total_classes": stat["total"],
                "attendance_pct": round(stat["present"] * 100.0 / stat["total"], 1) if stat["total"] else None,
                "next_class": {
                    "date": str(upcoming.schedule_date),
                    "from_time": _fmt_time(upcoming.from_time),
                    "to_time": _fmt_time(upcoming.to_time),
                    "room_name": frappe.db.get_value("Classroom", upcoming.room, "room_name") or upcoming.room or "",
                }
                if upcoming
                else None,
            }
        )

    return {
        "program": enrollment.program,
        "academic_year": enrollment.academic_year or "",
        "academic_term": enrollment.academic_term or "",
        "courses": courses,
    }


def _get_topics(course: str) -> list[dict]:
    rows = frappe.get_all(
        "Course Topic",
        filters={"parent": course, "parenttype": "Course"},
        fields=["topic", "topic_name"],
        order_by="idx asc",
    )
    return [
        {
            "name": r.topic,
            "topic_name": r.topic_name or r.topic,
            "description": frappe.db.get_value("Topic", r.topic, "description") or "",
        }
        for r in rows
    ]
