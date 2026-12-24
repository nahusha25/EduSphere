from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, getdate, nowdate, strip_html


def _fmt_time(t) -> str:
    s = str(t or "")
    parts = s.split(":")
    if len(parts) >= 2:
        return f"{parts[0].zfill(2)}:{parts[1].zfill(2)}"
    return s


def _to_minutes(t) -> int:
    s = str(t or "00:00:00")
    parts = s.split(":")
    h = int(parts[0]) if len(parts) > 0 and parts[0].isdigit() else 0
    m = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
    return h * 60 + m


def _normalize_time(t: str) -> str:
    s = (t or "").strip()
    if len(s) == 5:
        return f"{s}:00"
    return s


def _week_bounds(week_start: str | None = None):
    base = getdate(week_start) if week_start else getdate(nowdate())
    monday = add_days(base, -base.weekday())
    sunday = add_days(monday, 6)
    return str(monday), str(sunday)


def _find_conflicts(
    schedule_date: str,
    from_time: str,
    to_time: str,
    student_group: str,
    instructor: str,
    room: str,
    exclude_name: str | None = None,
) -> list[str]:
    conflicts = []
    req_start = _to_minutes(from_time)
    req_end = _to_minutes(to_time)
    if req_start >= req_end:
        return [_("To Time must be after From Time.")]

    day_schedules = frappe.get_all(
        "Course Schedule",
        filters={"schedule_date": schedule_date},
        fields=[
            "name",
            "student_group",
            "course",
            "instructor",
            "instructor_name",
            "room",
            "from_time",
            "to_time",
        ],
    )

    room_name_cache = {}

    def get_room_name(r_id):
        if not r_id:
            return ""
        if r_id not in room_name_cache:
            room_name_cache[r_id] = frappe.db.get_value("Classroom", r_id, "room_name") or r_id
        return room_name_cache[r_id]

    for cs in day_schedules:
        if exclude_name and cs.name == exclude_name:
            continue
        cs_start = _to_minutes(cs.from_time)
        cs_end = _to_minutes(cs.to_time)
        if not (req_start < cs_end and req_end > cs_start):
            continue

        ft = _fmt_time(cs.from_time)
        tt = _fmt_time(cs.to_time)
        c_name = frappe.db.get_value("Course", cs.course, "course_name") or cs.course

        if room and cs.room == room:
            r_label = get_room_name(room)
            conflicts.append(
                _("Room conflict: {0} is already booked by {1} ({2}, {3}–{4})").format(
                    r_label, cs.student_group, c_name, ft, tt
                )
            )

        if instructor and cs.instructor == instructor:
            inst_label = (
                cs.instructor_name
                or frappe.db.get_value("Instructor", instructor, "instructor_name")
                or instructor
            )
            conflicts.append(
                _("Instructor conflict: {0} is already teaching {1} to {2} at {3}–{4}").format(
                    inst_label, c_name, cs.student_group, ft, tt
                )
            )

        if student_group and cs.student_group == student_group:
            inst_label = cs.instructor_name or cs.instructor
            conflicts.append(
                _("Section conflict: {0} already has {1} with {2} at {3}–{4}").format(
                    student_group, c_name, inst_label, ft, tt
                )
            )

    # Check overlapping Assessment Plan (Exams) for the student group
    if student_group:
        exams = frappe.get_all(
            "Assessment Plan",
            filters={
                "student_group": student_group,
                "schedule_date": schedule_date,
                "docstatus": 1,
            },
            fields=["name", "assessment_name", "from_time", "to_time"],
        )
        for ex in exams:
            ex_start = _to_minutes(ex.from_time)
            ex_end = _to_minutes(ex.to_time)
            if req_start < ex_end and req_end > ex_start:
                conflicts.append(
                    _("Exam conflict: {0} has '{1}' scheduled at {2}–{3}").format(
                        student_group,
                        ex.assessment_name,
                        _fmt_time(ex.from_time),
                        _fmt_time(ex.to_time),
                    )
                )

    return conflicts


