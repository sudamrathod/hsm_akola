"""Generate workspace, sidebar, desktop icons, number cards, charts and page records."""

import json
import os
import sys

APP = sys.argv[1]  # .../apps/hospital_management/hospital_management
MOD = os.path.join(APP, "hospital_management")  # "Hospital Management" module folder
TS = "2026-11-21 15:00:00.000000"
MODULE = "Hospital Management"


def scrub(t):
	return t.lower().replace(" ", "_").replace("'", "")


def dump(path, data):
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "w") as fh:
		json.dump(data, fh, indent=1, ensure_ascii=False)
		fh.write("\n")


def base(doctype, name, **kw):
	return {"creation": TS, "docstatus": 0, "doctype": doctype, "idx": 0, "modified": TS,
		"modified_by": "Administrator", "name": name, "owner": "Administrator", **kw}


TODAY = "frappe.datetime.get_today()"

# ------------------------------------------------------------------ number cards
CARDS = [
	("Active Patients", "HMS Patient", "Count", None, [["HMS Patient", "status", "=", "Active"]], None),
	("Today's Appointments", "HMS Appointment", "Count", None,
		[["HMS Appointment", "status", "not in", ["Cancelled", "Rescheduled"]]],
		[["HMS Appointment", "appointment_date", "=", TODAY]]),
	("Patients Waiting", "HMS Queue Entry", "Count", None, [["HMS Queue Entry", "status", "in", ["Waiting", "Called"]]],
		[["HMS Queue Entry", "queue_date", "=", TODAY]]),
	("Inpatients", "HMS Admission", "Count", None,
		[["HMS Admission", "status", "in", ["Admitted", "Active", "Discharge Initiated"]]], None),
	("Available Beds", "HMS Bed", "Count", None, [["HMS Bed", "status", "=", "Available"], ["HMS Bed", "is_active", "=", 1]], None),
	("Pending Lab Orders", "HMS Lab Order", "Count", None,
		[["HMS Lab Order", "status", "not in", ["Released", "Cancelled"]]], None),
	("Unbilled Charges", "HMS Hospital Charge", "Sum", "amount", [["HMS Hospital Charge", "status", "=", "Pending"]], None),
	("Blood Units Available", "HMS Blood Unit", "Count", None, [["HMS Blood Unit", "status", "=", "Available"]], None),
]
for label, dt, fn, field, filters, dyn in CARDS:
	d = base("Number Card", label, label=label, document_type=dt, function=fn, is_public=1, is_standard=1,
		module=MODULE, type="Document Type", filters_json=json.dumps(filters),
		dynamic_filters_json=json.dumps(dyn or []), show_percentage_stats=0, stats_time_interval="Daily")
	if field:
		d["aggregate_function_based_on"] = field
	dump(os.path.join(MOD, "number_card", scrub(label), scrub(label) + ".json"), d)

# ------------------------------------------------------------------ charts
CHARTS = [
	dict(chart_name="Appointments Trend", chart_type="Count", document_type="HMS Appointment",
		based_on="appointment_date", timeseries=1, timespan="Last Month", time_interval="Daily", type="Bar",
		filters_json=json.dumps([["HMS Appointment", "status", "not in", ["Cancelled", "Rescheduled"]]]),
		color="#2490EF"),
	dict(chart_name="Bed Status", chart_type="Group By", document_type="HMS Bed", group_by_based_on="status",
		group_by_type="Count", type="Donut", filters_json=json.dumps([["HMS Bed", "is_active", "=", 1]])),
	dict(chart_name="Admissions Trend", chart_type="Count", document_type="HMS Admission",
		based_on="admission_datetime", timeseries=1, timespan="Last Quarter", time_interval="Weekly", type="Line",
		filters_json=json.dumps([["HMS Admission", "status", "!=", "Cancelled"]]), color="#7C3AED"),
	dict(chart_name="Encounters by Type", chart_type="Group By", document_type="HMS Encounter",
		group_by_based_on="encounter_type", group_by_type="Count", type="Pie", filters_json="[]"),
]
for c in CHARTS:
	d = base("Dashboard Chart", c["chart_name"], is_public=1, is_standard=1, module=MODULE, number_of_groups=0,
		use_report_chart=0, y_axis=[], dynamic_filters_json="[]", timeseries=0, custom_options=json.dumps({"height": 260}))
	d.update(c)
	dump(os.path.join(MOD, "dashboard_chart", scrub(c["chart_name"]), scrub(c["chart_name"]) + ".json"), d)

