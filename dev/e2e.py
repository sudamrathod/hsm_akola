"""End-to-end check of HMS workflows. Runs in one transaction and rolls back."""

import traceback

import frappe
from frappe.utils import add_days, nowdate

frappe.init(site="oracale", sites_path=".")
frappe.connect()
frappe.set_user("Administrator")
frappe.flags.mute_emails = True

results = []


def ok(name, cond=True, info=""):
	results.append(("PASS" if cond else "FAIL", name, info))


def expect_error(name, fn, contains=""):
	try:
		fn()
	except Exception as e:
		frappe.clear_last_message()
		msg = str(e)
		ok(name, contains.lower() in msg.lower(), msg[:90])
		return
	ok(name, False, "no error raised")


def ins(d):
	return frappe.get_doc(d).insert()


try:
	company = frappe.get_all("Company", pluck="name", limit=1)[0]
	abbr = frappe.db.get_value("Company", company, "abbr")
	wh = frappe.db.get_value("Warehouse", {"company": company, "is_group": 0}, "name")

	def item(code, stock=0, batch=0):
		if not frappe.db.exists("Item", code):
			ins({"doctype": "Item", "item_code": code, "item_name": code, "item_group": frappe.db.get_value("Item Group", {"is_group": 0}, "name"),
				"stock_uom": "Nos", "is_stock_item": stock, "has_batch_no": batch, "create_new_batch": batch})
		return code

	hosp = ins({"doctype": "HMS Hospital", "hospital_name": "Test City Hospital", "company": company})
	br = ins({"doctype": "HMS Hospital Branch", "branch_name": "Main", "hospital": hosp.name})
	ok("branch fetches company from hospital", br.company == company)
	dept = ins({"doctype": "HMS Department", "department_name": "General Medicine", "branch": br.name})
	spec = ins({"doctype": "HMS Specialty", "specialty_name": "Physician"})
	doc_ = ins({"doctype": "HMS Healthcare Practitioner", "practitioner_name": "Dr. Asha Rao", "registration_number": "MH-1",
		"specialty": spec.name, "department": dept.name, "branch": br.name, "consultation_fee": 500, "user": "Administrator"})
	settings = frappe.get_single("HMS Settings")
	settings.update({"default_hospital": hosp.name, "default_branch": br.name})
	settings.save()
	consult = ins({"doctype": "HMS Service Item", "service_name": "OPD Consultation", "service_code": "CONS",
		"erpnext_item": item("HMS-CONSULT"), "service_type": "Consultation"})
	cbc_srv = ins({"doctype": "HMS Service Item", "service_name": "CBC", "service_code": "CBC", "erpnext_item": item("HMS-CBC"), "service_type": "Lab"})
	tariff = ins({"doctype": "HMS Tariff Schedule", "tariff_name": "Std", "company": company, "valid_from": add_days(nowdate(), -30),
		"currency": "INR", "tariff_items": [{"service_item": cbc_srv.name, "item": "HMS-CBC", "rate": 350}]})

	# ---- patient
	p = ins({"doctype": "HMS Patient", "patient_name": "Ravi Kumar", "sex": "Male", "mobile": "9876543210", "branch": br.name,
		"blood_group": "B+", "date_of_birth": "1990-05-01"})
	ok("patient UHID naming", p.name.startswith("PAT-"), p.name)
	expect_error("manual Merged status blocked", lambda: (p.reload(), setattr(p, "status", "Merged"), p.save()), "merge")
	expect_error("invalid mobile blocked", lambda: ins({"doctype": "HMS Patient", "patient_name": "X", "sex": "Male",
		"mobile": "abc", "branch": br.name}), "phone")

	# ---- appointment rules
	ins({"doctype": "HMS Doctor Schedule", "practitioner": doc_.name, "day_of_week": frappe.utils.getdate().strftime("%A"),
		"start_time": "09:00:00", "end_time": "17:00:00", "slot_duration_minutes": 15})
	a = ins({"doctype": "HMS Appointment", "patient": p.name, "practitioner": doc_.name, "appointment_date": nowdate(),
		"from_time": "10:00:00", "to_time": "10:15:00", "status": "Confirmed"})
	ok("appointment fetches branch/department + token", a.branch == br.name and a.department == dept.name and a.token_number == "T-001", a.token_number)
	expect_error("overlapping slot blocked", lambda: ins({"doctype": "HMS Appointment", "patient": p.name, "practitioner": doc_.name,
		"appointment_date": nowdate(), "from_time": "10:05:00", "to_time": "10:20:00"}), "slot")
	expect_error("outside doctor schedule blocked", lambda: ins({"doctype": "HMS Appointment", "patient": p.name, "practitioner": doc_.name,
		"appointment_date": nowdate(), "from_time": "20:00:00", "to_time": "20:15:00"}), "schedule")
	expect_error("cancel needs reason", lambda: (a.reload(), setattr(a, "status", "Cancelled"), a.save()), "reason")
	from hospital_management.hms_appointments.doctype.hms_appointment.hms_appointment import check_in, start_consultation

	q = check_in(a.name)
	ok("check-in creates queue entry", frappe.db.get_value("HMS Queue Entry", q, "status") == "Waiting")
	enc_name = start_consultation(a.name)
	enc = frappe.get_doc("HMS Encounter", enc_name)
	ok("consultation creates encounter + appointment In Consultation",
		frappe.db.get_value("HMS Appointment", a.name, "status") == "In Consultation")
	ok("consultation charge captured at practitioner fee",
		frappe.db.get_value("HMS Hospital Charge", {"encounter": enc.name}, "amount") == 500)

	# ---- encounter signing
	enc.chief_complaint = ""
	expect_error("sign needs clinical content", lambda: (setattr(enc, "status", "Signed"), enc.save()), "before signing")
	enc.reload()
	enc.chief_complaint = "Fever for 3 days"
	enc.status = "Signed"
	enc.save()
	ok("encounter signed with signature", bool(enc.signed_by and enc.signed_on))
	ok("appointment completed on sign", frappe.db.get_value("HMS Appointment", a.name, "status") == "Completed")
	expect_error("signed encounter is locked", lambda: (enc.reload(), setattr(enc, "assessment", "edit"), enc.save()), "signed")

	# ---- vitals
	v = ins({"doctype": "HMS Patient Vital", "patient": p.name, "height_cm": 170, "weight_kg": 72})
	ok("BMI calculated server side", v.bmi == 24.9, v.bmi)
	expect_error("implausible vital blocked", lambda: ins({"doctype": "HMS Patient Vital", "patient": p.name, "spo2": 150}), "plausible")

	# ---- prescription & pharmacy
	med = item("PARA-500", stock=1)
	rx = ins({"doctype": "HMS Prescription", "patient": p.name, "encounter": enc.name, "prescriber": doc_.name, "status": "Signed",
		"items": [{"medicine": med, "dose": "500 mg", "route": "Oral", "frequency": "TDS", "quantity": 10}]})
	disp = ins({"doctype": "HMS Pharmacy Dispense", "patient": p.name, "prescription": rx.name, "warehouse": wh,
		"items": [{"item_code": med, "qty": 4, "rate": 2, "amount": 0}]})
	ok("dispense amount calculated", disp.items[0].amount == 8)
	expect_error("over-dispensing blocked", lambda: ins({"doctype": "HMS Pharmacy Dispense", "patient": p.name, "prescription": rx.name,
		"warehouse": wh, "items": [{"item_code": med, "qty": 20, "rate": 2, "amount": 0}]}), "exceeds")
	disp.status = "Dispensed"
	expect_error("stock availability checked", lambda: disp.save(), "available")

	# ---- laboratory
	lt = ins({"doctype": "HMS Lab Test", "test_name": "Haemoglobin", "test_code": "HB", "specimen_type": "Blood", "erpnext_item": "HMS-CBC"})
	ins({"doctype": "HMS Lab Parameter", "parameter_name": "Hb", "parameter_code": "HB1", "lab_test": lt.name, "result_type": "Numeric",
		"unit": "g/dL", "reference_ranges": [{"sex": "Male", "low_value": 13, "high_value": 17}]})
	lo = ins({"doctype": "HMS Lab Order", "patient": p.name, "ordering_practitioner": doc_.name, "tests": [{"lab_test": lt.name}]})
	ok("lab charge captured at tariff rate", frappe.db.get_value("HMS Hospital Charge", {"service_item": cbc_srv.name, "patient": p.name}, "rate") == 350)
	from hospital_management.hms_laboratory.doctype.hms_lab_order.hms_lab_order import create_samples
	from hospital_management.hms_laboratory.doctype.hms_lab_result.hms_lab_result import get_parameters

	s = frappe.get_doc("HMS Lab Sample", create_samples(lo.name)[0])
	expect_error("rejected sample needs reason", lambda: (setattr(s, "status", "Rejected"), s.save()), "reason")
	s.reload()
	s.status = "Collected"
	s.save()
	ok("order follows sample status", frappe.db.get_value("HMS Lab Order", lo.name, "status") == "Collected")
	params = get_parameters(lo.tests[0].name, p.name)
	ok("reference range picked by sex", params[0]["reference_range"] == "13 - 17", params[0]["reference_range"])
	res = ins({"doctype": "HMS Lab Result", "lab_order": lo.name, "lab_order_item": lo.tests[0].name, "patient": p.name,
		"result_values": [{**params[0], "result_value": "9.5", "is_critical": 1}]})
	ok("abnormal flag auto-set", res.result_values[0].abnormal_flag == 1)
	expect_error("release before verification blocked", lambda: (setattr(res, "status", "Released"), res.save()), "verified")
	res.reload()
	res.status = "Verified"
	res.save()
	ok("critical result escalated as ToDo", frappe.db.exists("ToDo", {"reference_name": res.name, "allocated_to": "Administrator"}) is not None)
	res.status = "Released"
	res.save()
	ok("order Released after result release", frappe.db.get_value("HMS Lab Order", lo.name, "status") == "Released")

	# ---- IPD
	ward = ins({"doctype": "HMS Ward", "ward_name": "General Ward", "branch": br.name, "ward_type": "General"})
	room = ins({"doctype": "HMS Room", "room_number": "101", "ward": ward.name, "room_type": "General"})
	b1 = ins({"doctype": "HMS Bed", "bed_number": "101-A", "room": room.name})
	b2 = ins({"doctype": "HMS Bed", "bed_number": "101-B", "room": room.name})
	ok("bed fetches ward from room", b1.ward == ward.name)
	expect_error("bed mandatory before Admitted", lambda: ins({"doctype": "HMS Admission", "patient": p.name, "admitting_practitioner": doc_.name,
		"admission_type": "Planned", "payer_type": "Self Pay", "status": "Admitted"}), "mandatory")
	adm = ins({"doctype": "HMS Admission", "patient": p.name, "admitting_practitioner": doc_.name, "admission_type": "Planned",
		"payer_type": "Self Pay", "status": "Admitted", "ward": ward.name, "room": room.name, "bed": b1.name})
	ok("bed becomes Occupied", frappe.db.get_value("HMS Bed", b1.name, "status") == "Occupied")
	p2 = ins({"doctype": "HMS Patient", "patient_name": "Sita Devi", "sex": "Female", "mobile": "9876500000", "branch": br.name})
	expect_error("one bed cannot hold two admissions", lambda: ins({"doctype": "HMS Admission", "patient": p2.name, "admitting_practitioner": doc_.name,
		"admission_type": "Emergency", "payer_type": "Self Pay", "status": "Admitted", "ward": ward.name, "room": room.name, "bed": b1.name}), "occupied")
	expect_error("manual bed status change blocked while occupied", lambda: (b1.reload(), setattr(b1, "status", "Available"), b1.save()), "occupied")
	ins({"doctype": "HMS Bed Transfer", "admission": adm.name, "from_bed": b1.name, "to_bed": b2.name, "reason": "Window bed"})
	ok("transfer moves admission + bed states",
		frappe.db.get_value("HMS Admission", adm.name, "bed") == b2.name and frappe.db.get_value("HMS Bed", b1.name, "status") == "Cleaning"
		and frappe.db.get_value("HMS Bed", b2.name, "status") == "Occupied")
	adm.reload()
	adm.status = "Active"
	adm.save()
	adm.status = "Discharged"
	expect_error("discharge needs summary", lambda: adm.save(), "discharge summary")
	ins({"doctype": "HMS Discharge Summary", "admission": adm.name, "patient": p.name, "final_diagnosis": "Viral fever",
		"treatment_summary": "Supportive care", "approved_by": doc_.name})
	ok("summary sets Discharge Initiated", frappe.db.get_value("HMS Admission", adm.name, "status") == "Discharge Initiated")
	frappe.get_doc({"doctype": "HMS Hospital Charge", "patient": p.name, "admission": adm.name, "service_item": consult.name, "rate": 1000}).insert()
	adm.reload()
	adm.status = "Discharged"
	expect_error("discharge blocked by unbilled charges", lambda: adm.save(), "billing clearance")
	from hospital_management.hms_billing.doctype.hms_hospital_charge.hms_hospital_charge import create_invoice

	si = create_invoice(p.name)
	ok("one invoice for all pending charges", frappe.db.count("HMS Hospital Charge", {"patient": p.name, "status": "Pending"}) == 0,
		f"{si} total {frappe.db.get_value('Sales Invoice', si, 'grand_total')}")
	expect_error("no duplicate invoice", lambda: create_invoice(p.name), "no pending")
	adm.reload()
	adm.status = "Discharged"
	adm.save()
	ok("discharge releases bed to Cleaning", frappe.db.get_value("HMS Bed", b2.name, "status") == "Cleaning" and bool(adm.discharge_datetime))

	# ---- blood bank
	expect_error("unscreened unit cannot be Available", lambda: ins({"doctype": "HMS Blood Unit", "blood_group": "A+", "component": "PRBC",
		"expiry_date": add_days(nowdate(), 30), "storage_location": "F1", "status": "Available"}), "screening")
	unit = ins({"doctype": "HMS Blood Unit", "blood_group": "A+", "component": "PRBC", "expiry_date": add_days(nowdate(), 30),
		"storage_location": "F1", "screening_status": "Passed", "status": "Available"})
	expect_error("ABO incompatible issue blocked (A+ to B+)", lambda: ins({"doctype": "HMS Blood Issue", "blood_unit": unit.name, "patient": p.name,
		"requested_by": doc_.name, "crossmatch_result": "Compatible", "status": "Issued"}), "compatible")

	# ---- OT
	ot = ins({"doctype": "HMS Operation Theatre", "ot_name": "OT-1", "branch": br.name})
	ob = ins({"doctype": "HMS OT Booking", "patient": p.name, "ot": ot.name, "procedure": consult.name, "surgeon": doc_.name,
		"planned_start": f"{nowdate()} 14:00:00", "planned_end": f"{nowdate()} 15:00:00"})
	ok("default pre-op checklist added", len(ob.preop_checklist) == 7)
	expect_error("pre-op ready needs checklist", lambda: (setattr(ob, "status", "Pre-op Ready"), ob.save()), "checklist")
	expect_error("OT double booking blocked", lambda: ins({"doctype": "HMS OT Booking", "patient": p2.name, "ot": ot.name,
		"procedure": consult.name, "surgeon": doc_.name, "planned_start": f"{nowdate()} 14:30:00", "planned_end": f"{nowdate()} 16:00:00"}), "booked")

	# ---- dashboard + print formats
	from hospital_management.hospital_management.page.hms_dashboard.hms_dashboard import get_dashboard_data

	d = get_dashboard_data()
	ok("dashboard data", len(d["kpis"]) == 6 and d["beds"] and d["blood"], f"kpis={len(d['kpis'])} wards={len(d['beds'])}")
	for doctype, name, fmt in [("HMS Patient", p.name, "Patient Registration Card"), ("HMS Appointment", a.name, "Appointment Slip"),
			("HMS Prescription", rx.name, "OPD Prescription"), ("HMS Lab Result", res.name, "Lab Report"),
			("HMS Discharge Summary", frappe.db.get_value("HMS Discharge Summary", {"admission": adm.name}), "Discharge Summary")]:
		try:
			html = frappe.get_print(doctype, name, print_format=fmt, no_letterhead=1)
			ok(f"print format renders: {fmt}", "hms-print" in html and "Test City Hospital" in html, f"{len(html)} chars")
		except Exception as e:
			ok(f"print format renders: {fmt}", False, str(e)[:120])
except Exception:
	results.append(("FAIL", "UNEXPECTED", traceback.format_exc()[-1500:]))
finally:
	frappe.db.rollback()

for status, name, info in results:
	print(f"{status}  {name}" + (f"  [{info}]" if info and status == "FAIL" else ""))
print(f"\n{sum(r[0] == 'PASS' for r in results)} passed, {sum(r[0] == 'FAIL' for r in results)} failed (all changes rolled back)")
