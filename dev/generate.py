"""Generate Frappe DocType files for hospital_management from spec.txt."""

import json
import os
import re
import sys

SPEC = os.path.join(os.path.dirname(__file__), "spec.txt")
APP_ROOT = sys.argv[1]  # .../apps/hospital_management/hospital_management
TS = "2026-11-21 12:00:00.000000"

LONG_TYPES = {"Small Text", "Text", "Text Editor", "Long Text"}
WIDE_TYPES = {"Text Editor"}

# ---------------------------------------------------------------- permissions
ADMIN_ROLES = ["System Manager", "HMS Administrator"]
READ_ALL = ["Hospital Manager", "Auditor"]
MODULE_ROLES = {  # module -> (write roles, read roles)
	"Setup": ([], ["Receptionist", "Doctor", "Nurse", "Billing Executive", "Patient Registration", "Appointment Desk"]),
	"Billing Setup": (["Billing Executive"], ["Cashier", "Receptionist", "Insurance Executive"]),
	"Patient Management": (["Receptionist", "Patient Registration"], ["Doctor", "Consultant", "Nurse", "Nursing Supervisor", "Billing Executive", "Cashier", "Lab Technician", "Pharmacist", "Appointment Desk", "Insurance Executive"]),
	"Appointments": (["Receptionist", "Appointment Desk"], ["Doctor", "Consultant", "Nurse"]),
	"Clinical Masters": (["Doctor"], ["Consultant", "Nurse", "Lab Technician", "Pharmacist", "Billing Executive"]),
	"Clinical": (["Doctor", "Consultant"], ["Nurse", "Nursing Supervisor", "Pharmacist"]),
	"IPD Masters": (["Nursing Supervisor"], ["Receptionist", "Doctor", "Nurse", "Billing Executive"]),
	"IPD": (["Receptionist", "Doctor", "Nursing Supervisor"], ["Consultant", "Nurse", "Billing Executive", "Insurance Executive"]),
	"Nursing": (["Nurse", "Nursing Supervisor"], ["Doctor", "Consultant"]),
	"Laboratory Masters": (["Lab Verifier"], ["Lab Technician", "Doctor", "Billing Executive"]),
	"Laboratory": (["Lab Technician", "Lab Verifier"], ["Doctor", "Consultant", "Nurse"]),
	"Radiology": (["Radiologist"], ["Doctor", "Consultant"]),
	"OT Masters": (["OT Coordinator"], ["Doctor"]),
	"Operation Theatre": (["OT Coordinator", "Doctor"], ["Nurse", "Consultant"]),
	"Pharmacy": (["Pharmacist"], ["Doctor", "Billing Executive", "Inventory Manager"]),
	"Billing": (["Billing Executive", "Cashier"], ["Insurance Executive"]),
	"Insurance": (["Insurance Executive"], ["Billing Executive"]),
	"Blood Bank": (["Blood Bank Technician"], ["Doctor"]),
	"Ambulance": (["Ambulance Coordinator"], ["Receptionist"]),
	"Staff and HRMS": (["HR Manager"], ["Nursing Supervisor"]),
	"Equipment": (["Inventory Manager"], []),
}
# doctype-level extras: (write roles)
EXTRA_WRITE = {
	"HMS Patient Vital": ["Nurse", "Nursing Supervisor"],
	"HMS Allergy": ["Nurse"],
	"HMS Lab Order": ["Doctor", "Consultant"],
	"HMS Radiology Order": ["Doctor", "Consultant"],
	"HMS Medication Administration": [],
	"HMS Hospital Charge": ["Receptionist", "Pharmacist"],
	"HMS Pharmacy Dispense": [],
	"HMS Clinical Progress Note": ["Doctor", "Consultant"],
	"HMS Discharge Summary": ["Doctor", "Consultant"],
	"HMS Queue Entry": ["Doctor", "Consultant", "Nurse"],
	"HMS Encounter": [],
}

ALL_ROLES = sorted(
	{r for w, rd in MODULE_ROLES.values() for r in w + rd}
	| {"HMS Administrator", "Hospital Manager", "Auditor", "Patient Portal User", "Consultant", "Cashier"}
	| {r for v in EXTRA_WRITE.values() for r in v}
)

# ---------------------------------------------------------------- status colours
COLORS = {
	"red": ["Cancelled", "Rejected", "No Show", "Refused", "Failed", "Expired", "Discarded", "Blocked", "Withdrawn",
		"Declined", "Incompatible", "Overdue", "Not Given", "Permanently Deferred"],
	"green": ["Active", "Available", "Completed", "Released", "Approved", "Given", "Settled", "Signed", "Verified",
		"Passed", "Granted", "Dispensed", "Eligible", "Confirmed", "Invoiced", "Accepted", "Transfused",
		"Acknowledged", "Performed", "Compatible"],
	"orange": ["Draft", "Requested", "Ordered", "Pending", "Planned", "Waiting", "Due", "Quarantined",
		"Collection Pending", "Pending Collection", "Pending Review"],
	"blue": ["In Consultation", "Checked In", "Admitted", "Processing", "Called", "Dispatched", "Scheduled",
		"Submitted", "Assigned", "Collected", "Received", "Entered", "Pre-op Ready", "In Progress", "On Scene",
		"Issued", "Reserved", "Occupied"],
	"yellow": ["Partly Released", "Partly Approved", "Partly Dispensed", "Query", "Held", "Amended", "Cleaning",
		"Maintenance", "Deferred", "Recollect Required", "Discharge Initiated", "Rescheduled", "Skipped",
		"Report Pending", "Result Pending"],
	"gray": ["Inactive", "Merged", "Closed", "Discharged", "Returned"],
}


