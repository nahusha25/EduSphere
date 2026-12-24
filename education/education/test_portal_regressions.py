# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase
from frappe.utils import add_days, today

from education.education import (
    portal_academics,
    portal_admissions,
    portal_api,
    portal_attendance,
    portal_fees,
    portal_notices,
    portal_sync,
    portal_timetable,
)
from education.patches.v16_0 import copy_rooms_to_classrooms

ADMIN = {"role": "admin", "user": "Administrator", "profile_id": "Administrator", "image": ""}
STUDENT = {"role": "student", "user": "s@example.com", "profile_id": "STU-X", "image": "/private/files/me.png"}


def as_user(ctx):
    """Run portal endpoints as the given portal identity, without a real token."""
    return patch.object(portal_api, "_get_token_payload", lambda *a, **k: ctx)


def make_user(email, *roles, full_name="Regression Person"):
    if frappe.db.exists("User", email):
        frappe.delete_doc("User", email, force=1, ignore_permissions=True)
    first, _sep, last = full_name.partition(" ")
    doc = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": first,
            "last_name": last,
            "send_welcome_email": 0,
            "roles": [{"role": r} for r in roles],
        }
    )
    doc.flags.ignore_password_policy = True
    return doc.insert(ignore_permissions=True)


class TestPortalRegressions(FrappeTestCase):
    def tearDown(self):
        frappe.set_user("Administrator")
        frappe.db.rollback()

    def test_students_cannot_read_other_private_files(self):
        with as_user(STUDENT), self.assertRaises(frappe.PermissionError):
            portal_api.get_profile_image(file_url="/private/files/payroll.xlsx")

    def test_administrator_signs_in_as_admin(self):
        self.assertEqual(portal_api._build_user_payload("Administrator")["role"], "admin")

    def test_login_of_another_role_is_not_reused(self):
        make_user("regress-teacher@example.com", "Instructor")
        with self.assertRaises(frappe.ValidationError):
            portal_academics.ensure_email_available_for("regress-teacher@example.com", "Student")
        portal_academics.ensure_email_available_for("regress-teacher@example.com", "Instructor")
        portal_academics.ensure_email_available_for("regress-new@example.com", "Student")

    def test_instructor_name_never_matches_a_student(self):
        make_user("regress-student@example.com", "Student", full_name="Regression Namesake")
        doc = frappe.new_doc("Instructor", instructor_name="Regression Namesake")
        self.assertIsNone(portal_sync._resolve_instructor_user(doc))

    def test_only_notices_can_be_deleted(self):
        note = frappe.get_doc({"doctype": "Note", "title": "Regression private note", "content": "keep"}).insert()
        with as_user(ADMIN), self.assertRaises(frappe.ValidationError):
            portal_notices.delete_notice(note.name)
        self.assertTrue(frappe.db.exists("Note", note.name))

    def test_attendance_is_refused_for_future_dates(self):
        with (
            as_user(ADMIN),
            patch.object(portal_attendance, "_ensure_teacher_section_access"),
            self.assertRaisesRegex(frappe.ValidationError, "future date"),
        ):
            portal_attendance.mark_batch_attendance(
                student_group="ANY", date=add_days(today(), 1), entries=[{"student": "X", "status": "Present"}]
            )

    def test_tracking_needs_the_matching_email(self):
        row = frappe._dict(
            name="APP-1",
            title="A B",
            program="BCA",
            academic_year="2026-27",
            application_date="2026-12-01",
            application_status="Applied",
        )
        with patch.object(frappe.db, "get_value", return_value=row) as get_value:
            result = portal_admissions.track_application("APP-1 ", "Me@Example.com")
        self.assertEqual(result["application_status"], "Applied")
        self.assertEqual(
            get_value.call_args.args[1], {"name": "APP-1", "student_email_id": "me@example.com"}
        )
        with self.assertRaises(frappe.ValidationError):
            portal_admissions.track_application("NO-SUCH-APP", "me@example.com")

    def test_payment_amount_limits(self):
        invoice = frappe._dict(docstatus=1, outstanding_amount=1000)
        with (
            as_user(ADMIN),
            patch.object(frappe.db, "exists", return_value=True),
            patch.object(frappe, "get_doc", return_value=invoice),
            patch.object(portal_fees, "_create_and_submit_payment_entry") as pay,
        ):
            for bad in (0, -5, 1000.5):
                with self.assertRaises(frappe.ValidationError):
                    portal_fees.record_admin_payment("INV-1", amount=bad)
            with self.assertRaises(frappe.ValidationError):
                portal_fees.record_admin_payment("INV-1", payment_date=add_days(today(), 1))
        pay.assert_not_called()

    def test_payment_uses_the_invoice_company(self):
        with patch.object(portal_fees, "get_school_company", return_value="Some Other Company"):
            self.assertEqual(portal_fees._get_company_context("Invoice Co")[0], "Invoice Co")
            self.assertEqual(portal_fees._get_company_context()[0], "Some Other Company")

    def test_rooms_added_in_the_portal_can_be_scheduled(self):
        with as_user(ADMIN), patch.object(frappe.db, "commit"):
            room = portal_academics.save_room("Regression Room", seating_capacity=30)
            listed = {r["name"] for r in portal_academics.get_academics_rooms()["rooms"]}
            offered = {r["name"] for r in portal_timetable.get_timetable_options()["rooms"]}
        self.assertIn(room["name"], listed)
        self.assertIn(room["name"], offered)
        # The class form must offer the same records that a class links to
        self.assertTrue(frappe.db.exists(frappe.get_meta("Course Schedule").get_options("room"), room["name"]))

    def test_older_rooms_are_copied_and_classes_keep_their_room(self):
        rooms = [
            frappe.get_doc(
                {"doctype": "Room", "room_name": "Regression Old Room", "room_number": "9", "seating_capacity": "40"}
            ).insert(ignore_permissions=True)
            for _copy in range(2)
        ]
        schedule = frappe.new_doc("Course Schedule")
        schedule.update({"name": "REGRESSION-CLASS", "room": rooms[0].name})
        schedule.db_insert()
        for _run in range(2):  # running it again must not fail or duplicate
            copy_rooms_to_classrooms.execute()
        copied = frappe.get_all("Classroom", {"room_name": ["like", "Regression Old Room%"]}, pluck="seating_capacity")
        self.assertEqual(copied, [40, 40])
        self.assertEqual(frappe.db.get_value("Course Schedule", schedule.name, "room"), "Regression Old Room")
