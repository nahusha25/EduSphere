from contextlib import contextmanager

import frappe


@contextmanager
def _sync_guard(key: str):
    """Prevent recursive doc_event loops when syncing Student/Instructor/Employee <-> User."""
    active = getattr(frappe.flags, "edu_portal_sync_active", None)
    if active is None:
        active = set()
        frappe.flags.edu_portal_sync_active = active
    if key in active:
        yield False
        return
    active.add(key)
    try:
        yield True
    finally:
        active.discard(key)


def _is_sync_active(key: str) -> bool:
    active = getattr(frappe.flags, "edu_portal_sync_active", None)
    return bool(active and key in active)


def _valid_gender(gender: str | None) -> str | None:
    if gender and frappe.db.exists("Gender", gender):
        return gender
    return None


def _norm_str(val) -> str:
    return (str(val) if val is not None else "").strip()


def _norm_date(val) -> str:
    return str(val) if val else ""


def _split_full_name(full_name: str) -> tuple[str, str]:
    parts = (full_name or "").strip().split(" ", 1)
    first_name = parts[0] if parts else ""
    last_name = parts[1] if len(parts) > 1 else ""
    return first_name, last_name


def _user_roles(user: str) -> set[str]:
    return set(
        frappe.get_all("Has Role", filters={"parent": user, "parenttype": "User"}, pluck="role")
    )


def _resolve_instructor_user(doc) -> str | None:
    """Find the User account linked to an Instructor via Employee or Instructor role + name."""
    if doc.employee and frappe.db.exists("Employee", doc.employee):
        emp_user = frappe.db.get_value("Employee", doc.employee, "user_id")
        if emp_user and frappe.db.exists("User", emp_user):
            return emp_user

    prev = doc.get_doc_before_save() if hasattr(doc, "get_doc_before_save") else None
    candidate_names = [n for n in [doc.instructor_name, prev.instructor_name if prev else None] if n]
    if not candidate_names:
        return None

    instructor_users = frappe.get_all(
        "Has Role",
        filters={"role": "Instructor", "parenttype": "User"},
        pluck="parent",
        order_by="parent asc",
    )
    if instructor_users:
        matched = frappe.get_all(
            "User",
            filters={"name": ["in", instructor_users], "full_name": ["in", candidate_names]},
            pluck="name",
            order_by="modified desc",
            limit_page_length=1,
        )
        if matched:
            return matched[0]

    # Names are not unique. Never hand the Instructor role to a student or an admin
    # just because they share the instructor's name.
    for user in frappe.get_all(
        "User",
        filters={"full_name": doc.instructor_name},
        pluck="name",
        order_by="modified desc",
    ):
        if user not in ("Administrator", "Guest") and not _user_roles(user).intersection(
            {"Student", "Guardian", "System Manager", "Education Manager", "Academics User"}
        ):
            return user
    return None


def _resolve_user_instructor(user_doc) -> str | None:
    """Find the Instructor linked to a User via Employee.user_id or full_name."""
    emp_name = frappe.db.get_value(
        "Employee",
        {"user_id": user_doc.name},
        "name",
        order_by="modified desc",
    )
    if emp_name:
        inst = frappe.db.get_value(
            "Instructor",
            {"employee": emp_name},
            "name",
            order_by="modified desc",
        )
        if inst:
            return inst

    # Matching by name is only safe for people who are actually instructors
    if not any(r.role == "Instructor" for r in user_doc.get("roles") or []):
        return None

    prev = user_doc.get_doc_before_save() if hasattr(user_doc, "get_doc_before_save") else None
    candidate_names = [n for n in [user_doc.full_name, prev.full_name if prev else None] if n]
    for name in candidate_names:
        inst = frappe.db.get_value(
            "Instructor",
            {"instructor_name": name},
            "name",
            order_by="modified desc",
        )
        if inst:
            return inst
    return None


