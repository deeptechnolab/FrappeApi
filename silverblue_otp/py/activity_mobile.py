import frappe
# from frappe.utils import now

@frappe.whitelist(allow_guest=True)

def log_mobile_activity(device_type,model_name,subject,deviceid,ip,status):
        activity = frappe.get_doc({
            "doctype": "Mobile Activity Doctype",
            "device_type": device_type,
            "model_name":model_name,
            "subject":subject,
            "deviceid":deviceid,
            "ip":ip,
            "status":status
            
        })
        activity.insert(ignore_permissions=True)
        frappe.db.commit()
        return{
                "message":"success"
        }

import frappe
import json

def track_doc_change(doc, method):
    if doc.doctype in ["Mobile Activity Doctype", "Version", "Activity Log", "Error Log", "Comment","Scheduled Job Log"]:
        return

    action_map = {
        "after_save": "Saved",
        "on_update": "Updated",
        "on_submit": "Submitted",
        "on_cancel": "Cancelled",
        "on_trash": "Deleted"
    }
    action = action_map.get(method, method)
    print(action)

    changes = {}

    if not doc.flags.in_insert:
        try:
            old_doc = frappe.get_doc(doc.doctype, doc.name).as_dict()
            for field in doc.meta.fields:
                fname = field.fieldname
                if fname and doc.get(fname) != old_doc.get(fname):
                    changes[fname] = {
                        "before": old_doc.get(fname),
                        "after": doc.get(fname)
                    }
        except Exception:
            pass  # in case doc doesn't exist

    frappe.get_doc({
        "doctype": "Mobile Activity Doctype",
        "reference_doctype": doc.doctype,
        "reference_name": doc.name,
        # "event_type": action,
        # "changes_json": json.dumps(changes, indent=2) if changes else "{}",
        # "changed_by": frappe.session.user if frappe.session.user else "Guest"
    }).insert(ignore_permissions=True)



import frappe
import json
import datetime

def get_tracked_doctypes():
    """
    Fetch all Doctypes where `track_mobile_changes` field exists and is checked (1).
    """
    tracked_doctypes = []

    all_doctypes = frappe.get_all("DocType", filters={"issingle": 0}, pluck="name")

    for doctype in all_doctypes:
        meta = frappe.get_meta(doctype)
        if hasattr(meta, "track_mobile_changes") and getattr(meta, "track_mobile_changes") == 1:
            tracked_doctypes.append(doctype)

    return tracked_doctypes

def json_default(value):
    if isinstance(value, (datetime.date, datetime.datetime)):
        return value.isoformat()
    return str(value)
def track_doc_change(doc, method):
    tracked_doctypes = frappe.cache().get_value("tracked_mobile_doctypes")
    if not tracked_doctypes:
        tracked_doctypes = get_tracked_doctypes()
        frappe.cache().set_value("tracked_mobile_doctypes", tracked_doctypes)

    if doc.doctype not in tracked_doctypes:
        return

    action_map = {
        "after_save": "Saved",
        "on_update": "Update",
        "on_submit": "Submit",
        "on_cancel": "Cancel",
        "on_trash": "Delete"
    }
    action = action_map.get(method, method)

    changes = {}

    # Only compare fields if this is an update
    if not doc.flags.in_insert:
        try:
            old_doc = doc.get_doc_before_save()
            if old_doc:
                for field in doc.meta.fields:
                    fname = field.fieldname
                    if fname and doc.get(fname) != old_doc.get(fname):
                        changes[fname] = {
                            "before": old_doc.get(fname),
                            "after": doc.get(fname)
                        }
        except Exception as e:
            frappe.log_error(f"Error tracking changes for {doc.doctype} {doc.name}: {e}")
            return

    # Handle date and datetime serialization
    import datetime
    def json_default(value):
        if isinstance(value, (datetime.date, datetime.datetime)):
            return value.isoformat()
        return str(value)

    changes_json = json.dumps(changes, indent=2, ensure_ascii=False, default=json_default)

    # Only insert if there are changes
    if changes:
        frappe.get_doc({
            "doctype": "Mobile Activity Doctype",
            "reference_doctype": doc.doctype,
            "reference_name": doc.name,
            "action": action,
            "changes": changes_json
        }).insert(ignore_permissions=True)
