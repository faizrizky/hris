"""One-off rename of the module "Sentra ATS" -> "Sigi ATS" (and sidebar "Sentra People") in a site database.

The app package stays sentra_ats. Frappe has no command for this, so every stored text with the old name is rewritten:
Module Def, the `module` columns, sidebars, dock, routes. Run by release.sh before `bench migrate` with the new image;
`--reverse` undoes it (rollback).

    ../env/bin/python - <site> [--reverse] < rename_app.py     (working directory: frappe-bench/sites)

Prints RENAMED when it changed the database, SKIP when there was nothing to do.
"""

import json
import sys

import frappe

PAIRS = [
	("Sentra ATS", "Sigi ATS"),
	("Sentra People", "Sigi People"),
	("sentra-ats", "sigi-ats"),
	("sentra-people", "sigi-people"),
	("sentra_ats.sentra_ats.", "sentra_ats.sigi_ats."),
]
TEXT_TYPES = ("char", "varchar", "tinytext", "text", "mediumtext", "longtext")


def main(site, reverse=False):
	pairs = [(new, old) for old, new in PAIRS] if reverse else PAIRS
	source = pairs[0][0]
	frappe.init(site=site, sites_path=".")
	frappe.connect()
	if not frappe.db.sql("select name from `tabModule Def` where name = %s", (source,)):
		print("SKIP", site)
		return
	columns = frappe.db.sql(
		"""select c.table_name, c.column_name from information_schema.columns c
		join information_schema.tables t on t.table_schema = c.table_schema and t.table_name = c.table_name
		where c.table_schema = database() and t.table_type = 'BASE TABLE' and c.data_type in %s
		and coalesce(c.generation_expression, '') = ''""",
		(TEXT_TYPES,),
	)
	changed = 0
	frappe.db.begin()
	for table, column in columns:
		for old, new in pairs:
			# instr on the binary value: case-sensitive, and "_" is not a wildcard
			frappe.db.sql(
				f"update `{table}` set `{column}` = replace(`{column}`, %s, %s) where instr(binary `{column}`, %s) > 0",
				(old, new, old),
			)
			changed += frappe.db._cursor.rowcount
	frappe.db.commit()
	config = f"{site}/site_config.json"
	with open(config) as f:
		text = f.read()
	for old, new in pairs:
		text = text.replace(old, new)
	json.loads(text)  # never write a broken config
	with open(config, "w") as f:
		f.write(text)
	print("RENAMED", site, "rows changed:", changed)


if __name__ == "__main__":
	main(sys.argv[1], "--reverse" in sys.argv[2:])
