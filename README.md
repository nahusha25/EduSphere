# EduSphere

A college portal for students, teachers and admins, built on top of [Frappe Education](https://github.com/frappe/education).

> **Based on open source.** Frappe Education, by Frappe Technologies, provides the core records such as students, programs, courses and fees. EduSphere adds the portal and the features listed below. It is a modified version and is not affiliated with or endorsed by Frappe.

![Admin dashboard with the classes running now, key figures and charts](docs/screenshots/admin-dashboard.webp)

| Sign in | Student dashboard |
|---|---|
| ![Sign-in page](docs/screenshots/login.webp) | ![Student dashboard](docs/screenshots/student-dashboard.webp) |

## What I added

- **Three portals:** separate screens for students, teachers and admins, on desktop and phone
- **Dashboards:** the class happening now or next, key figures, and charts for attendance, fees and marks
- **Timetable:** a semester generator with clash checks, and the current class highlighted
- **Attendance:** class marking, leave requests, date freezing and a defaulters export. Students see how many sessions they can miss and stay at 75%
- **Courses:** syllabus, faculty and next class for each course
- **Exams:** exam plans, gradebook, analytics, printable transcripts and student promotion
- **Fees:** fee structures, invoices, instalments, receipts and CSV export
- **Admissions:** a public application form with status tracking, and an admin review screen
- **Hall tickets:** released by class and checked against fees and attendance, with admin exceptions
- **Quick search:** press Ctrl+K to open a page or, as an admin, find a student
- **Audit logs:** a record of portal activity

Online fee payment is simulated for the demo. No payment gateway is connected.

## Two problems worth explaining

### Timetable clashes

Before a class is saved, the system looks for overlaps with the same room, teacher or section, and with that section's exams. It then names whatever clashes. See [`portal_timetable.py`](education/education/portal_timetable.py).

![Weekly timetable with the current class highlighted](docs/screenshots/timetable.webp)

### Hall tickets that can be checked

Each hall ticket has a QR code that opens a public verification page, with no login needed.

- The link is signed with HMAC-SHA256, using a key that stays on the server. Changing the link makes it invalid.
- The ticket is checked again on every scan, so it stops being valid if the student is no longer eligible.
- Invalid links all get the same reply, so they don't reveal whether a student exists.
- Fee, attendance and contact details are never shown.
- Requests are rate limited.

See [`portal_hall_tickets.py`](education/education/portal_hall_tickets.py) and its [tests](education/education/test_portal_hall_tickets.py).

![Hall ticket with a QR code](docs/screenshots/hall-ticket.webp)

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

> **Before real use:** new student and teacher accounts get a default demo password when none is entered. Change it for every account.

This app keeps the name `education`, so it can't be installed beside the original Frappe Education app.

## Run the tests

Use a test site:

```bash
bench --site <your-test-site> run-tests --module education.education.test_portal_hall_tickets
bench --site <your-test-site> run-tests --module education.education.test_portal_regressions
```

## Licence and credit

Licensed under GNU GPL v3, the same as [Frappe Education](https://github.com/frappe/education). Copyright in the original work belongs to Frappe Technologies Pvt. Ltd. and its contributors. See [`license.txt`](license.txt).

Headings use [Bricolage Grotesque](https://github.com/ateliertriay/bricolage), under the [SIL Open Font License](frontend/src/assets/Bricolage/LICENSE).

## Author of the changes

Nahusha R: [Portfolio](https://nahushar.online) | [LinkedIn](https://www.linkedin.com/in/nahushar)
