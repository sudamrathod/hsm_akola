# Copyright (c) 2026, Sudam Rathod and contributors
"""Master setup + removable demo data for ICON and Ozone Superspeciality Hospital.

	bench --site <site> execute hospital_management.demo.setup_masters
	bench --site <site> execute hospital_management.demo.create_demo_data
	bench --site <site> execute hospital_management.demo.delete_demo_data

Masters are meant to stay (edit names/rates later). Everything named "DEMO …" / "Dr. Demo …" is demo data.
Reference ranges below are common textbook values for demonstration and must be approved by the hospital's clinicians.
"""

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

DEMO_PASSWORD = "Demo@12345"
DEMO_PORTAL_USER = "demo.patient@example.com"

HOSPITALS = {"ICON": "BR-0001", "Ozone Superspeciality Hospital": "BR-0002"}
SHORT = {"BR-0001": "ICON", "BR-0002": "OZONE"}

SPECIALTIES = [
	("General Physician", "GP"), ("Cardiologist", "CARD"), ("Orthopaedic Surgeon", "ORTHO"), ("Paediatrician", "PAED"),
	("Obstetrician & Gynaecologist", "OBG"), ("General Surgeon", "SURG"), ("Radiologist", "RAD"), ("Pathologist", "PATH"),
	("Emergency Physician", "EM"),
]
# department -> (specialty, clinical)
DEPARTMENTS = {
	"General Medicine": ("General Physician", 1), "Cardiology": ("Cardiologist", 1), "Orthopaedics": ("Orthopaedic Surgeon", 1),
	"Paediatrics": ("Paediatrician", 1), "Obstetrics & Gynaecology": ("Obstetrician & Gynaecologist", 1),
	"General Surgery": ("General Surgeon", 1), "Emergency": ("Emergency Physician", 1), "Radiology": ("Radiologist", 0),
	"Pathology Lab": ("Pathologist", 0),
}
DOCTOR_DEPTS = ["General Medicine", "Cardiology", "Orthopaedics", "Paediatrics", "Obstetrics & Gynaecology", "General Surgery", "Emergency"]

# code: (name, type, ERPNext item, ICON rate, OZONE rate)
SERVICES = {
	"OPD-CONSULT": ("OPD Consultation", "Consultation", "HMS-OPD-CONSULT", 500, 700),
	"BED-GENERAL": ("General Ward Bed (per day)", "Bed", "HMS-BED-GENERAL", 1500, 2000),
	"BED-PRIVATE": ("Private Room (per day)", "Bed", "HMS-BED-PRIVATE", 3500, 4500),
	"BED-ICU": ("ICU Bed (per day)", "Bed", "HMS-BED-ICU", 8000, 10000),
	"LAB-CBC": ("Complete Blood Count", "Lab", "HMS-LAB-CBC", 300, 350),
	"LAB-FBS": ("Blood Sugar (Fasting)", "Lab", "HMS-LAB-FBS", 120, 150),
	"LAB-LFT": ("Liver Function Test", "Lab", "HMS-LAB-LFT", 600, 750),
	"LAB-CREAT": ("Serum Creatinine", "Lab", "HMS-LAB-CREAT", 250, 300),
	"RAD-XRAY-CHEST": ("X-Ray Chest PA", "Radiology", "HMS-RAD-XRAY-CHEST", 450, 550),
	"RAD-USG-ABD": ("USG Abdomen", "Radiology", "HMS-RAD-USG-ABD", 1200, 1500),
	"RAD-CT-HEAD": ("CT Head (Plain)", "Radiology", "HMS-RAD-CT-HEAD", 2800, 3500),
	"PROC-DRESSING": ("Dressing", "Procedure", "HMS-PROC-DRESSING", 200, 250),
	"PROC-SUTURE": ("Suturing", "Procedure", "HMS-PROC-SUTURE", 600, 800),
	"PROC-NEBUL": ("Nebulization", "Procedure", "HMS-PROC-NEBUL", 150, 200),
	"OT-MINOR": ("Minor OT Procedure", "OT", "HMS-OT-MINOR", 8000, 10000),
	"OT-MAJOR": ("Major OT Procedure", "OT", "HMS-OT-MAJOR", 45000, 60000),
}
# lab test: (code, specimen, service code, [(param, code, unit, [(sex, low, high)])])
LAB_TESTS = {
	"Complete Blood Count": ("CBC", "Blood", "LAB-CBC", [
		("Haemoglobin", "HB", "g/dL", [("Male", 13, 17), ("Female", 12, 15)]),
		("Total WBC Count", "WBC", "x10³/µL", [("Any", 4, 11)]),
		("Platelet Count", "PLT", "x10³/µL", [("Any", 150, 450)]),
	]),
	"Blood Sugar (Fasting)": ("FBS", "Blood", "LAB-FBS", [("Fasting Blood Sugar", "FBS", "mg/dL", [("Any", 70, 100)])]),
	"Liver Function Test": ("LFT", "Blood", "LAB-LFT", [
		("SGPT (ALT)", "ALT", "U/L", [("Any", 7, 56)]),
		("SGOT (AST)", "AST", "U/L", [("Any", 10, 40)]),
		("Total Bilirubin", "TBIL", "mg/dL", [("Any", 0.1, 1.2)]),
	]),
	"Serum Creatinine": ("CREAT", "Blood", "LAB-CREAT", [("Creatinine", "CREAT", "mg/dL", [("Male", 0.7, 1.3), ("Female", 0.6, 1.1)])]),
}
DIAGNOSES = [
	("Fever, unspecified", "R50.9"), ("Type 2 diabetes mellitus without complications", "E11.9"), ("Essential (primary) hypertension", "I10"),
	("Acute bronchitis, unspecified", "J20.9"), ("Gastroenteritis and colitis, unspecified", "A09"), ("Fracture of femur, unspecified", "S72.9"),
	("Supervision of normal pregnancy, unspecified", "Z34.9"), ("Chest pain, unspecified", "R07.4"), ("Urinary tract infection", "N39.0"),
	("Anaemia, unspecified", "D64.9"), ("Acute appendicitis, unspecified", "K35.80"), ("Dengue fever", "A97.9"),
]
PROCEDURES = [("Dressing", "PROC-DRESSING"), ("Suturing", "PROC-SUTURE"), ("Nebulization", "PROC-NEBUL")]
MEDICINES = ["Paracetamol 500 mg Tablet", "Amoxicillin 500 mg Capsule", "Pantoprazole 40 mg Tablet", "Metformin 500 mg Tablet",
	"Amlodipine 5 mg Tablet", "Cetirizine 10 mg Tablet", "ORS Sachet", "Ondansetron 4 mg Tablet"]