def color_for(value):
	return next((c for c, values in COLORS.items() if value in values), "gray")


def scrub(txt):
	return re.sub(r"[^a-z0-9]+", "_", txt.lower()).strip("_")


def label_of(fieldname):
	words = fieldname.split("_")
	special = {"id": "ID", "erpnext": "ERPNext", "bmi": "BMI", "ot": "OT", "tpa": "TPA", "gstin": "GSTIN", "spo2": "SpO2"}
	return " ".join(special.get(w, w.capitalize()) for w in words)


# ---------------------------------------------------------------- parse
def parse():
	doctypes, cur = [], None
	for raw in open(SPEC):
		line = raw.rstrip("\n")
		if not line.strip() or line.startswith("# "):
			continue
		if line.startswith("## "):
			parts = [p.strip() for p in line[3:].split("|")]
			parts += [""] * (5 - len(parts))
			name, module, naming, title, flags = parts[:5]
			cur = {"name": name, "module": module, "naming": naming, "title": title, "flags": flags, "fields": []}
			doctypes.append(cur)
			continue
		parts = [p.strip() for p in line.split("|")]
		parts += [""] * (6 - len(parts))
		fn, ftype, opts, req, label, flags = parts[:6]
		f = {"fieldname": fn, "fieldtype": ftype, "label": label or label_of(fn)}
		fl = [x.strip() for x in flags.split(",") if x.strip()]
		if ftype == "Check":
			f["default"] = opts or "0"
		elif ftype == "Select":
			f["options"] = "\n".join(o.strip() for o in opts.split(", "))
			if req == "Y":
				f["default"] = opts.split(", ")[0].strip()
		elif opts:
			f["options"] = opts
		if req == "Y" and ftype != "Check":
			f["reqd"] = 1
		if req == "C":
			f["description"] = "Conditionally mandatory (validated on save)"
		for x in fl:
			if x == "ro":
				f["read_only"] = 1
			elif x == "u":
				f["unique"] = 1
			elif x == "lv":
				f["in_list_view"] = 1
			elif x == "sf":
				f["in_standard_filter"] = 1
			elif x.startswith("d:"):
				f["default"] = x[2:]
			elif x.startswith("f:"):
				f["fetch_from"] = x[2:]
				f["fetch_if_empty"] = 1
		cur["fields"].append(f)
	return doctypes


# ---------------------------------------------------------------- layout
def layout(dt):
	fields = list(dt["fields"])
	is_child = dt["naming"] == "child"

	# convenience: patient_name next to every patient link (parent doctypes)
	if not is_child and dt["name"] != "HMS Patient":
		for i, f in enumerate(fields):
			if f["fieldname"] == "patient" and f["fieldtype"] == "Link":
				fields.insert(
					i + 1,
					{
						"fieldname": "patient_name",
						"fieldtype": "Data",
						"label": "Patient Name",
						"read_only": 1,
						"fetch_from": "patient.patient_name",
						"in_list_view": 1,
						"in_global_search": 1,
					},
				)
				break
	if is_child:
		return fields

	short = [f for f in fields if f["fieldtype"] not in LONG_TYPES | {"Table"}]
	longs = [f for f in fields if f["fieldtype"] in LONG_TYPES and f["fieldtype"] not in WIDE_TYPES]
	wides = [f for f in fields if f["fieldtype"] in WIDE_TYPES]
	tables = [f for f in fields if f["fieldtype"] == "Table"]

	out = []
	half = (len(short) + 1) // 2
	out += short[:half]
	if len(short) > 3:
		out.append({"fieldname": "column_break_main", "fieldtype": "Column Break"})
	out += short[half:]
	for t in tables:
		out.append({"fieldname": f"section_{t['fieldname']}", "fieldtype": "Section Break", "label": t["label"]})
		out.append(t)
	if wides:
		out.append({"fieldname": "section_clinical", "fieldtype": "Section Break", "label": "Notes & Documentation", "collapsible": 0})
		out += wides
	if longs:
		out.append({"fieldname": "section_more", "fieldtype": "Section Break", "label": "More Information"})
		half = (len(longs) + 1) // 2
		out += longs[:half]
		if len(longs) > 1:
			out.append({"fieldname": "column_break_more", "fieldtype": "Column Break"})
		out += longs[half:]
	return out


