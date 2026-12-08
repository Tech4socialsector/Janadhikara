"""The eligibility engine: checks people and households against the rules of every Entitlement Scheme.

A scheme's rules are grouped: inside one group every rule must be met (AND); the person qualifies if any group is met
(OR). A rule looks at one field of the person's own profile, of their household, or of their settlement, and gives one of
three results: met, not met, or unknown (the question has not been answered yet). So a scheme gives:

	Eligible      a group is fully met
	Needs info    no group is met, but one could be once the missing answers are collected
	Not eligible  every group has a rule that is not met

Rules are data, never code: the operators come from a fixed list. The result for each person and scheme is kept in an
Entitlement Match (so lists and the dashboard are plain queries) and refreshed when the profile, the household or the
scheme changes, and every night (ages move on)."""

import json

import frappe
from frappe import _
from frappe.utils import cint, date_diff, flt, getdate, now_datetime, nowdate

from janadhikara.city_pack import city_doctype, current_city_code

MET, UNMET, UNKNOWN = "met", "unmet", "unknown"
BASE_DOCTYPE = {"Individual": "Individual Profile", "Household": "Household Profile"}


# ---- reading a value ---------------------------------------------------------


def _blank(value):
	return value is None or value == "" or value == []


def _field_value(doc, fieldname):
	"""The value of a field on a record. Age is worked out from the date of birth when there is one, so it never goes stale."""
	if fieldname == "age" and doc.get("date_of_birth"):
		return int(date_diff(nowdate(), doc.get("date_of_birth")) / 365.25)
	value = doc.get(fieldname)
	# a number field holds 0 until someone answers, so 0 counts as "not answered yet"
	field = frappe.get_meta(doc.doctype).get_field(fieldname)
	if field and field.fieldtype in ("Int", "Float", "Currency", "Percent") and not flt(value):
		return None
	return value


def _numbers(text):
	return [flt(x) for x in str(text or "").replace(";", ",").split(",") if str(x).strip() != ""]


def _words(text):
	"""A value written as comma or line separated choices -> lower-case list."""
	parts = str(text or "").replace("\n", ",").split(",")
	return [p.strip().lower() for p in parts if p.strip()]


def check(operator, actual, wanted):
	"""One rule against one value -> met / unmet / unknown."""
	if operator == "is set":
		return UNMET if _blank(actual) else MET
	if operator == "is not set":
		return MET if _blank(actual) else UNMET
	if _blank(actual):
		return UNKNOWN

	if operator in ("=", "!="):
		same = str(actual).strip().lower() == str(wanted or "").strip().lower()
		return MET if same == (operator == "=") else UNMET
	if operator in (">", ">=", "<", "<="):
		try:
			a, w = flt(actual), flt(wanted)
		except Exception:
			return UNKNOWN
		ok = {">": a > w, ">=": a >= w, "<": a < w, "<=": a <= w}[operator]
		return MET if ok else UNMET
	if operator == "between":
		low_high = _numbers(wanted)
		if len(low_high) != 2:
			return UNKNOWN
		return MET if low_high[0] <= flt(actual) <= low_high[1] else UNMET
	if operator in ("in", "not in"):
		inside = str(actual).strip().lower() in _words(wanted)
		return MET if inside == (operator == "in") else UNMET
	if operator == "contains":
		# a Small Text holding several ticked choices (one per line), or plain text
		haystack = [x.strip().lower() for x in str(actual).splitlines() if x.strip()]
		needle = str(wanted or "").strip().lower()
		return MET if needle in haystack or needle in str(actual).lower() else UNMET
	return UNKNOWN


# ---- the records a rule can look at -------------------------------------------


def individual_doctype():
	return city_doctype("Individual Profile")


def household_doctype():
	return city_doctype("Household Profile")