# ward: (type, gender, room type, rooms, beds per room, bed tariff service)
WARDS = {
	"General Ward - Male": ("General", "Male", "General", 2, 4, "BED-GENERAL"),
	"General Ward - Female": ("General", "Female", "General", 2, 4, "BED-GENERAL"),
	"ICU": ("ICU", "Any", "ICU", 1, 4, "BED-ICU"),
	"Private Rooms": ("Private", "Any", "Private", 4, 1, "BED-PRIVATE"),
}


def _get(doctype, filters):
	return frappe.db.get_value(doctype, filters, "name")


def _ensure(doctype, filters, values=None):
	name = _get(doctype, filters)
	if name:
		return name
	doc = frappe.get_doc({"doctype": doctype, **filters, **(values or {})})
	doc.flags.ignore_permissions = True
	doc.insert()
	return doc.name


def _item(code, name, stock=0, group=None):
	if not frappe.db.exists("Item", code):
		groups = frappe.get_all("Item Group", {"is_group": 0}, pluck="name")
		grp = group if group in groups else ("Services" if "Services" in groups else groups[0])
		frappe.get_doc({"doctype": "Item", "item_code": code, "item_name": name, "item_group": grp, "stock_uom": "Nos",
			"is_stock_item": stock, "include_item_in_manufacturing": 0, "is_sales_item": 1}).insert(ignore_permissions=True)
	return code


def _price(item, rate):
	pl = frappe.db.get_single_value("Selling Settings", "selling_price_list") or "Standard Selling"
	if frappe.db.exists("Price List", pl) and not frappe.db.exists("Item Price", {"item_code": item, "price_list": pl}):
		frappe.get_doc({"doctype": "Item Price", "item_code": item, "price_list": pl, "price_list_rate": rate}).insert(ignore_permissions=True)


