import frappe
from frappe.utils import cint


def execute():
	"""Classes and exams link to Classroom. Copy older Room records there and point existing links at the copies."""
	if not frappe.db.table_exists("Room"):
		return

	used = set()
	rooms = frappe.get_all(
		"Room", fields=["name", "room_name", "room_number", "seating_capacity"], order_by="creation"
	)
	for room in rooms:
		label = room.room_name or room.name
		if label in used:
			label = f"{label} ({room.name})"  # Room names could repeat, Classroom names cannot
		used.add(label)

		if not frappe.db.exists("Classroom", label):
			classroom = frappe.new_doc("Classroom")
			classroom.room_name = label
			classroom.room_number = room.room_number
			classroom.seating_capacity = cint(room.seating_capacity)
			classroom.insert(ignore_permissions=True)

		if room.name != label:
			for doctype in ("Course Schedule", "Assessment Plan"):
				frappe.db.set_value(doctype, {"room": room.name}, "room", label, update_modified=False)