def build_context(doctype, name):
	"""The records of one person or household, by doctype: {doctype: doc}. A person's household and settlement come with them."""
	ctx = {}
	doc = frappe.get_doc(doctype, name)
	ctx[doctype] = doc
	household = None
	if doctype == individual_doctype() and doc.get("household"):
		household = (
			frappe.get_doc(household_doctype(), doc.household)
			if frappe.db.exists(household_doctype(), doc.household)
			else None
		)
	elif doctype == household_doctype():
		household = doc
	if household:
		ctx[household.doctype] = household
	settlement_dt = city_doctype("Settlement")
	settlement = None
	for source in (doc, household):
		for fieldname in ("settlement", "settlement_intervention_unit"):
			link = source.get(fieldname) if source else None
			if link and frappe.db.exists(settlement_dt, link):
				settlement = frappe.get_doc(settlement_dt, link)
				break
		if settlement:
			break
	if settlement:
		ctx[settlement.doctype] = settlement
	return ctx


def rule_label(rule):
	if rule.get("rule_label"):
		return rule.rule_label
	try:
		meta = frappe.get_meta(rule.rule_doctype)
		field = meta.get_field(rule.rule_field)
		name = (field.label if field else rule.rule_field) or rule.rule_field
	except Exception:
		name = rule.rule_field
	value = "" if rule.operator in ("is set", "is not set") else f" {rule.value or ''}"
	return f"{name} {rule.operator}{value}".strip()


def evaluate_scheme(scheme, ctx):
	"""-> (eligibility, details) for one scheme and one person / household."""
	groups = {}
	for rule in scheme.rules:
		doc = ctx.get(rule.rule_doctype)
		if doc is None:
			result, actual = UNKNOWN, None
		else:
			actual = _field_value(doc, rule.rule_field)
			result = check(rule.operator, actual, rule.value)
		groups.setdefault(cint(rule.group_no) or 1, []).append(
			{
				"label": rule_label(rule),
				"result": result,
				"actual": None if actual is None else str(actual),
				"field": rule.rule_field,
				"doctype": rule.rule_doctype,
			}
		)

	group_results = []
	for rows in groups.values():
		results = {r["result"] for r in rows}
		group_results.append(UNMET if UNMET in results else UNKNOWN if UNKNOWN in results else MET)

	if MET in group_results:
		eligibility = "Eligible"
	elif UNKNOWN in group_results:
		eligibility = "Needs info"
	else:
		eligibility = "Not eligible"
	# the groups, in order, so the screen can show each way of qualifying
	details = [{"group": g, "rows": rows} for g, rows in sorted(groups.items())]
	return eligibility, details


def scheme_applies_here(scheme):
	"""Is this scheme open today, in this city?"""
	if not scheme.enabled or not scheme.rules:
		return False
	if scheme.city_code and scheme.city_code != (current_city_code() or ""):
		return False
	today = getdate(nowdate())
	if scheme.valid_from and getdate(scheme.valid_from) > today:
		return False
	if scheme.valid_to and getdate(scheme.valid_to) < today:
		return False
	return True


def schemes_for(applies_to):
	names = frappe.get_all(
		"Entitlement Scheme", filters={"enabled": 1, "applies_to": applies_to}, pluck="name"
	)
	out = []
	for name in names:
		scheme = frappe.get_doc("Entitlement Scheme", name)
		if scheme_applies_here(scheme):
			out.append(scheme)
	return out


def _title(doc):
	return doc.get("member_name") or doc.get("respondent_name") or doc.get("hhid") or doc.name


# ---- keeping the matches up to date -------------------------------------------


def _save_match(scheme, doc, eligibility, details):
	existing = frappe.db.get_value(
		"Entitlement Match",
		{"scheme": scheme.name, "target_doctype": doc.doctype, "target": doc.name},
		["name", "stage"],
		as_dict=True,
	)
	missing = []
	for group in details:
		for row in group["rows"]:
			if row["result"] == UNKNOWN and row["label"] not in missing:
				missing.append(row["label"])
	values = {
		"eligibility": eligibility,
		"details": json.dumps(details),
		"missing": "\n".join(missing) if eligibility == "Needs info" else "",
		"evaluated_on": now_datetime(),
		"target_title": _title(doc),
		"applies_to": scheme.applies_to,
	}
	if existing:
		frappe.db.set_value("Entitlement Match", existing.name, values, update_modified=False)
		return existing.name
	match = frappe.get_doc(
		{
			"doctype": "Entitlement Match",
			"scheme": scheme.name,
			"target_doctype": doc.doctype,
			"target": doc.name,
			**values,
		}
	)
	match.insert(ignore_permissions=True)
	return match.name