# ---------------------------------------------------------------------------------------------- masters
def setup_masters():
	frappe.set_user("Administrator")
	company = frappe.db.get_value("HMS Hospital", {"hospital_name": "ICON"}, "company")
	specs = {name: _ensure("HMS Specialty", {"specialty_name": name}, {"specialty_code": code}) for name, code in SPECIALTIES}

	services = {}
	for code, (name, stype, item, *_rates) in SERVICES.items():
		_item(item, name)
		_price(item, SERVICES[code][3])
		services[code] = _ensure("HMS Service Item", {"service_code": code},
			{"service_name": name, "service_type": stype, "erpnext_item": item})
	for med in MEDICINES:
		code = "MED-" + frappe.scrub(med).upper()[:30]
		_item(code, med, stock=1)
		_price(code, 5)

	for diag, code in DIAGNOSES:
		_ensure("HMS Diagnosis", {"code": code, "code_system": "ICD-10"}, {"diagnosis_name": diag})
	for proc, svc in PROCEDURES:
		_ensure("HMS Procedure", {"procedure_name": proc}, {"service_item": services[svc]})
	for test, (code, specimen, svc, params) in LAB_TESTS.items():
		lt = _ensure("HMS Lab Test", {"test_code": code}, {"test_name": test, "specimen_type": specimen,
			"erpnext_item": SERVICES[svc][2], "turnaround_hours": 6})
		for pname, pcode, unit, ranges in params:
			_ensure("HMS Lab Parameter", {"parameter_code": pcode}, {"parameter_name": pname, "lab_test": lt,
				"result_type": "Numeric", "unit": unit,
				"reference_ranges": [{"sex": s, "low_value": lo, "high_value": hi} for s, lo, hi in ranges]})
	_ensure("HMS Insurance Provider", {"provider_name": "Demo Health Insurance"}, {"provider_type": "Insurer", "provider_code": "DEMO-INS"})
	_ensure("HMS Insurance Provider", {"provider_name": "Demo Corporate Payer"}, {"provider_type": "Corporate", "provider_code": "DEMO-CORP"})
	_ensure("HMS TPA", {"tpa_name": "Demo TPA Services"}, {"tpa_code": "DEMO-TPA"})

	for hospital, branch in HOSPITALS.items():
		short = SHORT[branch]
		col = 3 if short == "ICON" else 4
		_ensure("HMS Tariff Schedule", {"tariff_name": f"{hospital} Standard Tariff"}, {
			"company": company, "branch": branch, "valid_from": "2026-01-01", "currency": "INR",
			"tariff_items": [{"service_item": services[c], "item": v[2], "rate": v[col]} for c, v in SERVICES.items()]})
		depts = {}
		for dname, (spec, clinical) in DEPARTMENTS.items():
			depts[dname] = _ensure("HMS Department", {"department_name": dname, "branch": branch}, {"is_clinical": clinical})
		for dname in DOCTOR_DEPTS:
			spec = DEPARTMENTS[dname][0]
			fee = SERVICES["OPD-CONSULT"][col] + (300 if dname in ("Cardiology", "Orthopaedics") else 0)
			doc = _ensure("HMS Healthcare Practitioner", {"practitioner_name": f"Dr. Demo {spec} ({short})"}, {
				"registration_number": f"DEMO-{short}-{frappe.scrub(dname)[:6].upper()}", "specialty": specs[spec],
				"department": depts[dname], "branch": branch, "consultation_fee": fee,
				"consultation_item": SERVICES["OPD-CONSULT"][2]})
			for day in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"):
				_ensure("HMS Doctor Schedule", {"practitioner": doc, "day_of_week": day}, {
					"start_time": "09:00:00", "end_time": "13:00:00" if dname != "Emergency" else "21:00:00",
					"slot_duration_minutes": 15, "effective_from": "2026-01-01"})
				if dname != "Emergency":
					_ensure("HMS Doctor Schedule", {"practitioner": doc, "day_of_week": day, "start_time": "16:00:00"}, {
						"end_time": "19:00:00", "slot_duration_minutes": 15, "effective_from": "2026-01-01"})
			frappe.db.set_value("HMS Department", depts[dname], "department_head", doc)

		for wname, (wtype, gender, rtype, rooms, beds, svc) in WARDS.items():
			ward = _ensure("HMS Ward", {"ward_name": wname, "branch": branch}, {"ward_type": wtype, "gender_restriction": gender})
			prefix = {"General Ward - Male": "M", "General Ward - Female": "F", "ICU": "ICU", "Private Rooms": "P"}[wname]
			for r in range(1, rooms + 1):
				room_no = f"{prefix}-{100 * (list(WARDS).index(wname) + 1) + r}"
				room = _ensure("HMS Room", {"room_number": room_no, "ward": ward}, {"room_type": rtype, "tariff_service": services[svc]})
				for b in range(beds):
					bed_no = f"{room_no}-{chr(65 + b)}" if beds > 1 else room_no
					_ensure("HMS Bed", {"bed_number": bed_no, "room": room}, {"status": "Available"})
		for ot in ("OT-1", "OT-2"):
			_ensure("HMS Operation Theatre", {"ot_name": f"{ot} ({short})", "branch": branch}, {"location": "2nd Floor"})
		_ensure("HMS Ambulance", {"vehicle_number": f"DEMO-{short}-AMB-1"}, {"vehicle_type": "Advanced", "branch": branch, "status": "Available"})

	frappe.db.commit()
	return "Masters ready"


