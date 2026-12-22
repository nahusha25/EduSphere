# EduSphere

A college portal for students, teachers and admins, built on top of [Frappe Education](https://github.com/frappe/education).

> **Based on open source.** Frappe Education, by Frappe Technologies, provides the core records such as students, programs, courses and fees. EduSphere adds the portal and the features listed below. It is a modified version and is not affiliated with or endorsed by Frappe.

![Semester timetable](https://nahushar.online/assets/projects/edu-timetable.webp)

## What I added

- **Three portals:** separate screens for students, teachers and admins
- **Timetable:** a semester generator with clash checks
- **Attendance:** class marking, leave requests, date freezing and a defaulters export
- **Exams:** exam plans, gradebook, analytics and student promotion
- **Fees:** fee structures, invoices, payments and receipts
- **Admissions:** a public application form and an admin review screen
- **Hall tickets:** released by class and checked against fees and attendance, with admin exceptions
- **Audit logs:** a record of portal activity

## Two problems worth explaining

### Timetable clashes

Before a class is saved, the system looks for overlaps with the same room, teacher or section, and with that section's exams. It then names whatever clashes. See [`portal_timetable.py`](education/education/portal_timetable.py).

### Hall tickets that can be checked

Each hall ticket has a QR code that opens a public verification page, with no login needed.

- The link is signed with HMAC-SHA256, using a key that stays on the server. Changing the link makes it invalid.
- The ticket is checked again on every scan, so it stops being valid if the student is no longer eligible.
- Invalid links all get the same reply, so they don't reveal whether a student exists.
- Fee, attendance and contact details are never shown.
- Requests are rate limited.

See [`portal_hall_tickets.py`](education/education/portal_hall_tickets.py) and its [tests](education/education/test_portal_hall_tickets.py).

![Hall ticket with a QR code](https://nahushar.online/assets/projects/edu-hallticket.webp)

## Tech stack

- **Backend:** Python, Frappe Framework v16, ERPNext, MariaDB
- **Frontend:** Vue.js, Vite, Tailwind CSS

## Installation

You need a Frappe v16 bench with ERPNext installed on your site.

```bash
bench get-app https://github.com/nahusha25/EduSphere.git
bench --site <your-site> install-app education
bench --site <your-site> migrate
```

Build the frontend from your bench folder:

```bash
cd apps/education/frontend
yarn install
yarn build
```

Then open `/edu-portal/login` on your site.

This app keeps the name `education`, so it can't be installed beside the original Frappe Education app.

## Run the hall ticket tests

Use a test site:

```bash
bench --site <your-test-site> run-tests --module education.education.test_portal_hall_tickets
```

## Licence and credit

Licensed under GNU GPL v3, the same as [Frappe Education](https://github.com/frappe/education). Copyright in the original work belongs to Frappe Technologies Pvt. Ltd. and its contributors. See [`license.txt`](license.txt).

## Author of the changes

Nahusha R: [Portfolio](https://nahushar.online) | [LinkedIn](https://www.linkedin.com/in/nahushar)
