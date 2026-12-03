"""Generate standard HMS print formats."""

import json
import os
import sys

MOD = os.path.join(sys.argv[1], "hospital_management")
TS = "2026-11-21 14:00:00.000000"

CSS = """
.hms-print { font-family: 'Inter', 'Helvetica Neue', Arial, sans-serif; color: #0f172a; font-size: 12.5px; }
.hms-print .hp-head { display: flex; justify-content: space-between; align-items: center; padding-bottom: 12px;
  border-bottom: 3px solid #0e7490; margin-bottom: 14px; }
.hms-print .hp-brand { display: flex; gap: 12px; align-items: center; }
.hms-print .hp-logo { width: 44px; height: 44px; border-radius: 10px; background: linear-gradient(135deg,#0e7490,#2563eb);
  color: #fff; font-size: 26px; font-weight: 800; text-align: center; line-height: 44px; }
.hms-print .hp-name { font-size: 18px; font-weight: 800; color: #0e7490; }
.hms-print .hp-sub { color: #64748b; font-size: 11px; }
.hms-print .hp-title { text-align: right; }
.hms-print .hp-title h2 { margin: 0; font-size: 17px; letter-spacing: .06em; text-transform: uppercase; color: #1e3a8a; }
.hms-print .hp-title div { color: #64748b; font-size: 11px; }
.hms-print .hp-box { border: 1px solid #cbd5e1; border-radius: 8px; padding: 10px 12px; margin-bottom: 12px; background: #f8fafc; }
.hms-print .hp-grid { width: 100%; border-collapse: collapse; }
.hms-print .hp-grid td { padding: 3px 6px; vertical-align: top; }
.hms-print .hp-grid td.l { color: #64748b; width: 18%; white-space: nowrap; }
.hms-print .hp-grid td.v { font-weight: 600; width: 32%; }
.hms-print h4 { font-size: 12px; text-transform: uppercase; letter-spacing: .06em; color: #0e7490; margin: 14px 0 6px;
  border-bottom: 1px solid #e2e8f0; padding-bottom: 4px; }
.hms-print table.hp-table { width: 100%; border-collapse: collapse; }
.hms-print table.hp-table th { background: #0e7490; color: #fff; text-align: left; padding: 6px 8px; font-size: 11px; }
.hms-print table.hp-table td { padding: 6px 8px; border-bottom: 1px solid #e2e8f0; }
.hms-print table.hp-table tr:nth-child(even) td { background: #f1f5f9; }
.hms-print .hp-flag { color: #b91c1c; font-weight: 700; }
.hms-print .hp-rx { font-size: 30px; font-weight: 800; color: #0e7490; font-family: Georgia, serif; }
.hms-print .hp-sign { margin-top: 40px; display: flex; justify-content: space-between; }
.hms-print .hp-sign div { border-top: 1px solid #94a3b8; padding-top: 4px; min-width: 200px; text-align: center; color: #475569; }
.hms-print .hp-foot { margin-top: 18px; font-size: 10px; color: #94a3b8; text-align: center; border-top: 1px dashed #cbd5e1; padding-top: 6px; }
.hms-print .hp-token { font-size: 44px; font-weight: 800; color: #1d4ed8; text-align: center; letter-spacing: .04em; }
.hms-print .hp-card { border: 2px solid #0e7490; border-radius: 14px; padding: 14px; max-width: 520px; }
"""

HEADER = """
{%- set pid = doc.name if doc.doctype == "HMS Patient" else doc.get("patient") -%}
{%- set branch = doc.get("branch") or (frappe.db.get_value("HMS Patient", pid, "branch") if pid else None) or frappe.db.get_single_value("HMS Settings", "default_branch") -%}
{%- set br = frappe.db.get_value("HMS Hospital Branch", branch, ["branch_name", "phone", "gstin", "hospital"], as_dict=True) if branch else None -%}
{%- set hosp_name = frappe.db.get_value("HMS Hospital", br.hospital if br else frappe.db.get_single_value("HMS Settings", "default_hospital"), "hospital_name") -%}
{% if letter_head and not no_letterhead %}{{ letter_head }}{% else %}
<div class="hp-head">
  <div class="hp-brand"><div class="hp-logo">+</div>
    <div><div class="hp-name">{{ hosp_name or "Hospital" }}</div>
    <div class="hp-sub">{% if br %}{{ br.branch_name }}{% if br.phone %} · ☎ {{ br.phone }}{% endif %}{% if br.gstin %} · GSTIN {{ br.gstin }}{% endif %}{% endif %}</div></div>
  </div>
  <div class="hp-title"><h2>__TITLE__</h2><div>{{ doc.name }}</div></div>
</div>{% endif %}
"""

