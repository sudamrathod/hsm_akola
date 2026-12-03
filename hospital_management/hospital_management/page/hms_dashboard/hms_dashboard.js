// Hospital Dashboard – live overview for front office, wards and management.

const HMS_ICONS = {
	calendar: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
	users: '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
	bed: '<path d="M2 4v16M2 8h18a2 2 0 0 1 2 2v10M2 17h20M6 8v9"/>',
	activity: '<path d="M22 12h-4l-3 9L9 3l-3 9H2"/>',
	"flask-conical": '<path d="M10 2v7.31M14 9.3V2M8.5 2h7M14 9.3a6.5 6.5 0 1 1-4 0"/><path d="M5.52 16h12.96"/>',
	receipt: '<path d="M4 2v20l2-1 2 1 2-1 2 1 2-1 2 1 2-1 2 1V2l-2 1-2-1-2 1-2-1-2 1-2-1-2 1Z"/><path d="M16 8h-6a2 2 0 1 0 0 4h4a2 2 0 1 1 0 4H8M12 17.5v-11"/>',
	droplet: '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5C6 11.1 5 13 5 15a7 7 0 0 0 7 7z"/>',
	scissors: '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.12 15.88M14.47 14.48 20 20M8.12 8.12 12 12"/>',
	plus: '<path d="M12 5v14M5 12h14"/>',
	refresh: '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
	clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
	stethoscope: '<path d="M4.8 2.3A.3.3 0 1 0 5 2H4a2 2 0 0 0-2 2v5a6 6 0 0 0 6 6 6 6 0 0 0 6-6V4a2 2 0 0 0-2-2h-1a.2.2 0 1 0 .3.3"/><path d="M8 15v1a6 6 0 0 0 6 6 6 6 0 0 0 6-6v-4"/><circle cx="20" cy="10" r="2"/>',
};

function hms_icon(name, size = 20) {
	return `<svg xmlns="http://www.w3.org/2000/svg" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none"
		stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${HMS_ICONS[name] || ""}</svg>`;
}

frappe.pages["hms-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Hospital Dashboard"), single_column: true });
	wrapper.hms = new HMSDashboard(page, wrapper);
};

frappe.pages["hms-dashboard"].on_page_show = function (wrapper) {
	wrapper.hms && wrapper.hms.refresh();
};

class HMSDashboard {
	constructor(page, wrapper) {
		this.page = page;
		this.$body = $('<div class="hms-dash"></div>').appendTo(page.main);
		this.branch = page.add_field({
			fieldtype: "Link", options: "HMS Hospital Branch", fieldname: "branch", label: __("Branch"),
			placeholder: __("All Branches"), change: () => this.refresh(),
		});
		page.set_secondary_action(__("Refresh"), () => this.refresh(), "refresh");
		this.$body.on("click", "[data-route]", (e) => {
			const route = $(e.currentTarget).attr("data-route");
			if (route) {
				frappe.router.push_state(route);
				frappe.router.route();
			}
		});
		this.$body.on("click", "[data-new]", (e) => frappe.new_doc($(e.currentTarget).attr("data-new")));
		this.timer = setInterval(() => document.visibilityState === "visible" && this.is_visible() && this.refresh(true), 60000);
		this.refresh();
	}

	is_visible() {
		return frappe.get_route_str() === "hms-dashboard";
	}

	refresh(silent) {
		if (!silent) this.$body.addClass("hms-loading");
		frappe.xcall("hospital_management.hospital_management.page.hms_dashboard.hms_dashboard.get_dashboard_data", {
			branch: this.branch.get_value() || null,
		}).then((d) => {
			this.$body.removeClass("hms-loading");
			this.render(d);
		});
	}