def refresh_record(doctype, name):
	"""Check one person / household against every scheme that applies to it, and keep the matches."""
	if not frappe.db.exists(doctype, name):
		delete_matches_for(doctype, name)
		return
	applies_to = (
		"Individual"
		if doctype == individual_doctype()
		else "Household"
		if doctype == household_doctype()
		else None
	)
	if not applies_to:
		return
	ctx = build_context(doctype, name)
	doc = ctx[doctype]
	kept = set()
	for scheme in schemes_for(applies_to):
		eligibility, details = evaluate_scheme(scheme, ctx)
		kept.add(_save_match(scheme, doc, eligibility, details))
	# a scheme that no longer applies (switched off, closed, rules removed) leaves no stale match behind, unless it has been applied for
	for match in frappe.get_all(
		"Entitlement Match",
		filters={
			"target_doctype": doctype,
			"target": name,
			"name": ["not in", list(kept) or [""]],
			"stage": ["in", ["", None]],
		},
		pluck="name",
	):
		frappe.delete_doc("Entitlement Match", match, ignore_permissions=True, force=True)


def refresh_scheme(scheme_name):
	"""A scheme (or its rules) changed: check everyone against it again."""
	if not frappe.db.exists("Entitlement Scheme", scheme_name):
		return
	scheme = frappe.get_doc("Entitlement Scheme", scheme_name)
	doctype = individual_doctype() if scheme.applies_to == "Individual" else household_doctype()
	if not scheme_applies_here(scheme):
		for match in frappe.get_all(
			"Entitlement Match", filters={"scheme": scheme.name, "stage": ["in", ["", None]]}, pluck="name"
		):
			frappe.delete_doc("Entitlement Match", match, ignore_permissions=True, force=True)
		return
	for name in frappe.get_all(doctype, pluck="name"):
		try:
			ctx = build_context(doctype, name)
			doc = ctx[doctype]
			eligibility, details = evaluate_scheme(scheme, ctx)
			_save_match(scheme, doc, eligibility, details)
		except Exception:
			frappe.log_error(title=f"Entitlement check failed: {scheme.name} / {name}")
	frappe.db.commit()


def delete_matches_for(doctype, name):
	for match in frappe.get_all(
		"Entitlement Match", filters={"target_doctype": doctype, "target": name}, pluck="name"
	):
		frappe.delete_doc("Entitlement Match", match, ignore_permissions=True, force=True)


# ---- hooks ---------------------------------------------------------------------


def _enqueue(method, **kwargs):
	if frappe.flags.in_import or frappe.flags.in_test or frappe.flags.in_patch or frappe.flags.in_migrate:
		return
	frappe.enqueue(method, queue="short", enqueue_after_commit=True, deduplicate=False, **kwargs)


def profile_saved(doc, method=None):
	"""Individual / Household Profile on_update."""
	if frappe.db.count("Entitlement Scheme", {"enabled": 1}) == 0:
		return
	if doc.doctype == individual_doctype():
		_enqueue("janadhikara.entitlements.engine.refresh_record", doctype=doc.doctype, name=doc.name)
	elif doc.doctype == household_doctype():
		# a household's answers count for each member too
		_enqueue("janadhikara.entitlements.engine.refresh_household", name=doc.name)


def refresh_household(name):
	refresh_record(household_doctype(), name)
	for member in frappe.get_all(individual_doctype(), filters={"household": name}, pluck="name"):
		refresh_record(individual_doctype(), member)


def profile_deleted(doc, method=None):
	delete_matches_for(doc.doctype, doc.name)


def scheme_saved(doc, method=None):
	_enqueue("janadhikara.entitlements.engine.refresh_scheme", scheme_name=doc.name)


def nightly():
	"""Ages move on, and a scheme can open or close: check everyone again."""
	for scheme in frappe.get_all("Entitlement Scheme", pluck="name"):
		refresh_scheme(scheme)