@frappe.whitelist(allow_guest=True)
def get_timetable(
    week_start: str | None = None,
    student_group: str | None = None,
    instructor: str | None = None,
    room: str | None = None,
):
    """Fetch weekly Course Schedules and Assessment Plans scoped by caller role."""
    from education.education.portal_api import _get_token_payload

    ctx = _get_token_payload()
    role = ctx.get("role")
    w_start, w_end = _week_bounds(week_start)

    cs_filters = {"schedule_date": ["between", [w_start, w_end]]}
    ex_filters = {"schedule_date": ["between", [w_start, w_end]], "docstatus": 1}

    if role == "student":
        sec = ctx.get("section")
        if not sec:
            return {"week_start": w_start, "week_end": w_end, "role": role, "schedules": [], "exams": []}
        cs_filters["student_group"] = sec
        ex_filters["student_group"] = sec
    elif role == "teacher":
        inst_id = ctx.get("profile_id")
        cs_filters["instructor"] = inst_id
        sg_names = frappe.get_all(
            "Student Group Instructor",
            filters={"instructor": inst_id, "parenttype": "Student Group"},
            pluck="parent",
        )
        if sg_names:
            ex_filters["student_group"] = ["in", sg_names]
        else:
            ex_filters["student_group"] = "__none__"
    elif role == "admin":
        if student_group and student_group != "All":
            cs_filters["student_group"] = student_group
            ex_filters["student_group"] = student_group
        if instructor and instructor != "All":
            cs_filters["instructor"] = instructor
            ex_filters["examiner"] = instructor
        if room and room != "All":
            cs_filters["room"] = room
            ex_filters["room"] = room
    else:
        frappe.throw(_("Unauthorized role"), exc=frappe.PermissionError)

    raw_schedules = frappe.get_all(
        "Course Schedule",
        filters=cs_filters,
        fields=[
            "name",
            "student_group",
            "course",
            "instructor",
            "instructor_name",
            "room",
            "schedule_date",
            "from_time",
            "to_time",
        ],
        order_by="schedule_date asc, from_time asc",
    )

    course_cache = {}
    room_cache = {}

    marked_schedules = set()
    marked_group_dates = set()
    student_schedule_att = {}
    student_group_date_att = {}

    if raw_schedules:
        sched_names = [s.name for s in raw_schedules]
        sched_groups = list({s.student_group for s in raw_schedules if s.student_group})
        if role == "teacher":
            marked_schedules = set(
                frappe.get_all(
                    "Student Attendance",
                    filters={"course_schedule": ["in", sched_names], "docstatus": ["<", 2]},
                    pluck="course_schedule",
                    order_by="creation desc",
                )
            )
            if sched_groups:
                for row in frappe.get_all(
                    "Student Attendance",
                    filters={
                        "student_group": ["in", sched_groups],
                        "date": ["between", [w_start, w_end]],
                        "course_schedule": ["in", ["", None]],
                        # Records created by an approved leave do not mean the class was marked
                        "leave_application": ["is", "not set"],
                        "docstatus": ["<", 2],
                    },
                    fields=["student_group", "date"],
                    order_by="creation desc",
                ):
                    marked_group_dates.add((row.student_group, str(row.date)))
        elif role == "student":
            student_id = ctx.get("profile_id")
            if student_id:
                for row in frappe.get_all(
                    "Student Attendance",
                    filters={
                        "student": student_id,
                        "date": ["between", [w_start, w_end]],
                        "docstatus": 1,
                    },
                    fields=["course_schedule", "student_group", "date", "status"],
                    order_by="creation desc",
                ):
                    if row.course_schedule:
                        student_schedule_att.setdefault(row.course_schedule, row.status)
                    else:
                        student_group_date_att.setdefault((row.student_group, str(row.date)), row.status)

    schedules = []
    for s in raw_schedules:
        if s.course not in course_cache:
            course_cache[s.course] = frappe.db.get_value("Course", s.course, "course_name") or s.course
        if s.room and s.room not in room_cache:
            room_cache[s.room] = frappe.db.get_value("Classroom", s.room, "room_name") or s.room

        r_name = room_cache.get(s.room, "")
        c_full = course_cache[s.course]
        sched_date_str = str(s.schedule_date)
        att_marked = False
        att_status = ""
        if role == "teacher":
            att_marked = (s.name in marked_schedules) or ((s.student_group, sched_date_str) in marked_group_dates)
        elif role == "student":
            att_status = student_schedule_att.get(s.name) or student_group_date_att.get((s.student_group, sched_date_str), "")
            att_marked = bool(att_status)

        schedules.append(
            {
                "name": s.name,
                "entry_type": "class",
                "student_group": s.student_group,
                "course": s.course,
                "course_name": c_full,
                "instructor": s.instructor,
                "instructor_name": s.instructor_name or s.instructor,
                "room": s.room,
                "room_name": r_name,
                "is_lab": "LAB" in r_name.upper(),
                "schedule_date": sched_date_str,
                "from_time": _fmt_time(s.from_time),
                "to_time": _fmt_time(s.to_time),
                "attendance_marked": att_marked,
                "attendance_status": att_status,
            }
        )

    raw_exams = frappe.get_all(
        "Assessment Plan",
        filters=ex_filters,
        fields=[
            "name",
            "assessment_name",
            "student_group",
            "course",
            "room",
            "examiner_name",
            "schedule_date",
            "from_time",
            "to_time",
            "maximum_assessment_score",
        ],
        order_by="schedule_date asc, from_time asc",
    )
    exams = []
    for ex in raw_exams:
        if ex.course not in course_cache:
            course_cache[ex.course] = frappe.db.get_value("Course", ex.course, "course_name") or ex.course
        if ex.room and ex.room not in room_cache:
            room_cache[ex.room] = frappe.db.get_value("Classroom", ex.room, "room_name") or ex.room
        exams.append(
            {
                "name": ex.name,
                "entry_type": "exam",
                "assessment_name": ex.assessment_name,
                "student_group": ex.student_group,
                "course": ex.course,
                "course_name": course_cache[ex.course],
                "room": ex.room or "",
                "room_name": room_cache.get(ex.room, "") if ex.room else "",
                "examiner_name": ex.examiner_name or "",
                "schedule_date": str(ex.schedule_date),
                "from_time": _fmt_time(ex.from_time) or "09:00",
                "to_time": _fmt_time(ex.to_time) or "12:00",
                "maximum_assessment_score": ex.maximum_assessment_score,
            }
        )

    return {
        "week_start": w_start,
        "week_end": w_end,
        "role": role,
        "schedules": schedules,
        "exams": exams,
    }


