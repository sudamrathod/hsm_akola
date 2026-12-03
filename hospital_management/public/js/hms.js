// Hospital Management – shared desk helpers
frappe.provide("hms");

hms.open_mapped = function (method, args) {
	// server returns an unsaved document dict; open it in a new form
	return frappe.xcall(method, args).then((doc) => {
		const newdoc = frappe.model.sync(doc)[0];
		frappe.set_route("Form", newdoc.doctype, newdoc.name);
	});
};

hms.call_and_open = function (method, args, doctype, msg) {
	return frappe.xcall(method, args).then((name) => {
		if (msg) frappe.show_alert({ message: msg, indicator: "green" });
		if (doctype && name) frappe.set_route("Form", doctype, name);
	});
};

hms.patient_banner = function (frm, patient) {
	const $wrap = frm.$wrapper.find(".form-page").first();
	$wrap.find(".hms-banner").remove();
	if (!patient || frm.is_new()) return;
	Promise.all([
		frappe.db.get_value("HMS Patient", patient, ["patient_name", "sex", "blood_group", "mobile", "photo", "name"]),
		frappe.xcall("hospital_management.hms_patient_management.doctype.hms_patient.hms_patient.get_patient_summary", { patient }),
	]).then(([r, s]) => {
		const p = r.message || {};
		const esc = frappe.utils.escape_html;
		const initials = (p.patient_name || "?").split(" ").map((w) => w[0]).slice(0, 2).join("").toUpperCase();
		const chips = [
			s.age !== null && s.age !== undefined ? `<span class="hms-chip">${s.age} ${__("yrs")}</span>` : "",
			p.sex ? `<span class="hms-chip">${esc(__(p.sex))}</span>` : "",
			p.blood_group ? `<span class="hms-chip hms-chip-red">🩸 ${esc(p.blood_group)}</span>` : "",
			p.mobile ? `<span class="hms-chip">📞 ${esc(p.mobile)}</span>` : "",
			s.active_admission ? `<span class="hms-chip hms-chip-blue">🛏 ${esc(s.active_admission.ward || "")} / ${esc(s.active_admission.bed || "")}</span>` : "",
			...(s.allergies || []).map((a) => `<span class="hms-chip hms-chip-red">⚠ ${esc(a.substance)} (${esc(a.severity)})</span>`),
		].join("");
		const $b = $(`
			<div class="hms-banner">
				<div class="hms-banner-avatar">${p.photo ? `<img src="${esc(p.photo)}">` : initials}</div>
				<div class="hms-banner-main">
					<h5><a href="/desk/hms-patient/${encodeURIComponent(patient)}">${esc(p.patient_name || patient)}</a>
						<small class="text-muted">· ${esc(patient)}</small></h5>
					<div class="hms-chips">${chips}</div>
				</div>
				<div class="hms-banner-stats">
					<div><b>${s.visits}</b><small>${__("Visits")}</small></div>
					<div><b>${format_currency(s.pending_charges || 0)}</b><small>${__("Unbilled")}</small></div>
				</div>
			</div>`);
		$wrap.prepend($b);
	});
};
