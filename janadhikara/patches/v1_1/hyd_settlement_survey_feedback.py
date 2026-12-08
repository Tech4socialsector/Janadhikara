import frappe

TABLE = "HYD Settlement Profile"
# Answers saved under the old choices, carried over to the new ones: (field starts with, old answer -> new answer).
# An answer with no match is left alone.
ANSWERS = {
	"q6_5_": {
		"Every house": "Every house with all households",
		"Partially": "Partially with 50% to 75% households",
		"No": "None of the households",
	},
	"q6_9_": {"Yes Partially": "Yes"},
	"q8_1_": {"Very High": "Yes", "High": "Yes", "Medium": "Yes", "Low": "No"},
	"q8_4_": {"Very High": "Yes", "High": "Yes", "Medium": "Yes", "Low": "No"},
	"q9_4_": {"Working": "Yes", "Not-Working": "No"},
}
OCCUPATIONS = {"Domestic labour": "Domestic Worker", "Home makers": "Homemaker", "Housewife": "Homemaker"}
OCCUPATION_FIELDS = ("q7_1_", "q7_2_", "q7_3_", "q7_4_")


def column(prefix, fieldtype=None):
	for df in frappe.get_meta(TABLE).fields:
		if df.fieldname.startswith(prefix) and not df.fieldname.startswith(prefix.rstrip("_") + "a_"):
			return df.fieldname


def execute():
	"""Hyderabad settlement feedback round: 6.1 and 6.10 changed kind of answer, 6.5, 6.9, 8.1, 8.4 and 9.4 got new
	choices, 7.1 to 7.4 renamed two options."""
	if not frappe.db.table_exists(TABLE):
		return
	for prefix, mapping in ANSWERS.items():
		fieldname = column(prefix)
		if fieldname:
			for old, new in mapping.items():
				frappe.db.sql(  # nosemgrep: frappe-semgrep-rules.rules.security.frappe-sql-format-injection
					f"update `tab{TABLE}` set `{fieldname}` = %s where `{fieldname}` = %s", (new, old)
				)

	# 6.17: "Tar Roads" is now "Normal Roads"
	roads = column("q6_17_")
	if roads:
		for (
			name,
			value,
		) in frappe.db.sql(  # nosemgrep: frappe-semgrep-rules.rules.security.frappe-sql-format-injection
			f"select name, `{roads}` from `tab{TABLE}` where `{roads}` like %s", ("%Tar Roads%",)
		):
			frappe.db.set_value(
				TABLE, name, roads, value.replace("Tar Roads", "Normal Roads"), update_modified=False
			)

	# 6.1 is now a single answer: keep the first one that was picked
	water = column("q6_1_")
	if water:
		for (
			name,
			value,
		) in frappe.db.sql(  # nosemgrep: frappe-semgrep-rules.rules.security.frappe-sql-format-injection
			f"select name, `{water}` from `tab{TABLE}` where `{water}` like %s", ("%\n%",)
		):
			first = next((v.strip() for v in value.split("\n") if v.strip()), None)
			frappe.db.set_value(TABLE, name, water, first, update_modified=False)

	for prefix in OCCUPATION_FIELDS:
		fieldname = column(prefix)
		if not fieldname:
			continue
		for (
			name,
			value,
		) in frappe.db.sql(  # nosemgrep: frappe-semgrep-rules.rules.security.frappe-sql-format-injection
			f"select name, `{fieldname}` from `tab{TABLE}` where `{fieldname}` is not null and `{fieldname}` != ''"
		):
			picked = []
			for option in value.split("\n"):
				option = OCCUPATIONS.get(option.strip(), option.strip())
				if option and option not in picked:
					picked.append(option)
			if "\n".join(picked) != value:
				frappe.db.set_value(TABLE, name, fieldname, "\n".join(picked), update_modified=False)