def _require_timetable_manager() -> dict:
    from education.education.portal_api import _get_token_payload

    ctx = _get_token_payload()
    if ctx.get("role") not in ("admin", "teacher"):
        frappe.throw(
            _("Access denied: Admin or Teacher role required"),
            exc=frappe.PermissionError,
        )
    return ctx


@frappe.whitelist(allow_guest=True)
def get_timetable_options():
    """Dropdown options for timetable filters & create/edit modal (Admin & Teacher)."""
    ctx = _require_timetable_manager()

    sections = frappe.get_all(
        "Student Group",
        fields=["name", "student_group_name", "program"],
        order_by="student_group_name asc",
    )

    courses_by_program = {}
    for p in frappe.get_all("Program", pluck="name"):
        p_doc = frappe.get_doc("Program", p)
        courses_by_program[p] = [
            {
                "name": pc.course,
                "course_name": frappe.db.get_value("Course", pc.course, "course_name") or pc.course,
            }
            for pc in p_doc.courses
        ]

    all_courses = frappe.get_all(
        "Course", fields=["name", "course_name"], order_by="course_name asc"
    )
    if ctx.get("role") == "teacher":
        instructors = frappe.get_all(
            "Instructor",
            filters={"name": ctx["profile_id"]},
            fields=["name", "instructor_name"],
            order_by="instructor_name asc",
        )
    else:
        instructors = frappe.get_all(
            "Instructor", fields=["name", "instructor_name"], order_by="instructor_name asc"
        )
    rooms = frappe.get_all(
        "Classroom",
        fields=["name", "room_name", "room_number", "seating_capacity"],
        order_by="room_name asc",
    )
    for r in rooms:
        r["is_lab"] = "LAB" in (r.get("room_name") or "").upper()

    return {
        "sections": sections,
        "courses_by_program": courses_by_program,
        "all_courses": all_courses,
        "instructors": instructors,
        "rooms": rooms,
        "current_instructor": ctx["profile_id"] if ctx.get("role") == "teacher" else "",
    }