# ---------------------------------------------------------------------------------------------- demo transactions
DEMO_PATIENTS = [
	# name, sex, dob, blood group, mobile
	("DEMO Rahul Patil", "Male", "1985-04-12", "B+"), ("DEMO Sneha Kulkarni", "Female", "1992-09-03", "O+"),
	("DEMO Amit Deshmukh", "Male", "1970-01-25", "A+"), ("DEMO Priya Joshi", "Female", "1998-06-17", "AB+"),
	("DEMO Arjun Pawar", "Male", "2016-11-02", "O-"), ("DEMO Kavita Shinde", "Female", "1964-03-30", "B-"),
	("DEMO Rohan Jadhav", "Male", "1989-12-09", "A-"), ("DEMO Meera Gaikwad", "Female", "1979-08-21", "O+"),
]


def _doctor(branch, dept):
	spec = DEPARTMENTS[dept][0]
	return _get("HMS Healthcare Practitioner", {"practitioner_name": f"Dr. Demo {spec} ({SHORT[branch]})"})


def _bed(branch, ward_name):
	ward = _get("HMS Ward", {"ward_name": ward_name, "branch": branch})
	bed = frappe.db.get_value("HMS Bed", {"ward": ward, "status": "Available", "is_active": 1}, ["name", "room"], as_dict=True, order_by="bed_number")
	return ward, bed


