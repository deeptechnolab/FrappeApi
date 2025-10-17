import frappe
from frappe.utils import now

def execute(doctype_name="DocType"):
    dt = frappe.get_doc("DocType", doctype_name)
    if any(f.fieldname == "track_mobile_changes" for f in dt.fields):
        print("Field already exists.")
        return

    dt.append("fields", {
        "fieldname": "track_mobile_changes",
        "label": "Track Mobile Changes",
        "fieldtype": "Check",
        "insert_after": "track_seen",
        "depends_on": "eval:!doc.istable",
        "description": "If enabled, the document is marked as changed on mobile when a user opens it",
        "print_hide": 1,
        "read_only": 0,
        "in_list_view": 0,
        "no_copy": 0,
        "reqd": 0,
        "permlevel": 0,
        "idx": len(dt.fields) + 1,
    })

    # Save the doctype
    dt.save(ignore_permissions=True)
    frappe.db.commit()
    print(f"Field added to {doctype_name}.")

# Call the function for DocType
