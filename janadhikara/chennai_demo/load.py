"""Load the masked Chennai demo data (one partner, one cluster) into the shared structure.

    load.run     - partner + staff logins, cluster, settlements, intervention units, streets, households, individuals
    load.remove  - take every demo record out again (anything marked demo_batch = BATCH, and the @demo.test logins)

Data files: <bench>/demo_data/*.json (already masked when they were pulled)."""

import json
import os

import frappe
from frappe.utils import now

BATCH = "chennai-demo"
DOMAIN = "demo.test"
ORG, CLUSTER = "DBSSS", "Pulianthope"
ROLE_OF = {"CO": "ORW", "AC": "Organization Admin", "PM": "Program Manager", "MIS": "Organization Admin", "RCC": "Organization Admin"}
DESK_ROLE = {"ORW": "ORW", "Organization Admin": "Organization Admin", "Program Manager": "Program Manager"}


def _data(name):
	path = os.path.join(frappe.utils.get_bench_path(), "demo_data", f"{name}.json")
	with open(path) as fh:
		return json.load(fh)


def _email(alias):
	# "CO 03 (DBSSS)" -> co03.dbsss@demo.test
	code = alias.split("(")[0].strip().replace(" ", "").lower()
	return f"{code}.{ORG.lower()}@{DOMAIN}"


NAMES = ["Arun", "Bala", "Chitra", "Devi", "Ezhil", "Gowri", "Hari", "Indira", "Jeeva", "Kala", "Lokesh", "Meena", "Naveen", "Padma", "Rajan", "Selvi"]


def _display(alias):
	# "CO 03 (DBSSS)" -> "Chitra - CO" (letters only: the staff register does not take digits)
	code, num = alias.split("(")[0].split()
	return f"{NAMES[(int(num) - 1) % len(NAMES)]} {code}"


def _password():
	path = os.path.join(frappe.utils.get_bench_path(), "DEMO_LOGIN.txt")
	text = open(path).read()
	for line in text.splitlines():
		if line.startswith("demo staff password:"):
			return line.split(":", 1)[1].strip()
	pw = "Demo-" + frappe.generate_hash(length=10)
	with open(path, "a") as fh:
		fh.write(f"\nDemo staff logins: co01.dbsss@{DOMAIN} ... (see Partner Details > DBSSS > staff)\ndemo staff password: {pw}\n")
	return pw


def _bulk(doctype, rows):
	if not rows:
		return
	ts = now()
	fields = ["name", "creation", "modified", "owner", "modified_by", "docstatus", "idx"] + [k for k in rows[0] if k != "name"]
	values = [[r["name"], ts, ts, "Administrator", "Administrator", 0, 0] + [r.get(k) for k in fields[7:]] for r in rows]
	frappe.db.bulk_insert(doctype, fields, values, chunk_size=1000)


