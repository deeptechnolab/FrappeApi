import frappe
from erpnext.accounts.party import get_party_details

logged_in_user = frappe.session.user
employee_name = frappe.db.get_value(
    "Employee", {"user_id": logged_in_user}, ["name", "designation"]
)
sales_person_name = (
    "Sales Team"
    if logged_in_user == "Administrator"
    else (
        frappe.db.get_value("Sales Person", {"employee": employee_name[0]}, "name")
        if employee_name
        else None
    )
)

# Helper function to get the customer group
def getCustomerGroupData():
    cgData = frappe.get_list("Customer Group", filters={"custom_is_lead_group": 1}, fields=["name"])
    return [group.get("name") for group in cgData]


@frappe.whitelist(allow_guest=True)
def getCustomerOrder(type="Team"):
    customer_group_data = getCustomerGroupData()
    result = {group: {"total_amount": 0.0, "total_qty": 0.0} for group in customer_group_data}
    total_amount = 0.0
    total_qty = 0

    if sales_person_name == "Sales Team":
        if type == "Team":
            salesOrderRecords = frappe.get_list("Sales Order", filters={"docstatus": 1}, fields=["*"])
            for data in salesOrderRecords:
                salesOrderDetail = frappe.get_doc("Sales Order", data.get("name"))
                customer_group = get_party_details(salesOrderDetail.customer).get("customer_group")
                if customer_group in result:
                    group_total = data.get("rounded_total", 0.0)
                    group_qty = data.get("total_qty", 0.0)
                    result[customer_group]["total_amount"] += group_total
                    result[customer_group]["total_qty"] += group_qty
                    total_amount += group_total
                    total_qty += group_qty
        elif type == "Self":
            salesOrderRecords = frappe.get_list(
                "Sales Order", filters={"docstatus": 1, "custom_sales_person": sales_person_name}, fields=["*"]
            )
            for data in salesOrderRecords:
                salesOrderDetail = frappe.get_doc("Sales Order", data.get("name"))
                customer_group = get_party_details(salesOrderDetail.customer).get("customer_group")
                if customer_group in result:
                    group_total = data.get("rounded_total", 0.0)
                    group_qty = data.get("total_qty", 0.0)
                    result[customer_group]["total_amount"] += group_total
                    result[customer_group]["total_qty"] += group_qty
                    total_amount += group_total
                    total_qty += group_qty
    else:
        if type == "Team":
            salesOrderRecords = frappe.get_list("Sales Order", filters={"docstatus": 1}, fields=["*"])
            for data in salesOrderRecords:
                salesOrderDetail = frappe.get_doc("Sales Order", data.get("name"))
                customer_group = get_party_details(salesOrderDetail.customer).get("customer_group")
                if customer_group in result:
                    group_total = data.get("rounded_total", 0.0)
                    group_qty = data.get("total_qty", 0.0)
                    result[customer_group]["total_amount"] += group_total
                    result[customer_group]["total_qty"] += group_qty
                    total_amount += group_total
                    total_qty += group_qty
        elif type == "Self":
            salesOrderRecords = frappe.get_list(
                "Sales Order", filters={"docstatus": 1, "custom_sales_person": sales_person_name}, fields=["*"]
            )
            for data in salesOrderRecords:
                salesOrderDetail = frappe.get_doc("Sales Order", data.get("name"))
                customer_group = get_party_details(salesOrderDetail.customer).get("customer_group")
                if customer_group in result:
                    group_total = data.get("rounded_total", 0.0)
                    group_qty = data.get("total_qty", 0.0)
                    result[customer_group]["total_amount"] += group_total
                    result[customer_group]["total_qty"] += group_qty
                    total_amount += group_total
                    total_qty += group_qty  
    return result