PATIENT_BOX = """
{%- set pt = frappe.db.get_value("HMS Patient", doc.patient, ["patient_name", "sex", "date_of_birth", "mobile", "blood_group"], as_dict=True) -%}
<div class="hp-box"><table class="hp-grid">
  <tr><td class="l">Patient</td><td class="v">{{ pt.patient_name }}</td><td class="l">UHID</td><td class="v">{{ doc.patient }}</td></tr>
  <tr><td class="l">Sex / DOB</td><td class="v">{{ pt.sex }}{% if pt.date_of_birth %} · {{ frappe.format(pt.date_of_birth, {"fieldtype": "Date"}) }}{% endif %}</td>
      <td class="l">Mobile</td><td class="v">{{ pt.mobile or "" }}</td></tr>
  __EXTRA__
</table></div>
"""

FOOT = """<div class="hp-foot">Printed on {{ frappe.format(frappe.utils.now_datetime(), {"fieldtype": "Datetime"}) }} · This document contains confidential medical information.</div>"""


def page(title, body, extra=""):
	return '<div class="hms-print">' + HEADER.replace("__TITLE__", title) + body.replace("__PATIENT__", PATIENT_BOX.replace("__EXTRA__", extra)) + FOOT + "</div>"


FORMATS = {
	("Patient Registration Card", "HMS Patient"): page("Registration Card", """
<div class="hp-card">
<table class="hp-grid">
  <tr><td class="l">Name</td><td class="v" colspan="3" style="font-size:16px">{{ doc.patient_name }}</td></tr>
  <tr><td class="l">UHID</td><td class="v">{{ doc.name }}</td><td class="l">Blood Group</td><td class="v hp-flag">{{ doc.blood_group or "—" }}</td></tr>
  <tr><td class="l">Sex</td><td class="v">{{ doc.sex }}</td><td class="l">DOB</td><td class="v">{{ doc.get_formatted("date_of_birth") or "—" }}</td></tr>
  <tr><td class="l">Mobile</td><td class="v">{{ doc.mobile }}</td><td class="l">Registered</td><td class="v">{{ frappe.format(doc.registration_date, {"fieldtype": "Date"}) }}</td></tr>
  <tr><td class="l">Emergency</td><td class="v" colspan="3">{{ doc.emergency_contact_name or "" }} {{ doc.emergency_contact_number or "" }}</td></tr>
  <tr><td class="l">Address</td><td class="v" colspan="3">{{ (doc.address or "")|replace("\\n", ", ") }} {{ doc.city or "" }} {{ doc.state or "" }} {{ doc.pincode or "" }}</td></tr>
</table></div>"""),

	("Appointment Slip", "HMS Appointment"): page("Appointment Slip", """
__PATIENT__
<div class="hp-box" style="text-align:center"><div class="hp-sub">TOKEN</div><div class="hp-token">{{ doc.token_number or "—" }}</div></div>
<table class="hp-grid">
  <tr><td class="l">Doctor</td><td class="v">{{ frappe.db.get_value("HMS Healthcare Practitioner", doc.practitioner, "practitioner_name") }}</td>
      <td class="l">Department</td><td class="v">{{ frappe.db.get_value("HMS Department", doc.department, "department_name") }}</td></tr>
  <tr><td class="l">Date</td><td class="v">{{ doc.get_formatted("appointment_date") }}</td>
      <td class="l">Time</td><td class="v">{{ doc.get_formatted("from_time") }} – {{ doc.get_formatted("to_time") }}</td></tr>
  <tr><td class="l">Type</td><td class="v">{{ doc.appointment_type }}</td><td class="l">Status</td><td class="v">{{ doc.status }}</td></tr>
</table>
<p class="hp-sub" style="margin-top:12px">Please arrive 15 minutes before your appointment and bring this slip and previous reports.</p>"""),

	("OPD Prescription", "HMS Prescription"): page("Prescription", """
__PATIENT__
{%- set enc = frappe.db.get_value("HMS Encounter", doc.encounter, ["chief_complaint", "assessment", "advice", "follow_up_date"], as_dict=True) -%}
{% if enc and (enc.chief_complaint or enc.assessment) %}<table class="hp-grid">
  {% if enc.chief_complaint %}<tr><td class="l">Complaint</td><td class="v" colspan="3">{{ enc.chief_complaint }}</td></tr>{% endif %}
  {% if enc.assessment %}<tr><td class="l">Assessment</td><td class="v" colspan="3">{{ enc.assessment }}</td></tr>{% endif %}
  {% if doc.diagnosis %}<tr><td class="l">Diagnosis</td><td class="v" colspan="3">{{ frappe.db.get_value("HMS Diagnosis", doc.diagnosis, "diagnosis_name") }}</td></tr>{% endif %}
</table>{% endif %}
<div class="hp-rx">&#8478;</div>
<table class="hp-table">
  <tr><th>#</th><th>Medicine</th><th>Dose</th><th>Route</th><th>Frequency</th><th>Days</th><th>Qty</th><th>Instructions</th></tr>
  {% for row in doc.items %}<tr><td>{{ loop.index }}</td>
    <td><b>{{ frappe.db.get_value("Item", row.medicine, "item_name") or row.medicine }}</b>{% if not row.substitution_allowed %}<br><small>No substitution</small>{% endif %}</td>
    <td>{{ row.dose }}</td><td>{{ row.route }}</td><td>{{ row.frequency }}</td><td>{{ row.duration_days or "" }}</td>
    <td>{{ row.get_formatted("quantity") }}</td><td>{{ row.instructions or "" }}</td></tr>{% endfor %}
</table>
{% if enc and enc.advice %}<h4>Advice</h4><p>{{ enc.advice }}</p>{% endif %}
{% if enc and enc.follow_up_date %}<p><b>Follow-up:</b> {{ frappe.format(enc.follow_up_date, {"fieldtype": "Date"}) }}</p>{% endif %}
<div class="hp-sign"><div>Date: {{ doc.get_formatted("prescription_date") }}</div>
  <div>{{ frappe.db.get_value("HMS Healthcare Practitioner", doc.prescriber, "practitioner_name") }}<br>
  <small>Reg. No. {{ frappe.db.get_value("HMS Healthcare Practitioner", doc.prescriber, "registration_number") }}</small></div></div>"""),

	("Lab Report", "HMS Lab Result"): page("Laboratory Report", """
{%- set order = frappe.db.get_value("HMS Lab Order", doc.lab_order, ["ordering_practitioner", "order_datetime", "priority"], as_dict=True) -%}
{%- set test = frappe.db.get_value("HMS Lab Order Item", doc.lab_order_item, "lab_test") -%}
__PATIENT__
<h4>{{ frappe.db.get_value("HMS Lab Test", test, "test_name") or test }}</h4>
<table class="hp-table">
  <tr><th>Parameter</th><th>Result</th><th>Unit</th><th>Reference Range</th><th>Flag</th></tr>
  {% for r in doc.result_values %}<tr>
    <td>{{ r.parameter_name }}</td>
    <td class="{{ 'hp-flag' if r.abnormal_flag or r.is_critical else '' }}">{{ r.result_value }}</td>
    <td>{{ r.unit or "" }}</td><td>{{ r.reference_range or "" }}</td>
    <td class="hp-flag">{% if r.is_critical %}CRITICAL{% elif r.abnormal_flag %}Abnormal{% endif %}</td></tr>{% endfor %}
</table>
<div class="hp-sign"><div>Entered by<br>{{ frappe.get_fullname(doc.entered_by) }}</div>
  <div>Verified by<br>{{ frappe.get_fullname(doc.verified_by) if doc.verified_by else "Not verified" }}
  {% if doc.verified_at %}<br><small>{{ doc.get_formatted("verified_at") }}</small>{% endif %}</div></div>
{% if doc.status not in ("Released", "Amended") %}<p class="hp-flag" style="text-align:center;margin-top:10px">PROVISIONAL – NOT RELEASED</p>{% endif %}""",
		extra="""<tr><td class="l">Referred by</td><td class="v">{{ frappe.db.get_value("HMS Healthcare Practitioner", order.ordering_practitioner, "practitioner_name") }}</td>
      <td class="l">Collected / Reported</td><td class="v">{{ frappe.format(order.order_datetime, {"fieldtype": "Datetime"}) }} / {{ doc.get_formatted("result_datetime") }}</td></tr>"""),

	("Discharge Summary", "HMS Discharge Summary"): page("Discharge Summary", """
{%- set adm = frappe.db.get_value("HMS Admission", doc.admission, ["admission_datetime", "discharge_datetime", "ward", "bed", "admitting_practitioner"], as_dict=True) -%}
__PATIENT__
<h4>Diagnosis</h4>
<table class="hp-grid"><tr><td class="l">On admission</td><td class="v" colspan="3">{{ doc.admission_diagnosis or "—" }}</td></tr>
<tr><td class="l">Final</td><td class="v" colspan="3">{{ doc.final_diagnosis }}</td></tr></table>
<h4>Treatment Summary</h4><div>{{ doc.treatment_summary }}</div>
{% if doc.discharge_medication %}<h4>Discharge Medication</h4><div>{{ doc.discharge_medication }}</div>{% endif %}
{% if doc.advice %}<h4>Advice</h4><div>{{ doc.advice }}</div>{% endif %}
{% if doc.follow_up_date %}<p><b>Follow-up on:</b> {{ doc.get_formatted("follow_up_date") }}</p>{% endif %}
<div class="hp-sign"><div>Prepared by<br>{{ frappe.get_fullname(doc.prepared_by) }}</div>
  <div>{{ frappe.db.get_value("HMS Healthcare Practitioner", doc.approved_by, "practitioner_name") }}<br><small>Approved by</small></div></div>""",
		extra="""<tr><td class="l">Admitted</td><td class="v">{{ frappe.format(adm.admission_datetime, {"fieldtype": "Datetime"}) }}</td>
      <td class="l">Discharged</td><td class="v">{{ frappe.format(adm.discharge_datetime, {"fieldtype": "Datetime"}) if adm.discharge_datetime else "—" }}</td></tr>
  <tr><td class="l">Ward / Bed</td><td class="v">{{ adm.ward or "" }} / {{ adm.bed or "" }}</td>
      <td class="l">Consultant</td><td class="v">{{ frappe.db.get_value("HMS Healthcare Practitioner", adm.admitting_practitioner, "practitioner_name") }}</td></tr>"""),
}

for (name, doctype), html in FORMATS.items():
	folder = os.path.join(MOD, "print_format", name.lower().replace(" ", "_"))
	os.makedirs(folder, exist_ok=True)
	open(os.path.join(MOD, "print_format", "__init__.py"), "a").close()
	open(os.path.join(folder, "__init__.py"), "a").close()
	data = {
		"align_labels_right": 0, "creation": TS, "css": CSS.strip(), "custom_format": 1, "default_print_language": "en",
		"disabled": 0, "doc_type": doctype, "docstatus": 0, "doctype": "Print Format", "font_size": 0, "html": html.strip(),
		"idx": 0, "line_breaks": 0, "margin_bottom": 12.0, "margin_left": 12.0, "margin_right": 12.0, "margin_top": 12.0,
		"modified": TS, "modified_by": "Administrator", "module": "Hospital Management", "name": name, "owner": "Administrator",
		"page_number": "Hide", "print_format_builder": 0, "print_format_type": "Jinja", "raw_printing": 0,
		"show_section_headings": 0, "standard": "Yes",
	}
	with open(os.path.join(folder, name.lower().replace(" ", "_") + ".json"), "w") as fh:
		json.dump(data, fh, indent=1)
		fh.write("\n")
print(len(FORMATS), "print formats")