def run():
	frappe.flags.mute_emails = True
	frappe.flags.in_import = True
	staff = _data("staff")
	ius, setts, streets = _data("ius"), _data("settlements"), _data("streets")
	hh, ind = _data("households"), _data("individuals")

	# 1. cluster
	if not frappe.db.exists("Cluster", CLUSTER):
		frappe.get_doc({"doctype": "Cluster", "cluster_name": CLUSTER, "enabled": 1, "description": "Chennai demo"}).insert(ignore_permissions=True)

	# 2. staff logins + partner with its staff register
	used = {s[k] for s in streets for k in ("ac_alloted", "added_by_co") if s.get(k)} | {i["area_coordinator_alloted"] for i in ius if i.get("area_coordinator_alloted")}
	pw = _password()
	user_of, rows = {}, []
	for s in staff:
		role = ROLE_OF.get(s["code"])
		if not role or (s["status"] != "On Roll" and s["alias"] not in used):
			continue
		email = _email(s["alias"])
		if not frappe.db.exists("User", email):
			u = frappe.get_doc({
				"doctype": "User", "email": email, "first_name": _display(s["alias"]), "send_welcome_email": 0, "enabled": 1,
				"user_type": "System User", "new_password": pw, "roles": [{"role": DESK_ROLE[role]}],
			})
			u.flags.no_welcome_mail = True
			u.insert(ignore_permissions=True)
		user_of[s["alias"]] = email
		rows.append({"worker_code": email.split("@")[0], "worker_name": _display(s["alias"]), "role": role, "status": "Active", "email": email, "user": email})
	partner = frappe.db.get_value("Partner Details", {"organization_code": ORG})
	if not partner:
		p = frappe.get_doc({
			"doctype": "Partner Details", "organization_name": ORG, "organization_code": ORG, "organization_type": "NGO", "status": "Active",
			"state": "Tamil Nadu", "district": "Chennai", "contact_person": "Demo Contact", "contact_number": "9000000001",
			"email": f"office.{ORG.lower()}@{DOMAIN}", "address": "Demo address, Chennai", "description": "Chennai demo partner (masked staff)", "demo_batch": BATCH, "employees": rows,
		})
		p.insert(ignore_permissions=True)
		partner = p.name
	print("partner", partner, "staff logins", len(rows))

	# 3. settlements -> intervention units -> streets
	sett_name = {}
	for s in setts:
		existing = frappe.db.get_value("Settlement", {"settlement_name": s["name"], "demo_batch": BATCH})
		if existing:
			sett_name[s["name"]] = existing
			continue
		name = frappe.model.naming.make_autoname("SET.####")
		_bulk("Settlement", [{
			"name": name, "settlement_name": s["name"], "partner_organization": partner, "organization_name": ORG, "cluster": CLUSTER,
			"q1_legislative_assembly_constituency": s.get("mla_constituency"), "q2_gmc_zone_number": str(s.get("gcc_zone") or ""),
			"q3_ward_no_city_corporation": str(s.get("gcc_ward") or ""), "q4_age_settlement_overall_years": s.get("settlement_age") or 0,
			"record_date": frappe.utils.today(), "demo_batch": BATCH,
		}])
		sett_name[s["name"]] = name
	iu_sett, iu_ac = {}, {}
	rows = []
	for i in ius:
		iu_sett[i["name"]] = sett_name.get(i["settlement"])
		iu_ac[i["name"]] = user_of.get(i["area_coordinator_alloted"])
		if frappe.db.exists("Intervention Unit", i["name"]):
			continue
		try:
			considered = int(float(i.get("noof_household_considered") or 0))
		except ValueError:
			considered = 0
		rows.append({
			"name": i["name"], "unit_name": i["name"], "settlement": iu_sett[i["name"]], "cluster": CLUSTER, "partner_organization": partner,
			"area_coordinator": iu_ac[i["name"]], "households_considered": considered,
			"line_listing_status": i.get("line_listing_status") if i.get("line_listing_status") in ("Yet to start", "In Progress", "Completed by CO", "Validated by AC") else "In Progress",
			"demo_batch": BATCH,
		})
	_bulk("Intervention Unit", rows)
	street_info, rows = {}, []
	for s in streets:
		co, ac = user_of.get(s["added_by_co"]), user_of.get(s["ac_alloted"]) or iu_ac.get(s["intervention_units"])
		street_info[s["name"]] = (s["intervention_units"], co, ac)
		if frappe.db.exists("Street", s["name"]):
			continue
		rows.append({
			"name": s["name"], "street_name": s["name"], "intervention_unit": s["intervention_units"], "cluster": CLUSTER, "partner_organization": partner,
			"community_organiser": co, "area_coordinator": ac, "street_order": s.get("street_order") or 0,
			"line_listing_status": s.get("line_listingstatus") if s.get("line_listingstatus") in ("Yet to start", "In Progress", "Completed by CO", "Validated by AC") else "In Progress",
			"demo_batch": BATCH,
		})
	_bulk("Street", rows)
	print("settlements", len(sett_name), "units", len(ius), "streets", len(streets))

	# 4. households
	if frappe.db.count("Household Profile", {"demo_batch": BATCH}):
		print("households already loaded - skipping households and individuals")
		frappe.db.commit()
		return
	HH_STATUS = {"Occupied": "Occupied", "Vacant House": "Vacant House", "Moved out": "Moved out"}
	VALID = {"Validated": "Validated"}
	heads = {}
	for p in ind:
		if p.get("head_of_family") and p.get("hhid") not in heads:
			heads[p["hhid"]] = p
	hh_info, rows = {}, []
	for h in hh:
		iu, co, ac = street_info.get(h["street_name"], (h.get("settlement_id"), None, None))
		name = f"CHN-{h['name']}"
		hh_info[h["name"]] = (name, iu, h["street_name"], co)
		head = heads.get(h["name"])
		status = HH_STATUS.get(h.get("survay_status")) or ("Door closed" if h.get("survay_status") else None)
		done = h.get("documentation_status") or ""
		rows.append({
			"name": name, "house_id": h["name"], "hhid": h.get("hhid") or h["name"], "street_name": h["street_name"],
			"household_status": status, "availability_for_survey": h.get("availability_for") or None,
			"respondent_name": h.get("respondent"), "household_head_name": (head or {}).get("name_of_the_individual") or h.get("respondent"),
			"head_sex": (head or {}).get("gender") if (head or {}).get("gender") in ("Male", "Female", "Other") else None,
			"head_age": (head or {}).get("age") or 0,
			"household_label": f"{h.get('hhid') or h['name']} - {h.get('respondent') or 'No respondent'}",
			"member_count": h.get("family_size") or 0,
			"own_house": h.get("is_it_your_own_house") if h.get("is_it_your_own_house") in ("Yes", "No") else None,
			"has_ownership_document": h.get("house_ownership") if h.get("house_ownership") in ("Yes", "No") else None,
			"electricity_supply": h.get("does_the_house_have_electricity_supply") if h.get("does_the_house_have_electricity_supply") in ("Yes", "No") else None,
			"terminally_ill_member": h.get("terminally_ill") if h.get("terminally_ill") in ("Yes", "No") else None,
			"pregnant_woman": h.get("are_there_any_pregnant_women_in_the_family") if h.get("are_there_any_pregnant_women_in_the_family") in ("Yes", "No") else None,
			"person_with_disability": h.get("with_disability_in_the_hh") if h.get("with_disability_in_the_hh") in ("Yes", "No") else None,
			"death_in_family": h.get("death_24months") if h.get("death_24months") in ("Yes", "No") else None,
			"validation_status": VALID.get(h.get("vaildation")) or ("Completed" if done == "Completed" else ("Partially Completed" if status == "Occupied" else None)),
			"consent_given": 1 if h.get("availability_for") == "Going Ahead" else 0,
			"settlement": iu_sett.get(iu), "cluster": CLUSTER, "partner_organization": partner, "organization_name": ORG,
			"assigned_worker": co, "record_date": frappe.utils.today(),
			"intervention_unit": iu if iu in iu_sett else None, "street": h["street_name"] if h["street_name"] in street_info else None,
			"has_ration_card": h.get("availability_ration_card") if h.get("availability_ration_card") in ("Yes", "No") else None,
			"ration_card_type": h.get("type_of_ration_card") or None,
			"health_insurance_status": {"CMCHIS Active": "Active", "Start – CMCHIS not applied": "Not applied", "Rejected": "Rejected"}.get(h.get("cmchis_status"), "Applied" if h.get("cmchis_status") else None),
			"demo_batch": BATCH,
		})
	_bulk("Household Profile", rows)
	print("households", len(rows))

	# 5. individuals
	def yn(v, extra=()):
		v = (v or "").strip()
		if v.startswith("Yes, but"):
			return v if v in extra else "Yes, but correction needed"
		return v if v in ("Yes", "No") + tuple(extra) else None

	EDU = {"Below primary", "Primary", "Middle", "Secondary", "Higher secondary", "Non-technical diploma", "Technical diploma", "Graduate or above", "Illiterate", "Literate without schooling"}
	rows = []
	for p in ind:
		info = hh_info.get(p.get("hhid"))
		if not info:
			continue
		hh_name, iu, street, co = info
		renew = ("Yes, but renewal needed",)
		rows.append({
			"name": f"CHN-IND-{p['name']}", "individual_id": p.get("ipid") or p["name"], "household": hh_name, "hhid": p.get("hhid"),
			"implementing_org": partner, "organization_name": ORG, "cluster": CLUSTER, "settlement_intervention_unit": iu_sett.get(iu),
			"member_name": p.get("name_of_the_individual"), "gender": p.get("gender") if p.get("gender") in ("Male", "Female", "Other") else None,
			"date_of_birth": p.get("dob") or None, "age": p.get("age") or 0,
			"marital_status": p.get("marital_status") if p.get("marital_status") in ("Never Married", "Married", "Separated", "Divorced", "Widowed") else None,
			"highest_education": p.get("highest_level_of_education_attained") if p.get("highest_level_of_education_attained") in EDU else None,
			"currently_studying": yn(p.get("currently_studying")),
			"doc_ration_card": yn(p.get("is_your_name_added_in_the_ration_card")), "doc_aadhaar": yn(p.get("do_you_have_an_aadhar_card")),
			"doc_pan": yn(p.get("do_you_have_a_pan_card")), "doc_voter_id": yn(p.get("voter_id_status")),
			"doc_bank_account": yn(p.get("do_you_have_a_bank_account"), ("Yes, but correction/reactivation needed",)),
			"doc_birth_certificate": yn(p.get("do_you_have_a_birth_certificate")), "doc_caste_certificate": yn(p.get("do_you_have_a_community_certificate")),
			"doc_marriage_certificate": yn(p.get("do_you_have_marriage_certificate")), "doc_income_certificate": yn(p.get("do_you_have_an_income_certificate"), renew),
			"welfare_board_registered": yn(p.get("do_you_have_relevant_welfare_board_registration"), renew),
			"doc_living_certificate": yn(p.get("do_you_have_living_certificate"), renew), "doc_eshram": yn(p.get("eshram")),
			"disability_type": "Yes" if p.get("persons_with_disability") == "Yes" else None,
			"doc_pwd_certificate": yn(p.get("do_you_have_pwd_certificate"), ("Yes, but correction/ renewal needed",)),
			"health_insurance": p.get("are_you_covered_in_any_health_insurence_scheme") or None,
			"person_status": (p.get("status") or "Active").split("-")[0].strip(),
			"validation_status": "Validated" if p.get("validation_status_member_profile") == "Validated" else None,
			"consent_given": 1, "orw_name": co, "record_date": frappe.utils.today(),
			"intervention_unit": iu if iu in iu_sett else None, "street": street if street in street_info else None,
			"demo_batch": BATCH,
		})
	_bulk("Individual Profile", rows)
	frappe.db.commit()
	print("individuals", len(rows))


def remove():
	"""Take all demo records out. Config (papers, schemes, card types) made for the demo goes too."""
	for dt in ("Cockpit Card", "Individual Profile", "Household Profile", "Street", "Intervention Unit", "Settlement",
			"Entitlement Scheme", "Entitlement Paper", "Cockpit Card Type"):
		n = frappe.db.count(dt, {"demo_batch": BATCH})
		frappe.db.delete(dt, {"demo_batch": BATCH})
		print("removed", n, dt)
	for p in frappe.get_all("Partner Details", {"demo_batch": BATCH}, pluck="name"):
		frappe.delete_doc("Partner Details", p, force=1, ignore_permissions=True)
	for u in frappe.get_all("User", {"name": ["like", f"%@{DOMAIN}"]}, pluck="name"):
		frappe.db.delete("ToDo", {"allocated_to": u})
		frappe.delete_doc("User", u, force=1, ignore_permissions=True)
	if frappe.db.exists("Cluster", CLUSTER):
		frappe.delete_doc("Cluster", CLUSTER, force=1, ignore_permissions=True)
	frappe.db.commit()
	print("demo data removed")