@frappe.whitelist(allow_guest=True)
def validate_timetable_slot(
    schedule_date: str,
    from_time: str,
    to_time: str,
    student_group: str = "",
    instructor: str = "",
    room: str = "",
    exclude_name: str | None = None,
):
    """Live conflict check endpoint for Timetable Modal (Admin & Teacher)."""
    ctx = _require_timetable_manager()
    if ctx.get("role") == "teacher":
        instructor = ctx["profile_id"]
    conflicts = _find_conflicts(
        schedule_date=schedule_date,
        from_time=_normalize_time(from_time),
        to_time=_normalize_time(to_time),
        student_group=student_group,
        instructor=instructor,
        room=room,
        exclude_name=exclude_name,
    )
    return {"has_conflicts": bool(conflicts), "conflicts": conflicts}


@frappe.whitelist(allow_guest=True)
def save_course_schedule(
    student_group: str,
    course: str,
    instructor: str,
    room: str,
    schedule_date: str,
    from_time: str,
    to_time: str,
    schedule_id: str | None = None,
):
    """Create or update a Course Schedule with Room/Instructor/Section conflict checks."""
    ctx = _require_timetable_manager()
    if ctx.get("role") == "teacher":
        instructor = ctx["profile_id"]
        if schedule_id and frappe.db.exists("Course Schedule", schedule_id):
            owner_instructor = frappe.db.get_value("Course Schedule", schedule_id, "instructor")
            if owner_instructor != ctx["profile_id"]:
                frappe.throw(
                    _("You can only edit your own scheduled classes."),
                    exc=frappe.PermissionError,
                )
    prev_user = frappe.session.user
    frappe.set_user(ctx["user"])
    try:
        return _save_course_schedule_impl(
            student_group, course, instructor, room, schedule_date, from_time, to_time, schedule_id
        )
    finally:
        frappe.set_user(prev_user)


