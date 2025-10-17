import frappe

# API for getting instances
@frappe.whitelist(allow_guest=True)
def getInstance(states=None):
    final_list = []

    # Build filter dynamically based on status
    filters = {}
    if states:
        filters["states"] = states  # e.g., "Active" or "Enabled"

    # Fetch instance list with filters
    data = frappe.get_list(
        "Instances",
        filters=filters,
        fields=["instance", "instance_logo", "instance_name", "states"]
    )

    # Build response
    for instanceData in data:
        final_list.append({
            "instance": instanceData.instance,
            "instance_logo": instanceData.instance_logo,
            "instance_name": instanceData.instance_name,
            "master": 1 if instanceData.instance == "https://erp.silverbluewater.com" else 0,
            "status": instanceData.status
        })

    return final_list