	render(d) {
		const esc = frappe.utils.escape_html;
		const hour = new Date().getHours();
		const greet = hour < 12 ? __("Good morning") : hour < 17 ? __("Good afternoon") : __("Good evening");
		const actions = [
			["HMS Patient", __("Register Patient")], ["HMS Appointment", __("Book Appointment")],
			["HMS Admission", __("Admit Patient")], ["HMS Lab Order", __("Lab Order")],
		].filter(([dt]) => frappe.model.can_create(dt));

		this.$body.html(`
			<section class="hms-hero">
				<div>
					<div class="hms-hero-date">${hms_icon("clock", 14)} ${frappe.datetime.str_to_user(d.today)} · ${moment().format("dddd")}</div>
					<h2>${greet}, ${esc((d.user || "").split(" ")[0])}</h2>
					<p>${__("Here is what is happening in your hospital today.")}</p>
				</div>
				<div class="hms-hero-actions">
					${actions.map(([dt, label]) => `<button class="hms-pill" data-new="${dt}">${hms_icon("plus", 14)} ${label}</button>`).join("")}
				</div>
			</section>

			<section class="hms-kpis">
				${d.kpis.map((k) => `
					<div class="hms-kpi" data-route="${esc(k.route)}">
						<div class="hms-kpi-icon hms-c-${k.color}">${hms_icon(k.icon, 22)}</div>
						<div class="hms-kpi-body">
							<div class="hms-kpi-label">${__(k.label)}</div>
							<div class="hms-kpi-value">${esc(String(k.value))}</div>
							${k.sub ? `<div class="hms-kpi-sub">${esc(k.sub)}</div>` : ""}
						</div>
					</div>`).join("")}
			</section>

			<section class="hms-grid">
				<div class="hms-card hms-span-2">
					<div class="hms-card-head">
						<h4>${hms_icon("bed", 18)} ${__("Bed Board")}</h4>
						<div class="hms-legend">${["Available", "Occupied", "Reserved", "Cleaning", "Maintenance", "Blocked"]
							.map((s) => `<span><i class="hms-dot hms-bed-${s.toLowerCase()}"></i>${__(s)}</span>`).join("")}</div>
					</div>
					${d.beds.length ? d.beds.map((w) => `
						<div class="hms-ward">
							<div class="hms-ward-title">${esc(w.ward)} <span class="hms-tag">${esc(w.type || "")}</span>
								<span class="hms-ward-count">${w.beds.filter((b) => b.status === "Available").length}/${w.beds.length} ${__("free")}</span></div>
							<div class="hms-beds">
								${w.beds.map((b) => `
									<div class="hms-bed hms-bed-${b.status.toLowerCase()}"
										data-route="${b.admission ? "/desk/hms-admission/" + encodeURIComponent(b.admission) : "/desk/hms-bed/" + encodeURIComponent(b.name)}"
										title="${esc(b.status + (b.patient ? " · " + b.patient : ""))}">
										<b>${esc(b.number)}</b><small>${esc(b.patient ? b.patient.split(" ")[0] : __(b.status))}</small>
									</div>`).join("")}
							</div>
						</div>`).join("") : this.empty(__("No wards or beds configured yet."), "HMS Ward")}
				</div>

				<div class="hms-card">
					<div class="hms-card-head"><h4>${hms_icon("users", 18)} ${__("Live Queue")}</h4>
						<a class="hms-link" data-route="/desk/hms-queue-entry">${__("View all")}</a></div>
					${d.queue.length ? `<div class="hms-queue">${d.queue.map((q) => `
						<div class="hms-queue-row" data-route="/desk/hms-queue-entry/${encodeURIComponent(q.name)}">
							<span class="hms-token">${esc(q.token || "-")}</span>
							<div class="hms-queue-who"><b>${esc(q.patient)}</b><small>${hms_icon("stethoscope", 12)} ${esc(q.doctor || "")}</small></div>
							<span class="hms-wait ${q.wait > 60 ? "hms-wait-red" : q.wait > 30 ? "hms-wait-orange" : ""}">${q.wait}m</span>
							<span class="hms-status hms-st-${frappe.scrub(q.status)}">${__(q.status)}</span>
						</div>`).join("")}</div>` : this.empty(__("Nobody is waiting right now."))}
					${d.doctors.length ? `<div class="hms-subhead">${__("Doctor load today")}</div>
						${d.doctors.map((x) => `<div class="hms-load"><span>${esc(x.name)}</span>
							<div class="hms-bar"><div style="width:${x.total ? Math.round((x.done * 100) / x.total) : 0}%"></div></div>
							<small>${x.done}/${x.total}</small></div>`).join("")}` : ""}
				</div>

				<div class="hms-card">
					<div class="hms-card-head"><h4>${hms_icon("droplet", 18)} ${__("Blood Stock")}</h4>
						<a class="hms-link" data-route="/desk/hms-blood-unit?status=Available">${__("Units")}</a></div>
					${d.blood.length ? `<div class="hms-blood">${d.blood.map((b) => `
						<div class="hms-blood-tile ${b.units === 0 ? "hms-blood-out" : b.units < 3 ? "hms-blood-low" : ""}">
							<b>${esc(b.group)}</b><span>${b.units}</span></div>`).join("")}</div>`
						: this.empty(__("Blood bank not in use."))}
				</div>

				<div class="hms-card">
					<div class="hms-card-head"><h4>${hms_icon("scissors", 18)} ${__("Theatre Today")}</h4>
						<a class="hms-link" data-route="/desk/hms-ot-booking">${__("Schedule")}</a></div>
					${d.ot.length ? d.ot.map((o) => `
						<div class="hms-ot" data-route="/desk/hms-ot-booking/${encodeURIComponent(o.name)}">
							<span class="hms-ot-time">${moment(o.planned_start).format("HH:mm")}</span>
							<div><b>${esc(o.patient_name || "")}</b><small>${esc(o.ot)}</small></div>
							<span class="hms-status hms-st-${frappe.scrub(o.status)}">${__(o.status)}</span>
						</div>`).join("") : this.empty(__("No surgeries scheduled today."))}
				</div>
			</section>`);
	}

	empty(msg, new_doctype) {
		return `<div class="hms-empty">${msg}${new_doctype && frappe.model.can_create(new_doctype)
			? ` <a data-new="${new_doctype}">${__("Create one")}</a>` : ""}</div>`;
	}
}