# ------------------------------------------------------------------ navigation model
SECTIONS = [
	("Front Office", "users", ["HMS Patient", "HMS Appointment", "HMS Queue Entry", "HMS Doctor Schedule", "HMS Patient Consent"]),
	("Clinical", "stethoscope", ["HMS Encounter", "HMS Patient Vital", "HMS Prescription", "HMS Allergy", "HMS Medical History",
		"HMS Procedure Record", "HMS Clinical Progress Note"]),
	("IPD & Nursing", "bed", ["HMS Admission", "HMS Bed Transfer", "HMS Nursing Note", "HMS Medication Administration",
		"HMS Nursing Handover", "HMS Intake Output Entry", "HMS Discharge Summary"]),
	("Diagnostics", "flask-conical", ["HMS Lab Order", "HMS Lab Sample", "HMS Lab Result", "HMS Radiology Order", "HMS Radiology Report"]),
	("Operation Theatre", "scissors", ["HMS OT Booking", "HMS Surgery Record"]),
	("Pharmacy & Billing", "receipt", ["HMS Pharmacy Dispense", "HMS Hospital Charge", "HMS Billing Estimate", "Sales Invoice", "Payment Entry"]),
	("Insurance", "shield-check", ["HMS Pre Authorization", "HMS Insurance Claim", "HMS Insurance Provider", "HMS TPA"]),
	("Blood Bank & Ambulance", "droplet", ["HMS Donor", "HMS Blood Unit", "HMS Blood Issue", "HMS Transfusion Reaction",
		"HMS Ambulance", "HMS Ambulance Booking", "HMS Ambulance Trip"]),
	("Masters", "database", ["HMS Department", "HMS Specialty",
		"HMS Healthcare Practitioner", "HMS Referral Source", "HMS Service Item", "HMS Tariff Schedule", "HMS Diagnosis",
		"HMS Procedure", "HMS Ward", "HMS Room", "HMS Bed", "HMS Lab Test", "HMS Lab Parameter", "HMS Operation Theatre"]),
	("Staff & Equipment", "briefcase", ["HMS Duty Roster", "HMS Equipment Service Log", "HMS Settings"]),
]


def short(dt):
	return dt.replace("HMS ", "")


# sidebar
items = [
	dict(type="Link", label="Hospital Dashboard", link_type="Page", link_to="hms-dashboard", icon="layout-dashboard"),
	dict(type="Link", label="Home", link_type="Workspace", link_to="Hospital Management", icon="home"),
	dict(type="Section Break", label="Hospitals & Portal", link_type="DocType", icon="hospital", indent=1),
	dict(type="Link", label="Hospitals", link_type="DocType", link_to="HMS Hospital", child=1),
	dict(type="Link", label="Branches", link_type="DocType", link_to="HMS Hospital Branch", child=1),
	dict(type="Link", label="Patient Portal", link_type="URL", url="/patient-portal", child=1),
	dict(type="Link", label="Login Page", link_type="URL", url="/hospital-login", child=1),
	dict(type="Link", label="Portal Settings", link_type="DocType", link_to="HMS Settings", child=1),
]
for label, icon, dts in SECTIONS:
	items.append(dict(type="Section Break", label=label, link_type="DocType", icon=icon, indent=1))
	for dt in dts:
		items.append(dict(type="Link", label=short(dt), link_type="DocType", link_to=dt, child=1))
sidebar_items = []
for i, it in enumerate(items, 1):
	row = {"child": 0, "collapsible": 1, "indent": 0, "keep_closed": 0, "show_arrow": 0, "icon": "", "idx": i}
	row.update(it)
	sidebar_items.append(row)
dump(os.path.join(APP, "workspace_sidebar", "hospital_management.json"),
	base("Workspace Sidebar", "Hospital Management", app="hospital_management", header_icon="hospital", items=sidebar_items,
		module=MODULE, standard=1, title="Hospital Management"))

# desktop icons
dump(os.path.join(APP, "desktop_icon", "hospital.json"),
	base("Desktop Icon", "Hospital", app="hospital_management", hidden=0, icon_type="App", label="Hospital",
		link="/desk/hms-dashboard", link_type="External", logo_url="/assets/hospital_management/images/hms-logo.svg",
		roles=[], standard=1))
