import frappe

# Fetch Task Types
@frappe.whitelist(allow_guest=True)
def getTaskTypes():
    return frappe.get_list("Task Type", fields=["name"])

# Fetch Designations
@frappe.whitelist(allow_guest=True)
def getDesignations():
    return frappe.get_list("Designation", filters={"custom_is_salesperson" : ["!=", 1], "custom_is_parent_sales_person" : ["!=" , 1]}, fields=["name"])

# Fetch Departments 
@frappe.whitelist(allow_guest=True)
def getDepartments():
    return frappe.get_list("Department", fields=["name"])