def create_demo_data():
	frappe.set_user("Administrator")
	if frappe.db.exists("HMS Patient", {"patient_name": ["like", "DEMO %"]}):
		return "Demo data already exists. Run delete_demo_data first to recreate it."
	setup_masters()
	today = nowdate()
	ins = lambda d: frappe.get_doc(d).insert(ignore_permissions=True)  # noqa: E731

	from hospital_management.hms_appointments.doctype.hms_appointment.hms_appointment import check_in, start_consultation

	for i, branch in enumerate(HOSPITALS.values()):
		patients = []
		for j, (name, sex, dob, bg) in enumerate(DEMO_PATIENTS):
			p = ins({"doctype": "HMS Patient", "patient_name": name, "sex": sex, "date_of_birth": dob, "blood_group": bg,
				"mobile": f"90000{i}{j:04d}", "branch": branch, "city": "Pune", "state": "Maharashtra",
				"registration_source": "Walk-in", "consent_status": "Granted"})
			patients.append(p.name)
			frappe.clear_messages()

		# OPD: 6 appointments today in different states
		gm, card = _doctor(branch, "General Medicine"), _doctor(branch, "Cardiology")
		slots = ["09:00:00", "09:15:00", "09:30:00", "09:45:00", "10:00:00", "10:15:00"]
		appts = []
		for k, (pat, slot) in enumerate(zip(patients[:6], slots)):
			appts.append(ins({"doctype": "HMS Appointment", "patient": pat, "practitioner": gm if k % 2 == 0 else card,
				"appointment_date": today, "from_time": slot, "appointment_type": "New", "status": "Confirmed",
				"reason": ["Fever and body ache", "Chest discomfort", "Follow-up for sugar", "Cough and cold", "BP check-up", "Routine check-up"][k],
				"booking_channel": "Desk"}).name)
		ins({"doctype": "HMS Appointment", "patient": patients[6], "practitioner": gm, "appointment_date": add_days(today, 2),
			"from_time": "10:00:00", "appointment_type": "Follow-up", "status": "Requested", "booking_channel": "Portal"})

		# completed visit with signed encounter, vitals, prescription and released lab result
		check_in(appts[0])
		enc = frappe.get_doc("HMS Encounter", start_consultation(appts[0]))
		enc.update({"chief_complaint": "Fever for 3 days with body ache", "assessment": "Likely viral fever; rule out dengue",
			"advice": "Plenty of fluids, rest. Review with reports.", "follow_up_date": add_days(today, 3),
			"diagnoses": [{"diagnosis": _get("HMS Diagnosis", {"code": "R50.9"}), "is_primary": 1}]})
		enc.save(ignore_permissions=True)
		ins({"doctype": "HMS Patient Vital", "patient": enc.patient, "encounter": enc.name, "height_cm": 172, "weight_kg": 70,
			"temperature": 38.6, "pulse": 98, "systolic_bp": 124, "diastolic_bp": 80, "spo2": 97, "respiratory_rate": 18})
		ins({"doctype": "HMS Prescription", "patient": enc.patient, "encounter": enc.name, "prescriber": enc.practitioner,
			"status": "Signed", "diagnosis": _get("HMS Diagnosis", {"code": "R50.9"}), "items": [
				{"medicine": "MED-PARACETAMOL_500_MG_TABLET", "dose": "500 mg", "route": "Oral", "frequency": "TDS after food", "duration_days": 3, "quantity": 9},
				{"medicine": "MED-CETIRIZINE_10_MG_TABLET", "dose": "10 mg", "route": "Oral", "frequency": "OD at night", "duration_days": 3, "quantity": 3}]})
		lo = ins({"doctype": "HMS Lab Order", "patient": enc.patient, "encounter": enc.name, "ordering_practitioner": enc.practitioner,
			"priority": "Urgent", "tests": [{"lab_test": _get("HMS Lab Test", {"test_code": "CBC"})}]})
		res = ins({"doctype": "HMS Lab Result", "lab_order": lo.name, "lab_order_item": lo.tests[0].name, "patient": enc.patient,
			"status": "Entered", "result_values": [
				{"parameter_name": "Haemoglobin", "result_value": "14.2", "unit": "g/dL", "reference_range": "13 - 17"},
				{"parameter_name": "Total WBC Count", "result_value": "3.6", "unit": "x10³/µL", "reference_range": "4 - 11"},
				{"parameter_name": "Platelet Count", "result_value": "128", "unit": "x10³/µL", "reference_range": "150 - 450"}]})
		res.status = "Verified"
		res.save(ignore_permissions=True)
		res.status = "Released"
		res.save(ignore_permissions=True)
		enc.reload()
		enc.status = "Signed"
		enc.save(ignore_permissions=True)

		# patients waiting / in consultation
		check_in(appts[1])
		check_in(appts[2])
		start_consultation(appts[2])
		check_in(appts[3])
		# a pending lab order
		ins({"doctype": "HMS Lab Order", "patient": patients[3], "ordering_practitioner": card, "priority": "STAT",
			"tests": [{"lab_test": _get("HMS Lab Test", {"test_code": "FBS"})}, {"lab_test": _get("HMS Lab Test", {"test_code": "CREAT"})}]})

		# inpatients: general, ICU, private
		for pat, ward_name, dept, adm_type, diag in [
				(patients[5], "General Ward - Female", "General Medicine", "Emergency", "Dengue fever with thrombocytopenia"),
				(patients[2], "ICU", "Cardiology", "Emergency", "Acute chest pain, observation"),
				(patients[7], "Private Rooms", "General Surgery", "Planned", "Acute appendicitis – for surgery")]:
			ward, bed = _bed(branch, ward_name)
			adm = ins({"doctype": "HMS Admission", "patient": pat, "admitting_practitioner": _doctor(branch, dept),
				"admission_type": adm_type, "payer_type": "Self Pay", "status": "Admitted", "ward": ward, "room": bed.room,
				"bed": bed.name, "provisional_diagnosis": diag, "attendant": "Family member",
				"expected_discharge_date": add_days(today, 3), "admission_datetime": add_to_date(now_datetime(), days=-1)})
			adm.status = "Active"
			adm.save(ignore_permissions=True)
			room_service = frappe.db.get_value("HMS Room", bed.room, "tariff_service")
			from hospital_management.utils import make_charge

			make_charge(pat, room_service, admission=adm.name, branch=branch)
			ins({"doctype": "HMS Nursing Note", "patient": pat, "admission": adm.name, "note_type": "Observation",
				"note": "<p>Patient comfortable, vitals stable. Oral intake fair.</p>"})
			if ward_name == "Private Rooms":
				ins({"doctype": "HMS OT Booking", "patient": pat, "admission": adm.name,
					"ot": _get("HMS Operation Theatre", {"ot_name": f"OT-1 ({SHORT[branch]})"}),
					"procedure": _get("HMS Service Item", {"service_code": "OT-MAJOR"}), "surgeon": _doctor(branch, "General Surgery"),
					"planned_start": f"{today} 15:00:00", "planned_end": f"{today} 16:30:00", "status": "Approved"})
		# one bed waiting for housekeeping
		ward, bed = _bed(branch, "General Ward - Male")
		frappe.db.set_value("HMS Bed", bed.name, "status", "Cleaning")

		# blood stock
		for k, bg in enumerate(["A+", "A+", "B+", "B+", "B+", "O+", "O+", "O+", "O+", "AB+", "O-", "A-"]):
			ins({"doctype": "HMS Blood Unit", "blood_group": bg, "component": "PRBC" if k % 3 else "Whole Blood",
				"collection_date": add_days(today, -5), "expiry_date": add_days(today, 30), "storage_location": f"DEMO Fridge {i + 1}",
				"screening_status": "Passed", "status": "Available"})

	_demo_portal_user()
	frappe.db.commit()
	return f"Demo data created. Portal login: {DEMO_PORTAL_USER} / {DEMO_PASSWORD}"