dump(os.path.join(APP, "desktop_icon", "hospital_management.json"),
	base("Desktop Icon", "Hospital Management", app="hospital_management", hidden=0, icon="hospital", icon_type="Link",
		label="Hospital Management", link_to="Hospital Management", link_type="Workspace Sidebar",
		logo_url="/assets/hospital_management/images/hms-logo.svg", parent_icon="Hospital", restrict_removal=0,
		roles=[], standard=1))

# workspace
content, uid = [], 0


def block(kind, data):
	global uid
	uid += 1
	content.append({"id": f"hms{uid:03d}", "type": kind, "data": data})


block("header", {"text": '<span class="h4"><b>Hospital at a glance</b></span>', "col": 12})
for label, *_ in CARDS:
	block("number_card", {"number_card_name": label, "col": 3})
block("header", {"text": '<span class="h4"><b>Quick actions</b></span>', "col": 12})
SHORTCUTS = [
	("Hospital Dashboard", "Page", "hms-dashboard", "#0EA5E9", None),
	("Register Patient", "DocType", "HMS Patient", "#10B981", "New"),
	("Book Appointment", "DocType", "HMS Appointment", "#6366F1", "New"),
	("Today's Queue", "DocType", "HMS Queue Entry", "#F59E0B", None),
	("Admit Patient", "DocType", "HMS Admission", "#EF4444", "New"),
	("Lab Orders", "DocType", "HMS Lab Order", "#8B5CF6", None),
	("Pharmacy", "DocType", "HMS Pharmacy Dispense", "#14B8A6", None),
	("Billing", "DocType", "HMS Hospital Charge", "#EC4899", None),
]
shortcuts = []
for label, ltype, link, color, view in SHORTCUTS:
	block("shortcut", {"shortcut_name": label, "col": 3})
	s = {"label": label, "type": ltype, "link_to": link, "color": color, "doc_view": view or ""}
	if ltype == "DocType" and link == "HMS Queue Entry":
		s["stats_filter"] = json.dumps([["HMS Queue Entry", "status", "=", "Waiting"]])
	shortcuts.append(s)
block("header", {"text": '<span class="h4"><b>Trends</b></span>', "col": 12})
for c in CHARTS:
	block("chart", {"chart_name": c["chart_name"], "col": 6})
block("header", {"text": '<span class="h4"><b>Modules</b></span>', "col": 12})
links = []
SECTIONS.insert(0, ("Hospitals & Portal", "hospital", ["HMS Hospital", "HMS Hospital Branch", "HMS Settings"]))
for label, icon, dts in SECTIONS:
	block("card", {"card_name": label, "col": 4})
	links.append({"type": "Card Break", "label": label, "icon": icon, "hidden": 0, "link_count": len(dts),
		"is_query_report": 0, "onboard": 0, "link_type": "DocType"})
	for dt in dts:
		links.append({"type": "Link", "label": short(dt), "link_to": dt, "link_type": "DocType", "hidden": 0,
			"is_query_report": 0, "onboard": 0, "link_count": 0, "dependencies": ""})

dump(os.path.join(MOD, "workspace", "hospital_management", "hospital_management.json"),
	base("Workspace", "Hospital Management", app="hospital_management", charts=[{"chart_name": c["chart_name"], "label": c["chart_name"]} for c in CHARTS],
		content=json.dumps(content), custom_blocks=[], for_user="", hide_custom=0, icon="hospital", is_hidden=0,
		label="Hospital Management", links=links, module=MODULE,
		number_cards=[{"label": c[0], "number_card_name": c[0]} for c in CARDS], parent_page="", public=1,
		quick_lists=[], restrict_to_domain="", roles=[], sequence_id=1.0, shortcuts=shortcuts, title="Hospital Management",
		type="Workspace"))

# page
roles = ["System Manager", "HMS Administrator", "Hospital Manager", "Receptionist", "Appointment Desk", "Doctor",
	"Consultant", "Nurse", "Nursing Supervisor", "Billing Executive", "Auditor"]
dump(os.path.join(MOD, "page", "hms_dashboard", "hms_dashboard.json"),
	base("Page", "hms-dashboard", content=None, module=MODULE, page_name="hms-dashboard", roles=[{"role": r} for r in roles],
		script=None, standard="Yes", style=None, system_page=0, title="Hospital Dashboard", icon="hospital"))
open(os.path.join(MOD, "page", "__init__.py"), "a").close()
open(os.path.join(MOD, "page", "hms_dashboard", "__init__.py"), "a").close()
print("design assets written")
