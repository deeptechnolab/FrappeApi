import frappe

# Fetch logged-in user's sales person name or assign "Sales Team"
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

# Helper function to get Item Group names under "Products"
def getItemGroupData():
    item_group_data = frappe.get_list(
        "Item Group", filters={"parent_item_group": "Products"}, fields=["name"]
    )
    return [group.get("name") for group in item_group_data]

@frappe.whitelist(allow_guest=True)
def getItemGroupOrder(type="Team"):
    item_group_data = getItemGroupData()    
    result = {group: {"total_amount": 0.0, "total_qty": 0.0} for group in item_group_data}

    total_amount = 0.0
    total_qty = 0.0

    if sales_person_name == "Sales Team":
        if type == "Team":
            sales_order_records = frappe.get_list("Sales Order", filters={"docstatus": 1}, fields=["name"])
            for record in sales_order_records:
                sales_order = frappe.get_doc("Sales Order", record.get("name"))

                for item in sales_order.get("items"):
                    item_group = item.get("item_group")
                    if item_group in result:
                        group_total = item.get("amount", 0.0)
                        group_qty = item.get("qty", 0.0)
                        result[item_group]["total_amount"] += group_total
                        result[item_group]["total_qty"] += group_qty
                        total_amount += group_total
                        total_qty += group_qty

        elif type == "Self":
            sales_order_records = frappe.get_list(
                "Sales Order", filters={"docstatus": 1, "custom_sales_person": sales_person_name}, fields=["name"]
            )
            for record in sales_order_records:
                sales_order = frappe.get_doc("Sales Order", record.get("name"))

                for item in sales_order.get("items"):
                    item_group = item.get("item_group")
                    if item_group in result:
                        group_total = item.get("amount", 0.0)
                        group_qty = item.get("qty", 0.0)
                        result[item_group]["total_amount"] += group_total
                        result[item_group]["total_qty"] += group_qty
                        total_amount += group_total
                        total_qty += group_qty

    else:
        if type == "Team":
            sales_order_records = frappe.get_list("Sales Order", filters={"docstatus": 1}, fields=["name"])
            for record in sales_order_records:
                sales_order = frappe.get_doc("Sales Order", record.get("name"))
                for item in sales_order.get("items"):
                    item_group = item.get("item_group")
                    if item_group in result:
                        group_total = item.get("amount", 0.0)
                        group_qty = item.get("qty", 0.0)
                        result[item_group]["total_amount"] += group_total
                        result[item_group]["total_qty"] += group_qty
                        total_amount += group_total
                        total_qty += group_qty

        elif type == "Self":
            sales_order_records = frappe.get_list(
                "Sales Order", filters={"docstatus": 1, "custom_sales_person": sales_person_name}, fields=["name"]
            )
            for record in sales_order_records:
                sales_order = frappe.get_doc("Sales Order", record.get("name"))
                for item in sales_order.get("items"):
                    item_group = item.get("item_group")
                    if item_group in result:
                        group_total = item.get("amount", 0.0)
                        group_qty = item.get("qty", 0.0)
                        result[item_group]["total_amount"] += group_total
                        result[item_group]["total_qty"] += group_qty
                        total_amount += group_total
                        total_qty += group_qty
    
    return result