def _demo_portal_user():
	patient = _get("HMS Patient", {"patient_name": "DEMO Rahul Patil", "branch": "BR-0002"})
	if not frappe.db.exists("User", DEMO_PORTAL_USER):
		frappe.get_doc({"doctype": "User", "email": DEMO_PORTAL_USER, "first_name": "DEMO Rahul", "last_name": "Patil",
			"user_type": "Website User", "send_welcome_email": 0, "new_password": DEMO_PASSWORD,
			"roles": [{"role": "Patient Portal User"}]}).insert(ignore_permissions=True)
	frappe.db.set_value("HMS Patient", patient, "linked_user", DEMO_PORTAL_USER)


def delete_demo_data():
	"""Remove every demo patient and the records linked to them (masters stay)."""
	frappe.set_user("Administrator")
	patients = frappe.get_all("HMS Patient", {"patient_name": ["like", "DEMO %"]}, pluck="name")
	order = ["HMS Queue Entry", "HMS Lab Result", "HMS Lab Sample", "HMS Patient Vital", "HMS Prescription", "HMS Nursing Note",
		"HMS Medication Administration", "HMS Clinical Progress Note", "HMS Discharge Summary", "HMS Bed Transfer",
		"HMS Surgery Record", "HMS OT Booking", "HMS Hospital Charge", "HMS Lab Order", "HMS Radiology Order", "HMS Procedure Record",
		"HMS Billing Estimate", "HMS Patient Consent", "HMS Allergy", "HMS Medical History", "HMS Blood Issue", "HMS Encounter",
		"HMS Appointment", "HMS Admission"]
	freed_beds = set()
	if patients:
		freed_beds = set(frappe.get_all("HMS Admission", {"patient": ["in", patients]}, pluck="bed"))
		frappe.db.set_value("HMS Appointment", {"patient": ["in", patients]}, "encounter", None)
		admissions = frappe.get_all("HMS Admission", {"patient": ["in", patients]}, pluck="name")
		for dt in order:
			meta = frappe.get_meta(dt)
			if meta.has_field("patient"):
				flt = {"patient": ["in", patients]}
			elif meta.has_field("admission") and admissions:
				flt = {"admission": ["in", admissions]}
			else:
				continue
			for name in frappe.get_all(dt, flt, pluck="name"):
				frappe.delete_doc(dt, name, force=True, ignore_permissions=True, delete_permanently=True)
		for todo in frappe.get_all("ToDo", {"reference_type": "HMS Lab Result", "description": ["like", "%DEMO%"]}, pluck="name"):
			frappe.delete_doc("ToDo", todo, force=True, ignore_permissions=True)
		for p in patients:
			frappe.delete_doc("HMS Patient", p, force=True, ignore_permissions=True, delete_permanently=True)
	for unit in frappe.get_all("HMS Blood Unit", {"storage_location": ["like", "DEMO %"]}, pluck="name"):
		frappe.delete_doc("HMS Blood Unit", unit, force=True, ignore_permissions=True)
	for bed in frappe.get_all("HMS Bed", {"status": ["in", ["Occupied", "Reserved", "Cleaning"]]}, pluck="name"):
		if bed in freed_beds or not frappe.db.exists("HMS Admission", {"bed": bed, "status": ["in", ["Admitted", "Active", "Discharge Initiated"]]}):
			frappe.db.set_value("HMS Bed", bed, "status", "Available")
	if frappe.db.exists("User", DEMO_PORTAL_USER):
		frappe.delete_doc("User", DEMO_PORTAL_USER, force=True, ignore_permissions=True)
	frappe.db.commit()
	return f"Deleted {len(patients)} demo patients and their records"