def permissions(dt):
	if dt["naming"] == "child":
		return []
	mod = dt["module"]
	write, read = MODULE_ROLES[mod]
	write = list(write) + EXTRA_WRITE.get(dt["name"], [])
	perms = []
	full = {"read": 1, "write": 1, "create": 1, "delete": 1, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1}
	for r in ADMIN_ROLES:
		perms.append({"role": r, **full})
	if dt["naming"] == "single":
		perms.append({"role": "Hospital Manager", "read": 1, "write": 1})
		return perms
	for r in dict.fromkeys(write):
		perms.append({"role": r, "read": 1, "write": 1, "create": 1, "report": 1, "export": 1, "print": 1, "email": 1, "share": 1})
	for r in dict.fromkeys(read + READ_ALL):
		if r not in write:
			perms.append({"role": r, "read": 1, "report": 1, "print": 1, "export": 1 if r in READ_ALL else 0})
	return perms


def build_json(dt):
	fields = layout(dt)
	is_child = dt["naming"] == "child"
	is_single = dt["naming"] == "single"
	d = {
		"actions": [],
		"creation": TS,
		"doctype": "DocType",
		"engine": "InnoDB",
		"field_order": [f["fieldname"] for f in fields],
		"fields": fields,
		"index_web_pages_for_search": 0,
		"links": [],
		"modified": TS,
		"modified_by": "Administrator",
		"module": "HMS " + dt["module"],
		"name": dt["name"],
		"owner": "Administrator",
		"permissions": permissions(dt),
		"sort_field": "modified",
		"sort_order": "DESC",
		"states": [],
	}
	if is_child:
		d.update(istable=1, editable_grid=1)
	elif is_single:
		d.update(issingle=1)
	else:
		d.update(
			autoname=dt["naming"],
			naming_rule="Expression (old style)",
			track_changes=1,
			allow_import=1,
		)
		if dt["title"]:
			d["title_field"] = dt["title"]
			d["show_title_field_in_link"] = 1
			names = [f["fieldname"] for f in fields]
			search = [x for x in (dt["title"], "patient_name", "mobile") if x in names and x != "name"]
			d["search_fields"] = ",".join(dict.fromkeys(search))
		for fl in dt["flags"].split(","):
			if fl.startswith("image:"):
				d["image_field"] = fl.split(":", 1)[1]
	return d


CONTROLLER = '''# Copyright (c) 2026, Sudam Rathod and contributors
# For license information, please see license.txt

from frappe.model.document import Document


class {cls}(Document):
	pass
'''


def write(path, content, overwrite=True):
	if not overwrite and os.path.exists(path):
		return
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w") as fh:
		fh.write(content)


def main():
	doctypes = parse()
	modules = []
	for dt in doctypes:
		mod = "HMS " + dt["module"]
		if mod not in modules:
			modules.append(mod)
		mod_dir = os.path.join(APP_ROOT, scrub(mod))
		write(os.path.join(mod_dir, "__init__.py"), "", overwrite=False)
		write(os.path.join(mod_dir, "doctype", "__init__.py"), "", overwrite=False)
		dt_dir = os.path.join(mod_dir, "doctype", scrub(dt["name"]))
		write(os.path.join(dt_dir, "__init__.py"), "", overwrite=False)
		write(os.path.join(dt_dir, scrub(dt["name"]) + ".json"), json.dumps(build_json(dt), indent=1, ensure_ascii=False) + "\n")
		cls = dt["name"].replace(" ", "")
		write(os.path.join(dt_dir, scrub(dt["name"]) + ".py"), CONTROLLER.format(cls=cls), overwrite=False)

		status = next((f for f in dt["fields"] if f["fieldname"] == "status" and f["fieldtype"] == "Select"), None)
		has_active = any(f["fieldname"] == "is_active" for f in dt["fields"])
		if dt["naming"] not in ("child", "single") and (status or has_active):
			if status:
				cmap = {o: color_for(o) for o in status["options"].split("\n")}
				body = (
					f"\tadd_fields: [\"status\"],\n\tget_indicator(doc) {{\n\t\tconst colors = {json.dumps(cmap)};\n"
					"\t\treturn [__(doc.status), colors[doc.status] || \"gray\", \"status,=,\" + doc.status];\n\t},\n"
				)
			else:
				body = (
					"\tadd_fields: [\"is_active\"],\n\tget_indicator(doc) {\n"
					"\t\treturn doc.is_active ? [__(\"Active\"), \"green\", \"is_active,=,1\"] : [__(\"Inactive\"), \"gray\", \"is_active,=,0\"];\n\t},\n"
				)
			write(
				os.path.join(dt_dir, scrub(dt["name"]) + "_list.js"),
				f'frappe.listview_settings["{dt["name"]}"] = {{\n{body}}};\n',
			)

	write(os.path.join(APP_ROOT, "modules.txt"), "\n".join(["Hospital Management", *modules]) + "\n")
	json.dump({"roles": ALL_ROLES, "modules": modules, "doctypes": [d["name"] for d in doctypes]},
		open(os.path.join(os.path.dirname(__file__), "meta.json"), "w"), indent=1)
	print(f"{len(doctypes)} doctypes, {len(modules)} modules, {len(ALL_ROLES)} roles")


if __name__ == "__main__":
	main()
