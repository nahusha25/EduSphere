# Copyright (c) 2026, Frappe Technologies Pvt. Ltd. and Contributors
# See license.txt

from unittest.mock import patch

import frappe
from frappe.tests.utils import FrappeTestCase

from education.education import portal_hall_tickets as ht


class TestPortalHallTickets(FrappeTestCase):
    def setUp(self):
        self.student_id = "TEST-STU-0001"
        self.student_name = "Test Student"
        self.program = "TEST-PROG"
        self.ay = "2026-27"
        self.sig = ht._sign_hall_ticket(self.student_id, self.program, self.ay)
        self.token = ht._make_verify_token(self.student_id, self.sig)

        self.base_cfg = {
            "program": self.program,
            "exam_title": "Semester End Examination — Fall 2026",
            "session_label": "Morning",
            "start_time": "09:30",
            "end_time": "12:30",
            "venue": "Main Examination Block",
            "released": True,
            "allow_unpaid": False,
            "allowed_unpaid_students": [],
            "enforce_attendance": True,
            "min_attendance_pct": 75.0,
            "exam_schedule": [
                {
                    "course": "CS-101",
                    "date": "2026-12-23",
                    "time_slot": "09:30 AM – 12:30 PM",
                    "room": "Room 101",
                }
            ],
        }
        self.paid_fee = {
            "fee_status": "Paid",
            "is_paid": True,
            "total_billed": 10000.0,
            "paid_amount": 10000.0,
            "outstanding_amount": 0.0,
            "latest_invoice": "INV-001",
        }
        self.unpaid_fee = {
            "fee_status": "Not Paid",
            "is_paid": False,
            "total_billed": 10000.0,
            "paid_amount": 0.0,
            "outstanding_amount": 10000.0,
            "latest_invoice": "INV-002",
        }

    def _run_verify(self, token, *, cfg=None, fee=None, att=(90.0, 9, 10), student_exists=True):
        cfg = self.base_cfg if cfg is None else cfg
        fee = self.paid_fee if fee is None else fee

        def fake_get_value(doctype, filters=None, fieldname=None, *args, **kwargs):
            if doctype == "Student":
                if not student_exists:
                    return None
                return frappe._dict(name=self.student_id, student_name=self.student_name, enabled=1)
            if doctype == "Program Enrollment":
                return self.program
            return None

        settings = frappe._dict(current_academic_year=self.ay, current_academic_term="Fall 2026")
        with (
            patch.object(ht.frappe.db, "get_value", side_effect=fake_get_value),
            patch.object(ht.frappe, "get_single", return_value=settings),
            patch.object(ht, "_get_program_config", return_value=cfg),
            patch.object(ht, "_get_student_fee_state", return_value=fee),
            patch.object(ht, "_get_student_attendance_pct", return_value=att),
            patch.object(ht.frappe.local, "request", None, create=True),
        ):
            return ht.verify_hall_ticket(token=token)

    def test_valid_token_and_no_private_fields(self):
        self.assertGreaterEqual(len(self.sig), 32)
        res = self._run_verify(self.token)
        self.assertTrue(res["valid"])
        expected_keys = {
            "valid",
            "student_name",
            "hall_ticket_no",
            "program",
            "exam_title",
            "exam_schedule",
        }
        self.assertEqual(set(res.keys()), expected_keys)
        self.assertEqual(res["student_name"], self.student_name)
        self.assertEqual(res["hall_ticket_no"], ht._hall_ticket_no(self.program, self.student_id))
        self.assertEqual(res["program"], self.program)
        self.assertEqual(res["exam_title"], self.base_cfg["exam_title"])
        self.assertEqual(res["exam_schedule"], self.base_cfg["exam_schedule"])
        for forbidden in ("email", "phone", "mobile", "fee", "fee_status", "attendance", "attendance_pct", "secret", "encryption_key"):
            self.assertNotIn(forbidden, res)

    def test_changed_token_rejected_generically(self):
        bad_sig = ("0" if self.sig[0] != "0" else "1") + self.sig[1:]
        bad_token = ht._make_verify_token(self.student_id, bad_sig)
        res = self._run_verify(bad_token)
        self.assertEqual(res, ht._INVALID_VERIFY_RESPONSE)

    def test_missing_and_malformed_token_rejected_generically(self):
        for bad in ("", None, "not-a-token", "abc.short", "abc." + "z" * 32):
            res = self._run_verify(bad)
            self.assertEqual(res, ht._INVALID_VERIFY_RESPONSE)

    def test_unreleased_ticket_rejected_generically(self):
        cfg = {**self.base_cfg, "released": False}
        res = self._run_verify(self.token, cfg=cfg)
        self.assertEqual(res, ht._INVALID_VERIFY_RESPONSE)

    def test_ineligible_student_fee_and_attendance_rejected_generically(self):
        res_unpaid = self._run_verify(self.token, fee=self.unpaid_fee)
        self.assertEqual(res_unpaid, ht._INVALID_VERIFY_RESPONSE)

        res_low_att = self._run_verify(self.token, fee=self.paid_fee, att=(50.0, 5, 10))
        self.assertEqual(res_low_att, ht._INVALID_VERIFY_RESPONSE)

    def test_admin_override_allows_verification(self):
        cfg = {**self.base_cfg, "allowed_unpaid_students": [self.student_id]}
        res = self._run_verify(self.token, cfg=cfg, fee=self.unpaid_fee, att=(40.0, 4, 10))
        self.assertTrue(res["valid"])
        self.assertEqual(res["hall_ticket_no"], ht._hall_ticket_no(self.program, self.student_id))

    def test_unknown_student_matches_generic_error(self):
        res = self._run_verify(self.token, student_exists=False)
        self.assertEqual(res, ht._INVALID_VERIFY_RESPONSE)

    def test_verify_code_derived_from_signature(self):
        self.assertEqual(
            ht._verify_code(self.program, self.student_id, self.ay),
            self.sig[:12].upper(),
        )

    def test_get_student_hall_ticket_returns_null_when_blocked(self):
        ctx = {
            "profile_id": self.student_id,
            "program": self.program,
            "full_name": self.student_name,
            "section": "A",
            "email": "private@example.com",
        }
        settings = frappe._dict(current_academic_year=self.ay, current_academic_term="Fall 2026")
        cfg_unreleased = {**self.base_cfg, "released": False}
        with (
            patch("education.education.portal_api._require_role", return_value=ctx),
            patch.object(ht, "_get_program_config", return_value=cfg_unreleased),
            patch.object(ht, "_get_student_fee_state", return_value=self.paid_fee),
            patch.object(ht, "_get_student_attendance_pct", return_value=(90.0, 9, 10)),
            patch.object(ht.frappe, "get_single", return_value=settings),
        ):
            res = ht.get_student_hall_ticket()
        self.assertFalse(res["can_download"])
        self.assertIsNone(res["ticket"])
        self.assertEqual(res["program"], self.program)
        self.assertEqual(res["status"], "not_released")