def sync_student_to_user(doc, method=None):
    """Sync Student profile fields (photo, name, mobile, gender, DOB, enabled) to User and Student Group."""
    with _sync_guard(f"Student:{doc.name}") as entered:
        if not entered:
            return

        # Keep Student Group Student.student_name in sync
        if doc.student_name:
            sg_rows = frappe.get_all(
                "Student Group Student",
                filters={"student": doc.name, "parenttype": "Student Group"},
                fields=["name", "student_name"],
                order_by="creation asc",
            )
            for row in sg_rows:
                if row.student_name != doc.student_name:
                    frappe.db.set_value(
                        "Student Group Student",
                        row.name,
                        "student_name",
                        doc.student_name,
                        update_modified=False,
                    )

        user_id = doc.user or doc.student_email_id
        if not user_id or not frappe.db.exists("User", user_id):
            return
        if _is_sync_active(f"User:{user_id}"):
            return

        user_doc = frappe.get_doc("User", user_id)
        changed = False

        desired_first = _norm_str(doc.first_name) or user_doc.first_name
        desired_middle = _norm_str(doc.middle_name)
        desired_last = _norm_str(doc.last_name)
        desired_image = _norm_str(doc.image)
        desired_mobile = _norm_str(doc.student_mobile_number)
        desired_gender = _valid_gender(doc.gender)
        desired_dob = doc.date_of_birth or None
        desired_enabled = 1 if doc.enabled else 0

        if _norm_str(user_doc.first_name) != desired_first:
            user_doc.first_name = desired_first
            changed = True
        if _norm_str(user_doc.middle_name) != desired_middle:
            user_doc.middle_name = desired_middle
            changed = True
        if _norm_str(user_doc.last_name) != desired_last:
            user_doc.last_name = desired_last
            changed = True
        if _norm_str(user_doc.user_image) != desired_image:
            user_doc.user_image = desired_image
            changed = True
        if _norm_str(user_doc.mobile_no) != desired_mobile:
            user_doc.mobile_no = desired_mobile
            changed = True
        if (user_doc.gender or None) != desired_gender:
            user_doc.gender = desired_gender
            changed = True
        if _norm_date(user_doc.birth_date) != _norm_date(desired_dob):
            user_doc.birth_date = desired_dob
            changed = True
        if int(user_doc.enabled or 0) != desired_enabled:
            user_doc.enabled = desired_enabled
            changed = True

        if desired_enabled and not any(r.role == "Student" for r in user_doc.roles):
            user_doc.append("roles", {"role": "Student"})
            changed = True

        if changed:
            user_doc.save(ignore_permissions=True)


def sync_instructor_to_linked(doc, method=None):
    """Sync Instructor profile fields (photo, name, gender, department, status) to Employee, User, and Course Schedule."""
    with _sync_guard(f"Instructor:{doc.name}") as entered:
        if not entered:
            return

        # Keep Course Schedule.instructor_name in sync
        if doc.instructor_name:
            scheds = frappe.get_all(
                "Course Schedule",
                filters={"instructor": doc.name},
                fields=["name", "instructor_name"],
                order_by="creation asc",
            )
            for s in scheds:
                if s.instructor_name != doc.instructor_name:
                    frappe.db.set_value(
                        "Course Schedule",
                        s.name,
                        "instructor_name",
                        doc.instructor_name,
                        update_modified=False,
                    )

        # Sync to linked Employee if present
        if doc.employee and frappe.db.exists("Employee", doc.employee) and not _is_sync_active(f"Employee:{doc.employee}"):
            emp = frappe.get_doc("Employee", doc.employee)
            emp_changed = False
            desired_image = _norm_str(doc.image)
            desired_gender = _valid_gender(doc.gender)
            desired_status = "Active" if doc.status == "Active" else "Left"
            if _norm_str(emp.image) != desired_image:
                emp.image = desired_image
                emp_changed = True
            if desired_gender and (emp.gender or None) != desired_gender:
                emp.gender = desired_gender
                emp_changed = True
            if doc.department and (emp.department or None) != doc.department:
                emp.department = doc.department
                emp_changed = True
            if emp.status != desired_status:
                emp.status = desired_status
                emp_changed = True
            if emp_changed:
                emp.save(ignore_permissions=True)

        # Sync to linked User
        user_id = _resolve_instructor_user(doc)
        if not user_id or not frappe.db.exists("User", user_id):
            return
        if _is_sync_active(f"User:{user_id}"):
            return

        user_doc = frappe.get_doc("User", user_id)
        changed = False

        fn, ln = _split_full_name(doc.instructor_name)
        desired_image = _norm_str(doc.image)
        desired_gender = _valid_gender(doc.gender)
        desired_enabled = 1 if doc.status == "Active" else 0

        if fn and _norm_str(user_doc.first_name) != fn:
            user_doc.first_name = fn
            changed = True
        if _norm_str(user_doc.last_name) != ln:
            user_doc.last_name = ln
            changed = True
        if _norm_str(user_doc.user_image) != desired_image:
            user_doc.user_image = desired_image
            changed = True
        if (user_doc.gender or None) != desired_gender:
            user_doc.gender = desired_gender
            changed = True
        if int(user_doc.enabled or 0) != desired_enabled:
            user_doc.enabled = desired_enabled
            changed = True

        if desired_enabled and not any(r.role == "Instructor" for r in user_doc.roles):
            user_doc.append("roles", {"role": "Instructor"})
            changed = True

        if changed:
            user_doc.save(ignore_permissions=True)


