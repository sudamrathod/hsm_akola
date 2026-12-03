## Hospital Management (HMS)

Hospital Management System for ERPNext / Frappe v16, built from *HMS – Complete Documentation & DocType Specification v2.0*.

### What is included
- **75 DocTypes** from Part B: 59 parent DocTypes, including the single HMS Settings, and 16 child tables. They are grouped into 21 `HMS …` modules and follow the specified fieldnames, types, options, mandatory rules and naming series.
- **23 roles** from Section 21, with module-wise permissions. Auditor and Hospital Manager can read everything.
- **Server validations** from the implementation notes:
  - unique UHID and sample barcode
  - practitioner slot overlap and doctor-schedule availability
  - single active admission per bed, with row locking
  - ward, room and bed required from status Admitted onward
  - discharge gate: summary and billing clearance
  - signed-note lock with addenda
  - lab verification before release, segregation of duties, and critical-result escalation
  - batch expiry, stock check and over-dispensing guard
  - duplicate invoice prevention
  - blood screening, expiry, crossmatch and ABO/Rh compatibility
  - OT double booking and pre-op checklist
- **Integration with ERPNext:** charge capture (consultation, lab, radiology, procedure, surgery) → one Sales Invoice per patient. Pharmacy dispense → Sales Invoice with stock update. Each patient gets an ERPNext Customer automatically.
- **Design:**
  - Hospital Dashboard page: KPIs, colour bed board, live queue with masked names, doctor load, blood stock, OT today
  - workspace with number cards, charts and shortcuts, plus a sidebar and app icon
  - patient banner on clinical forms (age, blood group, allergies, bed, unbilled amount)
  - coloured status indicators on every list
  - patient 360° connections view
- **Print formats:** Patient Registration Card, Appointment Slip, OPD Prescription, Lab Report, Discharge Summary.
- **Daily scheduler:** expire blood units, mark overdue equipment service, mark No Show, expire estimates.

### Setup after install
1. **HMS Hospital** → **HMS Hospital Branch** → **HMS Settings** (default hospital and branch).
2. Departments, Specialties, Practitioners (link a User for alerts), Doctor Schedules.
3. Service Items (link to ERPNext Items) and a Tariff Schedule.
4. Wards → Rooms → Beds, Lab Tests and Parameters (reference ranges approved by clinicians).
5. Assign the HMS roles to users.

### Deviations from the document
- Module names are prefixed with `HMS ` (e.g. `HMS Setup`) because `Setup` already exists in ERPNext, and `Staff & HRMS` became `HMS Staff and HRMS`.
- Fields added: `patient_name` (read-only, fetched) on transaction DocTypes; `customer` on HMS Patient for ERPNext billing; `is_critical` on HMS Lab Result Parameter (page 36 of the spec).
- `crossmatch_result` lists `Pending` first, so a new blood issue never defaults to `Compatible`.
- Lifecycle states are enforced with Select fields and controller validation. Frappe Workflow records with per-role transitions can be added on top.

### Development
`dev/spec.txt` is the field specification. `dev/generate.py`, `dev/design.py` and `dev/prints.py` regenerate DocTypes, workspace assets and print formats from it. `dev/e2e.py` runs 51 workflow checks inside a transaction that is rolled back:

    cd sites && ../env/bin/python ../apps/hospital_management/dev/e2e.py

### Login page and Patient Portal (Section 20)
- **`/hospital-login`:** branded sign-in for staff and patients, plus patient self-registration. Registration works only when *HMS Settings → Enable Patient Portal* is on, and is limited to 5 per IP per hour. Staff land on `/desk/hms-dashboard`; patients land on `/patient-portal`.
- **`/patient-portal`:** overview, online appointment request (doctor → date and time → confirm), cancellation, released lab and radiology reports, discharge summaries, signed prescriptions, bills with amount due, profile (safe fields only) and consent grant/withdraw.
- Documents open in `/patient-portal/print` or as a PDF. Each request checks that the document belongs to the logged-in patient and has been released.
- Patients get the *Patient Portal User* role (Website User, no desk access).
- To link an existing patient registered at reception, create a Website User with that role and set it as *Linked User* on the HMS Patient record.
- `dev/portal_test.py` runs an HTTP test of the portal. It creates temporary records and deletes them.

### Masters and demo data
- `hospital_management.demo.setup_masters` creates, for ICON and Ozone Superspeciality Hospital:
  - 9 departments and 7 placeholder doctors per hospital (`Dr. Demo …`), with OPD schedules (Mon–Sat 09–13 and 16–19; Emergency 09–21)
  - 4 wards with 24 beds per hospital
  - service items, plus a branch-wise tariff for each hospital
  - 4 lab tests with reference ranges, 12 ICD-10 diagnoses, procedures, medicines, OTs, an ambulance and demo payers
- `hospital_management.demo.create_demo_data` adds 8 `DEMO …` patients per hospital, with today's OPD (queue, a signed encounter, prescription and released lab result), 3 inpatients, an OT booking and blood stock. Portal login: `demo.patient@example.com` / `Demo@12345`.
- `hospital_management.demo.delete_demo_data` removes all demo patients, their records, demo blood units and the demo login. Masters stay.