def _save_course_schedule_impl(
    student_group: str,
    course: str,
    instructor: str,
    room: str,
    schedule_date: str,
    from_time: str,
    to_time: str,
    schedule_id: str | None = None,
):
    if not all([student_group, course, instructor, room, schedule_date, from_time, to_time]):
        frappe.throw(_("All fields (Section, Course, Instructor, Room, Date, From Time, To Time) are required."))

    norm_from = _normalize_time(from_time)
    norm_to = _normalize_time(to_time)

    conflicts = _find_conflicts(
        schedule_date=schedule_date,
        from_time=norm_from,
        to_time=norm_to,
        student_group=student_group,
        instructor=instructor,
        room=room,
        exclude_name=schedule_id,
    )
    if conflicts:
        frappe.throw(conflicts[0], exc=frappe.ValidationError)

    try:
        if schedule_id and frappe.db.exists("Course Schedule", schedule_id):
            doc = frappe.get_doc("Course Schedule", schedule_id)
            doc.student_group = student_group
            doc.course = course
            doc.instructor = instructor
            doc.room = room
            doc.schedule_date = schedule_date
            doc.from_time = norm_from
            doc.to_time = norm_to
            doc.save(ignore_permissions=True)
        else:
            doc = frappe.get_doc(
                {
                    "doctype": "Course Schedule",
                    "student_group": student_group,
                    "course": course,
                    "instructor": instructor,
                    "room": room,
                    "schedule_date": schedule_date,
                    "from_time": norm_from,
                    "to_time": norm_to,
                }
            )
            doc.insert(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        frappe.db.rollback()
        frappe.throw(str(e), exc=frappe.ValidationError)

    return {"name": doc.name, "title": doc.title}


@frappe.whitelist(allow_guest=True)
def delete_course_schedule(schedule_id: str):
    """Delete a Course Schedule."""
    ctx = _require_timetable_manager()
    if not frappe.db.exists("Course Schedule", schedule_id):
        frappe.throw(_("Course Schedule '{0}' not found.").format(schedule_id))
    if ctx.get("role") == "teacher":
        owner_instructor = frappe.db.get_value("Course Schedule", schedule_id, "instructor")
        if owner_instructor != ctx["profile_id"]:
            frappe.throw(
                _("You can only delete your own scheduled classes."),
                exc=frappe.PermissionError,
            )
    prev_user = frappe.session.user
    frappe.set_user(ctx["user"])
    try:
        frappe.delete_doc("Course Schedule", schedule_id, ignore_permissions=True)
        frappe.db.commit()
    finally:
        frappe.set_user(prev_user)
    return {"ok": True}


@frappe.whitelist(allow_guest=True)
def generate_semester_timetable(
    source_week_start: str | None = None,
    target_start_date: str | None = None,
    target_end_date: str | None = None,
    student_group: str = "All",
):
    """Copy a source Mon-Fri timetable pattern across a date range (skipping weekends, holidays, and overlaps)."""
    from education.education.portal_api import _require_role

    ctx = _require_role("admin")
    src_mon, src_sun = _week_bounds(source_week_start)
    if not target_start_date:
        target_start_date = str(add_days(src_mon, 7))
    if not target_end_date:
        settings = frappe.get_single("Education Settings")
        term_end = (
            frappe.db.get_value("Academic Term", settings.current_academic_term, "term_end_date")
            if settings.current_academic_term
            else None
        )
        target_end_date = str(term_end or add_days(src_mon, 28))

    start_dt = getdate(target_start_date)
    end_dt = getdate(target_end_date)
    if end_dt < start_dt:
        frappe.throw(_("End date must be on or after start date."))
    if (end_dt - start_dt).days > 180:
        frappe.throw(_("Date range cannot exceed 180 days at once."))

    src_filters = {"schedule_date": ["between", [str(src_mon), str(src_sun)]]}
    if student_group and student_group != "All":
        src_filters["student_group"] = student_group

    src_rows = frappe.get_all(
        "Course Schedule",
        filters=src_filters,
        fields=[
            "student_group",
            "course",
            "instructor",
            "room",
            "schedule_date",
            "from_time",
            "to_time",
            "class_schedule_color",
        ],
        order_by="schedule_date asc, from_time asc",
    )
    if not src_rows:
        frappe.throw(_("No classes found in the source week ({0} to {1}) to copy.").format(src_mon, src_sun))

    # Group template slots by weekday (0=Mon .. 4=Fri)
    by_weekday: dict[int, list] = {}
    for r in src_rows:
        wd = getdate(r.schedule_date).weekday()
        if wd < 5:
            by_weekday.setdefault(wd, []).append(r)

    from education.education.portal_fees import get_school_company

    # Load holiday dates safely if a default Holiday List exists
    holiday_dates = set()
    try:
        hl_name = frappe.db.get_value("Company", get_school_company(), "default_holiday_list")
        if not hl_name:
            hl_list = frappe.get_all("Holiday List", limit_page_length=1, pluck="name", order_by="creation desc")
            hl_name = hl_list[0] if hl_list else None
        if hl_name:
            for h in frappe.get_all(
                "Holiday",
                filters={"parent": hl_name, "holiday_date": ["between", [str(start_dt), str(end_dt)]]},
                pluck="holiday_date",
            ):
                holiday_dates.add(str(h))
    except Exception:
        pass

    created = 0
    skipped = 0
    holidays_skipped = 0
    skip_reason = ""
    prev_user = frappe.session.user
    frappe.set_user(ctx["user"])
    try:
        cursor = start_dt
        while cursor <= end_dt:
            wd = cursor.weekday()
            cur_str = str(cursor)
            if wd < 5:
                if cur_str in holiday_dates:
                    holidays_skipped += 1
                else:
                    for tpl in by_weekday.get(wd, []):
                        exists = frappe.db.exists(
                            "Course Schedule",
                            {
                                "student_group": tpl.student_group,
                                "schedule_date": cur_str,
                                "from_time": tpl.from_time,
                            },
                        )
                        if exists:
                            skipped += 1
                            continue
                        try:
                            frappe.get_doc(
                                {
                                    "doctype": "Course Schedule",
                                    "student_group": tpl.student_group,
                                    "course": tpl.course,
                                    "instructor": tpl.instructor,
                                    "room": tpl.room,
                                    "schedule_date": cur_str,
                                    "from_time": tpl.from_time,
                                    "to_time": tpl.to_time,
                                    "class_schedule_color": tpl.class_schedule_color or "blue",
                                }
                            ).insert(ignore_permissions=True)
                            created += 1
                        except Exception as e:
                            # Counted rather than raised, so one clash does not stop the run
                            skip_reason = skip_reason or strip_html(str(e))
                            frappe.clear_messages()
                            skipped += 1
            cursor += timedelta(days=1)
        frappe.db.commit()
    finally:
        frappe.set_user(prev_user)

    return {
        "created": created,
        "skipped": skipped,
        "skip_reason": skip_reason,
        "holidays_skipped": holidays_skipped,
        "start_date": str(start_dt),
        "end_date": str(end_dt),
    }