def sync_employee_to_instructor(doc, method=None):
    """Sync Employee updates (photo, name, gender, department, status) to linked Instructor."""
    with _sync_guard(f"Employee:{doc.name}") as entered:
        if not entered:
            return

        inst_names = frappe.get_all(
            "Instructor",
            filters={"employee": doc.name},
            pluck="name",
            order_by="modified desc",
        )
        for inst_name in inst_names:
            if _is_sync_active(f"Instructor:{inst_name}"):
                continue
            inst = frappe.get_doc("Instructor", inst_name)
            changed = False
            desired_image = _norm_str(doc.image)
            desired_gender = _valid_gender(doc.gender)
            desired_status = "Active" if doc.status == "Active" else "Left"

            if _norm_str(inst.image) != desired_image:
                inst.image = desired_image
                changed = True
            if (inst.gender or None) != desired_gender:
                inst.gender = desired_gender
                changed = True
            if doc.department and (inst.department or None) != doc.department:
                inst.department = doc.department
                changed = True
            if inst.status != desired_status:
                inst.status = desired_status
                changed = True
            if doc.employee_name and _norm_str(inst.instructor_name) != _norm_str(doc.employee_name):
                inst.instructor_name = doc.employee_name
                changed = True

            if changed:
                inst.save(ignore_permissions=True)


def sync_user_to_profiles(doc, method=None):
    """Sync User updates in Desk (photo, name, mobile, gender, DOB, enabled) back to Student / Instructor / Employee."""
    with _sync_guard(f"User:{doc.name}") as entered:
        if not entered:
            return

        # 1. Sync to linked Student(s)
        student_names = frappe.get_all(
            "Student",
            filters={"user": doc.name},
            pluck="name",
            order_by="modified desc",
        )
        if not student_names:
            student_names = frappe.get_all(
                "Student",
                filters={"student_email_id": doc.name},
                pluck="name",
                order_by="modified desc",
            )

        for st_name in student_names:
            if _is_sync_active(f"Student:{st_name}"):
                continue
            st = frappe.get_doc("Student", st_name)
            changed = False

            desired_first = _norm_str(doc.first_name) or st.first_name
            desired_middle = _norm_str(doc.middle_name)
            desired_last = _norm_str(doc.last_name)
            desired_image = _norm_str(doc.user_image)
            desired_mobile = _norm_str(doc.mobile_no)
            desired_gender = _valid_gender(doc.gender)
            desired_dob = doc.birth_date or None
            desired_enabled = 1 if doc.enabled else 0

            if not st.user:
                st.user = doc.name
                changed = True
            if _norm_str(st.first_name) != desired_first:
                st.first_name = desired_first
                changed = True
            if _norm_str(st.middle_name) != desired_middle:
                st.middle_name = desired_middle
                changed = True
            if _norm_str(st.last_name) != desired_last:
                st.last_name = desired_last
                changed = True
            if _norm_str(st.image) != desired_image:
                st.image = desired_image
                changed = True
            if _norm_str(st.student_mobile_number) != desired_mobile:
                st.student_mobile_number = desired_mobile
                changed = True
            if (st.gender or None) != desired_gender:
                st.gender = desired_gender
                changed = True
            if _norm_date(st.date_of_birth) != _norm_date(desired_dob):
                st.date_of_birth = desired_dob
                changed = True
            if int(st.enabled or 0) != desired_enabled:
                st.enabled = desired_enabled
                changed = True

            if changed:
                st.save(ignore_permissions=True)

        # 2. Sync to linked Employee
        emp_names = frappe.get_all(
            "Employee",
            filters={"user_id": doc.name},
            pluck="name",
            order_by="modified desc",
        )
        for emp_name in emp_names:
            if _is_sync_active(f"Employee:{emp_name}"):
                continue
            emp = frappe.get_doc("Employee", emp_name)
            emp_changed = False
            desired_image = _norm_str(doc.user_image)
            desired_gender = _valid_gender(doc.gender)
            if _norm_str(emp.image) != desired_image:
                emp.image = desired_image
                emp_changed = True
            if desired_gender and (emp.gender or None) != desired_gender:
                emp.gender = desired_gender
                emp_changed = True
            if emp_changed:
                emp.save(ignore_permissions=True)

        # 3. Sync to linked Instructor
        inst_name = _resolve_user_instructor(doc)
        if inst_name and not _is_sync_active(f"Instructor:{inst_name}"):
            inst = frappe.get_doc("Instructor", inst_name)
            inst_changed = False
            desired_image = _norm_str(doc.user_image)
            desired_gender = _valid_gender(doc.gender)
            desired_status = "Active" if doc.enabled else "Left"

            if _norm_str(inst.image) != desired_image:
                inst.image = desired_image
                inst_changed = True
            if (inst.gender or None) != desired_gender:
                inst.gender = desired_gender
                inst_changed = True
            if inst.status != desired_status:
                inst.status = desired_status
                inst_changed = True
            if doc.full_name and _norm_str(inst.instructor_name) != _norm_str(doc.full_name):
                inst.instructor_name = doc.full_name
                inst_changed = True

            if inst_changed:
                inst.save(ignore_permissions=True)
