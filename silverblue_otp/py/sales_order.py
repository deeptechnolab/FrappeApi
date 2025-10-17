import frappe
from frappe import _
from frappe.utils import now_datetime
from silverblue_otp.utils.commonAPIs import logged_in_sales_person_details
from erpnext.accounts.party import get_party_details
from collections import defaultdict
from num2words import num2words


@frappe.whitelist(allow_guest=True)
def get_customer():
    """
    Get customer details by customer name.
    """
    customer = frappe.get_all("Customer", fields=["name"])

    if not customer:
        return {"message": _("Customer not found"), "data": None}

    return {"message": _("Customer List"), "data": customer}


@frappe.whitelist(allow_guest=True)
def get_customer_group():

    customer = frappe.get_all("Customer Group", fields=["name"])

    if not customer:
        return {"message": _("Customer not found"), "data": None}

    return {"message": _("Customer List"), "data": customer}


@frappe.whitelist(allow_guest=True)
def create_customer(
    customer_name,
    customer_group,
    email,
    mobile,
    territory="All Territories",
    customer_type="Individual",
):

    if not (customer_name and customer_group and territory):
        frappe.throw(_("Customer name, group, and territory are required"))

    if frappe.db.exists("Customer", {"customer_name": customer_name}):
        return {"message": _("Customer already exists")}

    customer_doc = frappe.get_doc(
        {
            "doctype": "Customer",
            "customer_name": customer_name,
            "customer_group": customer_group,
            "territory": territory,
            "customer_type": customer_type,
            "custom_sales_person": frappe.session.user,
            "custom_mobile": mobile,
            "custom_email": email,
        }
    )
    customer_doc.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "message": _("Customer created successfully"),
        "customer_id": customer_doc.name,
    }


@frappe.whitelist(allow_guest=True)
def get_items():
    items = frappe.get_all(
        "Item",
        filters={"has_variants": 0, "disabled": 0},
        fields=["name", "item_name", "item_group", "stock_uom"],
    )

    return items


@frappe.whitelist(allow_guest=True)
def get_uom():
    """
    Fetch the UOM (Unit of Measure) values for 'Nos' and 'Box'.
    Returns a list of UOMs.
    """
    uom_list = frappe.get_all("UOM", filters={"uom_name": ["in", ["Nos", "Box"]]})

    if uom_list:
        return {"message": uom_list}
    else:
        return {"message": _("No UOM found")}


# @frappe.whitelist(allow_guest=True)
# def create_sales_order(customer, items, delivery_date, tax_category=None, transaction_date=None, **kwargs):
#     try:
#         if not (customer and items and delivery_date):
#             frappe.throw(_("Customer, items, and delivery date are required."))

#         employee = frappe.get_doc("Employee", {"user_id": frappe.session.user})
#         sales_person = frappe.get_doc("Sales Person", {"employee": employee.name})

#         taxes_and_charges_template = frappe.get_doc("Sales Taxes and Charges Template", {"tax_category": tax_category})

#         taxes = []
#         for tax in taxes_and_charges_template.taxes:
#             taxes.append({
#                 "charge_type": tax.charge_type,
#                 "account_head": tax.account_head,
#                 "rate": tax.rate,
#                 "description": tax.description,
#                 "included_in_print_rate": tax.included_in_print_rate
#             })

#         so_doc = frappe.get_doc({
#             "doctype": "Sales Order",
#             "customer": customer,
#             "delivery_date": delivery_date,
#             "custom_sales_person": sales_person.name,
#             "transaction_date": transaction_date or frappe.utils.nowdate(),
#             "items": [
#                 {
#                     "item_code": item["item_code"],
#                     "qty": item["qty"],
#                     "rate": item.get("rate", 0),
#                     "uom": item.get("uom", 0)
#                 }
#                 for item in items
#             ],
#             "tax_category": tax_category,
#             "taxes_and_charges": taxes_and_charges_template.name,
#             "taxes": taxes
#         })

#         for key, value in kwargs.items():
#             if hasattr(so_doc, key):
#                 setattr(so_doc, key, value)

#         so_doc.insert(ignore_permissions=True)
#         frappe.db.commit()

#         return {
#             "status": "success",
#             "message": _("Sales Order created successfully"),
#             "sales_order_id": so_doc.name
#         }

#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "Create Sales Order Error")
#         return {
#             "status": "error",
#             "message": _("Failed to create sales order. Please try again."),
#             "error": str(e)
#         }


@frappe.whitelist(allow_guest=True)
def create_sales_order(
    customer,
    items,
    delivery_date,
    tax_category=None,
    custom_delivery_priority=None,
    custom_remark=None,
    custom_start_time=None,
    custom_end_time=None,
    **kwargs,
):
    try:
        employee = frappe.db.get_value(
            "Employee",
            {"user_id": frappe.session.user},
            ["name", "company"],
            as_dict=True,
        )
        company = employee.get("company")
        sales_person = frappe.db.get_value(
            "Sales Person", {"employee": employee["name"]}, "name"
        )
        if tax_category:
            taxes_and_charges_template = frappe.get_doc(
                "Sales Taxes and Charges Template",
                {"tax_category": tax_category, "Company": company},
            )

        else:
            frappe.throw(_("Tax Category is required."))
        taxes = []
        for tax in taxes_and_charges_template.taxes:
            account_company = frappe.get_value("Account", tax.account_head, "company")
            if account_company != company:
                frappe.throw(
                    _("Tax account {0} does not belong to company {1}.").format(
                        tax.account_head, company
                    )
                )
            taxes.append(
                {
                    "charge_type": tax.charge_type,
                    "account_head": tax.account_head,
                    "rate": tax.rate,
                    "description": tax.description,
                }
            )
        # company_address = frappe.db.get_value(
        #     "Address", {"is_your_company_address": 1, "address_title": company}, "name"
        # )
        # if not company_address:
        #     frappe.throw(_("Company Address is required to create a Sales Order."))
        so_doc = frappe.get_doc(
            {
                "doctype": "Sales Order",
                "custom_delivery_priority": custom_delivery_priority,
                "custom_remark": custom_remark,
                "custom_start_time": custom_start_time,
                "custom_end_time": custom_end_time,
                "customer": customer,
                "delivery_date": delivery_date,
                "custom_sales_person": sales_person,
                "company": company,
                "items": [
                    {
                        "item_code": item.get("item_code"),
                        "qty": item.get("qty"),
                        "uom": item.get("uom", 0),
                    }
                    for item in items
                ],
                "tax_category": tax_category,
                "taxes_and_charges": taxes_and_charges_template,
                "taxes": taxes,
            }
        )
        for key, value in kwargs.items():
            if hasattr(so_doc, key):
                setattr(so_doc, key, value)
        so_doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return {
            "status": "success",
            "message": _("Sales Order created successfully."),
            "sales_order_id": so_doc.name,
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Sales Order Error")
        return {
            "status": "error",
            "message": _("Failed to create sales order. Please try again."),
            "error": str(e),
        }


# @frappe.whitelist(allow_guest=True)
# def update_sales_order(sales_order_id, items, delivery_date=None, customer=None):
#     try:
#         so_doc = frappe.get_doc("Sales Order", sales_order_id)

#         if not items:
#             frappe.throw(_("Items are required for update."))

#         if delivery_date:
#             so_doc.delivery_date = delivery_date

#         if customer:
#             so_doc.customer = customer

#         so_doc.set("items", [])

#         for item in items:
#             so_doc.append("items", {
#                 "item_code": item["item_code"],
#                 "qty": item["qty"],
#                 "rate": item.get("rate", 0),
#                 "uom": item.get("uom", "Nos")
#             })

#         so_doc.save(ignore_permissions=True)
#         frappe.db.commit()

#         return {
#             "status": "success",
#             "message": _("Sales Order updated successfully."),
#             "sales_order_id": so_doc.name
#         }

#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "Update Sales Order Error")
#         return {
#             "status": "error",
#             "message": _("Failed to update sales order. Please try again."),
#             "error": str(e)
#         }


@frappe.whitelist(allow_guest=True)
def submit_sales_order(sales_order_id):
    try:
        so_doc = frappe.get_doc("Sales Order", sales_order_id)
        if so_doc.docstatus == 1:
            frappe.throw(_("Sales Order is already submitted."))
        so_doc.submit()
        frappe.db.commit()
        return {
            "status": "success",
            "message": _("Sales Order submitted successfully."),
            "sales_order_id": so_doc.name,
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Submit Sales Order Error")
        return {
            "status": "error",
            "message": _("Failed to submit sales order. Please try again."),
            "error": str(e),
        }


# @frappe.whitelist(allow_guest=True)
# def update_sales_order(
#     sales_order_id,
#     items,
#     delivery_date=None,
#     customer=None,
#     tax_category=None,
#     company=None,
# ):
#     try:
#         so_doc = frappe.get_doc("Sales Order", sales_order_id)

#         if not items:
#             frappe.throw(_("Items are required for update."))

#         if delivery_date:
#             so_doc.delivery_date = delivery_date

#         if customer:
#             so_doc.customer = customer

#         so_doc.set("items", [])
#         for item in items:
#             so_doc.append(
#                 "items",
#                 {
#                     "item_code": item["item_code"],
#                     "qty": item["qty"],
#                     "rate": item.get("rate", 0),
#                     "uom": item.get("uom", "Nos"),
#                 },
#             )

#         if tax_category:
#             so_doc.tax_category = tax_category
#             taxes_and_charges_template = frappe.get_doc(
#                 "Sales Taxes and Charges Template",
#                 {"tax_category": tax_category, "Company": company},
#             )

#             so_doc.taxes_and_charges = taxes_and_charges_template.name

#             so_doc.set("taxes", [])
#             for tax in taxes_and_charges_template.taxes:
#                 so_doc.append(
#                     "taxes",
#                     {
#                         "charge_type": tax.charge_type,
#                         "account_head": tax.account_head,
#                         "rate": tax.rate,
#                         "description": tax.description,
#                         "included_in_print_rate": tax.included_in_print_rate,
#                     },
#                 )

#         so_doc.save(ignore_permissions=True)
#         frappe.db.commit()

#         return {
#             "status": "success",
#             "message": _("Sales Order updated successfully."),
#             "sales_order_id": so_doc.name,
#         }

#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "Update Sales Order Error")
#         return {
#             "status": "error",
#             "message": _("Failed to update sales order. Please try again."),
#             "error": str(e),
#         }


# Get Sales Order
# @frappe.whitelist(allow_guest=True)
# def get_sales_order(salesPersonEmailId):
#     sales_person_name = frappe.call(
#         "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
#         sales_person_id=salesPersonEmailId,
#     ).get("sales_person")

#     sales_order_records = frappe.get_list(
#         "Sales Order",
#         filters={"custom_sales_person": sales_person_name},
#         fields=["name", "customer", "delivery_date", "transaction_date", "status"]
#     )

#     final_record = []

#     for data in sales_order_records:
#         customer_details = frappe.get_doc("Customer", data.customer)

#         items = []

#         sales_order_doc = frappe.get_doc("Sales Order", data.name)

#         for item in sales_order_doc.items:
#             items.append({
#                 "item_code": item.item_code,
#                 "item_name": item.item_name,
#                 "qty": item.qty,
#                 "rate": item.rate,
#                 "amount": item.amount
#             })

#         final_record.append({
#             "sales_order_id": data.name,
#             "customer_name": customer_details.customer_name,
#             "delivery_date": data.delivery_date,
#             "transaction_date": data.transaction_date,
#             "status": data.status,
#             "items": items
#         })

#     return final_record


@frappe.whitelist(allow_guest=True)
def get_sales_order(
    salesPersonEmailId,
    filter=None,
    customer=None,
    company=None,
    isTeam="Self",
    limit=None,
    search_sales_person_email=None,
):
    sales_person_name = frappe.call(
        "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
        sales_person_id=salesPersonEmailId,
    ).get("sales_person")

    filters = {}

    if isTeam == "Self":
        filters["custom_sales_person"] = sales_person_name

    elif isTeam == "Team":
        team_salespersons = frappe.get_all(
            "Sales Person",
            filters={"name": ["!=", sales_person_name]},
            fields=[
                "name",
                "employee",
            ],
        )

        if search_sales_person_email:
            team_salespersons = [
                sp
                for sp in team_salespersons
                if sp.employee
                and sp.employee.lower() == search_sales_person_email.lower()
            ]

        if not team_salespersons:
            return []  # No matching team member found

        filters["custom_sales_person"] = [
            "in",
            [sp["name"] for sp in team_salespersons],
        ]

    if filter == "Customer" and customer:
        contact_name = frappe.get_value("Contact", {"first_name": customer}, "name")
        if contact_name:
            linked_customer = frappe.get_value(
                "Dynamic Link",
                {"parent": contact_name, "link_doctype": "Customer"},
                "link_name",
            )
            if linked_customer:
                filters["customer"] = linked_customer

    elif filter == "Organization" and company:
        filters["customer_name"] = ["like", f"%{company}%"]

    elif customer and "customer" not in filters:
        filters["customer"] = customer

    filters["docstatus"] = ["<", 2]

    sales_order_records = frappe.get_list(
        "Sales Order",
        filters=filters,
        fields=[
            "name",
            "customer",
            "delivery_date",
            "transaction_date",
            "docstatus",
            "tax_category",
            "contact_person",
            "custom_remark",
            "custom_delivery_priority",
            "custom_start_time",
            "custom_end_time",
        ],
        limit=limit,
    )

    final_record = []
    for data in sales_order_records:
        customer_details = frappe.get_doc("Customer", data.customer)

        contact_name = data.get("contact_person") or frappe.get_value(
            "Dynamic Link",
            {
                "link_doctype": "Customer",
                "link_name": data.customer,
                "parenttype": "Contact",
            },
            "parent",
        )

        first_name = (
            frappe.get_value("Contact", contact_name, "first_name")
            if contact_name
            else None
        )

        items = []
        sales_order_doc = frappe.get_doc("Sales Order", data.name)
        for item in sales_order_doc.items:
            items.append(
                {
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "qty": item.qty,
                    "rate": item.rate,
                    "amount": item.amount,
                }
            )

        final_record.append(
            {
                "sales_order_id": data.name,
                "customer_name": first_name,
                "custom_delivery_priority": data.custom_delivery_priority,
                "custom_start_time": data.custom_start_time,
                "custom_end_time": data.custom_end_time,
                "company_name": customer_details.customer_name,
                "delivery_date": data.delivery_date,
                "transaction_date": data.transaction_date,
                "status": (
                    "Draft"
                    if data.docstatus == 0
                    else "Submitted" if data.docstatus == 1 else "Cancelled"
                ),
                "tax_category": data.tax_category,
                "items": items,
                "amount": sales_order_doc.rounded_total,
                "qty": sum(item["qty"] for item in items),
            }
        )

    return final_record


# @frappe.whitelist(allow_guest=True)
# def calculate_sales_order_total(customer, item_name, item_uom, item_qty):
#     try:
#         customer_group = frappe.get_doc("Customer", customer)
#         customer_group_name = customer_group.customer_group
#         item = frappe.get_doc("Item", item_name)
#         item_price = frappe.get_value(
#             "Item Price",
#             {"item_code": item.item_code, "uom": item_uom},
#             "price_list_rate"
#         )

#         if not item_price:
#             return {
#                 "status": "error",
#                 "message": _("No item price found for the given UOM and item.")
#             }

#         item_qty = float(1)
#         item_rate = float(item_price)

#         total_amount = item_rate * item_qty

#         pricing_rules = get_pricing_rule(customer_group_name, item.item_code, item_qty)

#         if pricing_rules:
#             total_amount = apply_pricing_rule(pricing_rules, item_qty, item_rate)

#         return {
#             "status": "success",
#             "total_amount": total_amount
#         }

#     except Exception as e:
#         return {
#             "status": "error",
#             "message": str(e)
#         }

# def get_pricing_rule(customer_group_name, item_code):
#     pricing_rules = frappe.get_all(
#         "Pricing Rule",
#         filters={
#             "customer_group": customer_group_name,
#             "min_qty": ["<=", 1],
#             "valid_from": ["<=", frappe.utils.nowdate()],
#             "valid_upto": [">=", frappe.utils.nowdate()]
#         },
#         fields=["name", "rate", "discount_percentage", "discount_amount"]
#     )

#     applicable_rules = []
#     for rule in pricing_rules:
#         item_code_exists = frappe.get_all(
#             "Pricing Rule Item Code",
#             filters={
#                 "parent": rule["name"],
#                 "item_code": item_code
#             },
#             fields=["item_code"]
#         )

#         if item_code_exists:
#             applicable_rules.append(rule)

#     return applicable_rules


@frappe.whitelist(allow_guest=True)
def calculate_sales_order_total(customer, item_name, item_uom, item_qty):
    item_base_price = total_sales_order(customer, item_name, item_uom).get(
        "total_amount"
    ) * float(item_qty)

    return {"message": "Success", "total_amount": item_base_price}


@frappe.whitelist(allow_guest=True)
def total_sales_order(customer, item_name, item_uom):
    try:
        customer_group = frappe.get_doc("Customer", customer)
        customer_group_name = customer_group.customer_group
        item = frappe.get_doc("Item", item_name)
        item_price = frappe.get_value(
            "Item Price",
            {"item_code": item.item_code, "uom": item_uom},
            "price_list_rate",
        )
        pricing_rule = frappe.get_list(
            "Pricing Rule",
            filters={"customer_group": customer_group_name},
            fields=["*"],
        )

        total_amount = 0
        for data in pricing_rule:
            pricing_rule_record = frappe.get_doc("Pricing Rule", data.get("name"))
            if pricing_rule_record.get("items"):
                for item in pricing_rule_record.get("items"):
                    if item.get("item_code") == item_name:
                        # If a specific rate exists in the pricing rule, use it directly
                        if pricing_rule_record.get("rate"):
                            total_amount = pricing_rule_record.get("rate")
                            return {"status": "success", "total_amount": total_amount}
                        # Otherwise, calculate based on discount amount
                        elif pricing_rule_record.get("discount_amount"):
                            total_amount = item_price - pricing_rule_record.get(
                                "discount_amount"
                            )
                            return {
                                "status": "success",
                                "total_amount": max(total_amount, 0),
                            }

        # If no pricing rule matched
        if not item_price:
            return {
                "status": "error",
                "message": _("No item price found for the given UOM and item."),
            }

        total_amount = float(item_price)  # Default total_amount if no rule applies
        return {"status": "success", "total_amount": total_amount}

    except Exception as e:
        return {"status": "error", "message": str(e)}


def apply_pricing_rule(pricing_rules, item_qty, item_rate):
    item_qty = float(item_qty)
    item_rate = float(item_rate)

    for rule in pricing_rules:
        rate = float(rule.get("rate", 0))
        if rule.get("discount_percentage"):
            discount = (float(rule["discount_percentage"]) / 100) * item_rate
            discounted_rate = item_rate - discount
            total_amount = discounted_rate * item_qty
            return total_amount
        elif rule.get("discount_amount"):
            discounted_rate = item_rate - float(rule["discount_amount"])
            total_amount = discounted_rate * item_qty
            return total_amount
        elif rule.get("rate"):
            return rule.get("rate")

    return item_rate * item_qty


# for a Tax Api
@frappe.whitelist(allow_guest=True)
def get_tax_list():
    tax_list = frappe.get_list(
        "Tax Category",
        filters={"name": ["in", ["In-State", "Out-State"]]},
        fields=["name"],
    )
    return tax_list


@frappe.whitelist(allow_guest=True)
def add_item_to_sales_order(items):
    results = []
    try:
        items = frappe.parse_json(items)
        user = frappe.session.user
        combined_net_total = 0
        combined_total_taxes_and_charges = 0
        combined_grand_total = 0
        final_taxes = None
        employeeCompany = frappe.db.get_value("Employee", {"user_id": user}, "company")
        accountHeads = set()
        taxes = []
        for item_details in items:
            item_code = item_details.get("item_code")
            tax_category = item_details.get("tax_category")
            net_rate = float(item_details.get("net_rate", 0))
            qty = float(item_details.get("qty", 0))
            combined_net_total += net_rate * qty
            salesTaxesCategoryTemplate = frappe.db.get_value(
                "Sales Taxes and Charges Template",
                {"tax_category": tax_category, "company": employeeCompany},
                "name",
            )
            [
                accountHeads.add(accts.get("account_head"))
                for accts in frappe.get_doc(
                    "Sales Taxes and Charges Template", salesTaxesCategoryTemplate
                ).get("taxes")
            ]
            item = frappe.get_doc("Item", item_code)
            if not item.taxes:
                frappe.throw(f"Tax Category not set for item: {item_code}")
            item_total = net_rate * qty
            for tax in item.taxes:
                if tax.tax_category == tax_category:
                    tax_template_doc = frappe.get_doc(
                        "Item Tax Template", tax.item_tax_template
                    )
                    if tax_template_doc.company == employeeCompany:
                        for tax_row in tax_template_doc.taxes:
                            taxes.append(
                                {
                                    "tax_type": tax_row.tax_type,
                                    "tax_amount": (item_total * tax_row.tax_rate) / 100,
                                }
                            )
        tax_summary = defaultdict(lambda: {"tax_amount": 0})
        for tax in taxes:
            if tax["tax_type"] in accountHeads:
                tax_summary[tax["tax_type"]]["tax_amount"] += tax["tax_amount"]
        final_taxes = [
            {"tax_type": k, "tax_amount": round(float(v["tax_amount"]), 2)}
            for k, v in tax_summary.items()
        ]
        if final_taxes:
            combined_total_taxes_and_charges = sum(
                [tax["tax_amount"] for tax in final_taxes]
            )
            combined_grand_total = combined_net_total + combined_total_taxes_and_charges
        results.append(
            {
                "taxBreakup": final_taxes,
                "combined_grand_total": round(combined_grand_total),
                "combined_total_taxes_and_charges": combined_total_taxes_and_charges,
                "rounding_adjustment": round(
                    round(combined_grand_total) - combined_grand_total, 3
                ),
                "total_in_words": f"INR"
                + " "
                + num2words(round(combined_grand_total)).capitalize(),
            }
        )
        return results

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Add Items to Sales Order Error")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def calculate_price(customer, item_name, item_uom, item_qty=1):
    try:
        customer_group = frappe.get_doc("Customer", customer)
        customer_group_name = customer_group.customer_group
        item = frappe.get_doc("Item", item_name)
        item_price = frappe.get_value(
            "Item Price",
            {"item_code": item.item_code, "uom": item_uom},
            "price_list_rate",
        )

        if not item_price:
            return {
                "status": "error",
                "message": _("No item price found for the given UOM and item."),
            }

        item_qty = float(item_qty)
        item_rate = float(item_price)

        total_amount = item_rate * item_qty

        pricing_rules = get_pricing_rule(customer_group_name, item.item_code, item_qty)

        if pricing_rules:
            total_amount = apply_pricing_rule(pricing_rules, item_qty, item_rate)

        return {"status": "success", "total_amount": total_amount}

    except Exception as e:
        return {"status": "error", "message": str(e)}


def get_pricing_rule(customer_group_name, item_code, item_qty):
    pricing_rules = frappe.get_all(
        "Pricing Rule",
        filters={
            "customer_group": customer_group_name,
            "min_qty": ["<=", item_qty],
            "valid_from": ["<=", frappe.utils.nowdate()],
            # "valid_upto": [">=", frappe.utils.nowdate()],
        },
        fields=["name", "rate", "discount_percentage", "discount_amount"],
    )
    print("\n\n\n\n\n\n\n\n\n", pricing_rules)
    applicable_rules = []
    for rule in pricing_rules:
        item_code_exists = frappe.get_all(
            "Pricing Rule Item Code",
            filters={"parent": rule["name"], "item_code": item_code},
            fields=["item_code"],
        )

        if item_code_exists:
            print("\n\n\n\n\n\n\n\n\n", applicable_rules)
            applicable_rules.append(rule)

    return pricing_rules


@frappe.whitelist()
def salesOrder(customer, deliveryDate, items, tax_category):
    if not customer or not deliveryDate:
        return
    loggedInSalesPersonDetails = logged_in_sales_person_details(frappe.session.user)
    loggedInSalesPerson = loggedInSalesPersonDetails.get("sales_person")
    loggedInSalesPersonCompany = loggedInSalesPersonDetails.get("company")
    companyAddressRecord = frappe.get_list(
        "Address",
        filters={
            "link_name": loggedInSalesPersonCompany,
            "is_your_company_address": 1,
            "address_type": "Office",
        },
        fields=["name"],
    )
    companyAddressRecord = (
        companyAddressRecord[0].get("name") if companyAddressRecord else None
    )
    customerBillingAddress = get_party_details(
        party_type="Customer", party=customer
    ).get("customer_address", "Default Billing Address")
    customerShippingAddress = get_party_details(
        party_type="Customer", party=customer
    ).get("shipping_address_name", "Default Shipping Address")
    if tax_category:
        taxes_and_charges_template = frappe.get_doc(
            "Sales Taxes and Charges Template",
            {"tax_category": tax_category, "Company": loggedInSalesPersonCompany},
        )
    else:
        frappe.throw(_("Tax Category is required."))
    taxes = []
    for tax in taxes_and_charges_template.taxes:
        account_company = frappe.get_value("Account", tax.account_head, "company")
        if account_company != loggedInSalesPersonCompany:
            frappe.throw(
                _("Tax account {0} does not belong to company {1}.").format(
                    tax.account_head, loggedInSalesPersonCompany
                )
            )
        taxes.append(
            {
                "charge_type": tax.charge_type,
                "account_head": tax.account_head,
                "rate": tax.rate or 0,
                "description": tax.description or "",
                "tax_amount": tax.tax_amount or 0,
                "base_total": tax.base_total or 0,
            }
        )
    salesOrderRecord = frappe.new_doc("Sales Order")
    salesOrderRecord.update(
        {
            "custom_sales_person": loggedInSalesPerson,
            "customer": customer,
            "delivery_date": deliveryDate,
            "company": loggedInSalesPersonCompany,
            "company_address": companyAddressRecord,
            "customer_address": customerBillingAddress,
            "shipping_address_name": customerShippingAddress,
            "price_list_currency": "INR",
            "conversion_rate": 1,
            "plc_conversion_rate": 1,
            # "tax_category": "In-State",
            # "taxes_and_charges":taxes_and_charges_template,
            "tax_category": tax_category,
            "taxes_and_charges": taxes_and_charges_template,
            "taxes": taxes,
        }
    )
    for item in items:
        salesOrderRecord.append(
            "items",
            {
                "item_code": item["item_code"],
                "qty": item["qty"],
                "rate": item["rate"],
                "uom": item["uom"],
                "conversion_factor": item["conversion_factor"],
                "item_name": item["item_name"],
                "base_net_amount": 254.24,
                "base_amount": 254.24,
                "amount": 254.24,
                "delivery_date": "2024-01-04",
                "item_tax_template": "Water - Instate - SPOSPL",
            },
        )

    salesOrderRecord.insert()
    frappe.db.commit()


@frappe.whitelist(allow_guest=True)
def get_item_variant_list(item_template=None):
    item_variant_list = frappe.get_all(
        "Item",
        {"has_variants": 1},
    )

    return item_variant_list


@frappe.whitelist(allow_guest=True)
def get_variant_details(variant_code):
    item_varient_list = frappe.get_all("Item", {"variant_code": variant_code})
    return item_varient_list


@frappe.whitelist(allow_guest=True)
def get_item_price_with_tax(item_code, price_list="Standard Selling"):
    item = frappe.get_doc("Item", item_code)

    item_price = (
        frappe.db.get_value(
            "Item Price",
            {"item_code": item_code, "price_list": price_list},
            "price_list_rate",
        )
        or 0
    )

    tax_template = item.taxes or None

    total_tax_amount = 0

    for i in tax_template:
        if i.item_tax_template:
            if tax_template:
                tax_doc = frappe.get_doc("Item Tax Template", i.item_tax_template)

                for tax in tax_doc.taxes:
                    if tax.tax_rate:
                        total_tax_amount += item_price * tax.tax_rate / 100

            final_price = item_price + total_tax_amount

            return {
                "item_code": item_code,
                "item_name": item.item_name,
                "price_list": price_list,
                "price": item_price,
                # "tax_template": tax_template,
                "tax_amount": total_tax_amount,
                "final_price": final_price,
            }


@frappe.whitelist(allow_guest=True)
def get_item_price_with_tax(item_code, price_list="Standard Selling"):
    item = frappe.get_all("Item")

    item_price = (
        frappe.db.get_value(
            "Item Price",
            {"item_code": item_code, "price_list": price_list},
            "price_list_rate",
        )
        or 0
    )

    tax_template = item.taxes or None

    total_tax_amount = 0

    for i in tax_template:
        if i.item_tax_template:
            if tax_template:
                tax_doc = frappe.get_doc("Item Tax Template", i.item_tax_template)

                for tax in tax_doc.taxes:
                    if tax.tax_rate:
                        total_tax_amount += item_price * tax.tax_rate / 100

            final_price = item_price + total_tax_amount

            return {
                "item_code": item_code,
                "item_name": item.item_name,
                "price_list": price_list,
                "price": item_price,
                "tax_amount": total_tax_amount,
                "final_price": final_price,
            }


@frappe.whitelist(allow_guest=True)
def fetch_items(ParentGroupName=None, SubParentGroupName=None):
    sub_parent_item_groups = []

    parent_item_groups = frappe.get_list(
        "Item Group",
        filters={"is_group": 1, "name": "Products"},
        fields=["name", "image"],
    )
    for group in parent_item_groups:
        sub_groups = frappe.get_list(
            "Item Group",
            filters={"parent_item_group": group.get("name")},
            fields=["name", "image"],
        )
        sub_parent_group_list = []
        for sub_group in sub_groups:
            items = frappe.get_list(
                "Item", filters={"variant_of": sub_group.get("name")}, fields=["name"]
            )
            sub_parent_group_list.append(
                {
                    "name": sub_group.get("name"),
                    "image": sub_group.get("image"),
                    "Variants": [item.get("name") for item in items],
                }
            )

        sub_parent_item_groups.append(
            {
                "ParentGroup": group.get("name"),
                "image": group.get("image"),
                "SubParentGroup": sub_parent_group_list,
            }
        )

    if ParentGroupName and not SubParentGroupName:
        for group in sub_parent_item_groups:
            if group.get("ParentGroup") == ParentGroupName:
                return group.get("SubParentGroup")
        return "Not Available"

    if ParentGroupName and SubParentGroupName:
        for group in sub_parent_item_groups:
            if group.get("ParentGroup") == ParentGroupName:
                for sub_group in group.get("SubParentGroup"):
                    if sub_group.get("name") == SubParentGroupName:
                        return {
                            "Variants": sub_group.get("Variants"),
                            "image": sub_group.get("image"),
                        }
        return "Not Available"

    return sub_parent_item_groups


@frappe.whitelist(allow_guest=True)
def get_item_price_with_tax(customer_group, item_code, price_list="Standard Selling"):
    item = frappe.get_doc("Item", item_code)
    item_price = 0

    # Step 1: Get all pricing rule parents linked to this item
    pricing_rule_parents = frappe.get_all(
        "Pricing Rule Item Code", filters={"item_code": item_code}, fields=["parent"]
    )

    # Step 2: Check Pricing Rule conditions
    if pricing_rule_parents:
        for rule_ref in pricing_rule_parents:
            rule_doc = frappe.get_doc("Pricing Rule", rule_ref.parent)

            # Apply pricing rule only if enabled and matches customer group
            if (
                not rule_doc.disable  # Ensure rule is not disabled
                and rule_doc.customer_group == customer_group
                and rule_doc.apply_on == "Item Code"
            ):
                if rule_doc.rate_or_discount == "Discount Percentage":
                    base_price = (
                        frappe.db.get_value(
                            "Item Price",
                            {"item_code": item_code, "price_list": price_list},
                            "price_list_rate",
                        )
                        or 0
                    )
                    item_price = base_price - (
                        base_price * rule_doc.discount_percentage / 100
                    )

                elif rule_doc.rate_or_discount == "Rate":
                    item_price = rule_doc.rate

                break  # Use first matching rule

    # Step 3: Fallback to Item Price if no rule matched
    if not item_price:
        item_price = (
            frappe.db.get_value(
                "Item Price",
                {"item_code": item_code, "price_list": price_list},
                "price_list_rate",
            )
            or 0
        )

    # Step 4: Tax Calculation
    total_tax_amount = 0
    if item.taxes:
        for tax_entry in item.taxes:
            if tax_entry.item_tax_template:
                tax_doc = frappe.get_doc(
                    "Item Tax Template", tax_entry.item_tax_template
                )
                if hasattr(tax_doc, "gst_rate") and tax_doc.gst_rate:
                    total_tax_amount += item_price * tax_doc.gst_rate / 100

    final_price = int(item_price) + int(total_tax_amount)

    return {
        "item_code": item_code,
        "item_name": item.item_name,
        "price_list": price_list,
        "price": item_price,
        "tax_amount": total_tax_amount,
        "final_price": final_price,
    }


# @frappe.whitelist(allow_guest=True)
# def fetch_items(ParentGroupName=None, SubParentGroupName=None, search=None, limit=None):
#     sub_parent_item_groups = []

#     parent_item_groups = frappe.get_list(
#         "Item Group",
#         filters={"is_group": 1, "name": "Products"},
#         fields=["name", "image"],
#     )

#     for group in parent_item_groups:
#         sub_groups = frappe.get_list(
#             "Item Group",
#             filters={"parent_item_group": group.get("name")},
#             fields=["name", "image"],
#         )

#         sub_parent_group_list = []

#         for sub_group in sub_groups:
#             item_filters = {"item_group": sub_group.get("name"), "disabled": 0}

#             if search:
#                 item_filters["name"] = ["like", f"%{search}%"]

#             items = frappe.get_list(
#                 "Item",
#                 filters=item_filters,
#                 fields=["name", "stock_uom"],
#                 limit_page_length=int(limit) if limit else None,
#             )

#             item_variants = []
#             for item in items:
#                 item_price_data = get_item_price_with_tax(item.get("name"))

#                 item_attributes = frappe.get_all(
#                     "Item Variant Attribute",
#                     filters={"parent": item.get("name")},
#                     fields=["attribute", "attribute_value"],
#                 )
#                 uom_conversion = frappe.get_all(
#                     "UOM Conversion Detail",
#                     filters={"parent": item.get("name")},
#                     fields=["uom", "conversion_factor"],
#                 )

#                 image = frappe.get_all(
#                     "File",
#                     filters={"attached_to_name": item.get("name")},
#                     fields=["file_url"],
#                     limit=1,
#                 )

#                 item_image = image[0]["file_url"] if image else None
#                 item_variants.append(
#                     {
#                         "name": item.get("name"),
#                         "uom": item.get("stock_uom"),
#                         "price": item_price_data["price"],
#                         "tax_amount": item_price_data["tax_amount"],
#                         "final_price": item_price_data["final_price"],
#                         "image": item_image,
#                         "attributes": item_attributes,
#                         "uom_conversion": uom_conversion,
#                     }
#                 )

#             sub_parent_group_list.append(
#                 {
#                     "name": sub_group.get("name"),
#                     "image": sub_group.get("image"),
#                     "Variants": item_variants,
#                 }
#             )

#         sub_parent_item_groups.append(
#             {
#                 "ParentGroup": group.get("name"),
#                 "image": group.get("image"),
#                 "SubParentGroup": sub_parent_group_list,
#             }
#         )

#     # Filter based on ParentGroup and SubParentGroup
#     if ParentGroupName and not SubParentGroupName:
#         for group in sub_parent_item_groups:
#             if group.get("ParentGroup") == ParentGroupName:
#                 return group.get("SubParentGroup")
#         return "Not Available"

#     if ParentGroupName and SubParentGroupName:
#         for group in sub_parent_item_groups:
#             if group.get("ParentGroup") == ParentGroupName:
#                 for sub_group in group.get("SubParentGroup"):
#                     if sub_group.get("name") == SubParentGroupName:
#                         return {
#                             "Variants": sub_group.get("Variants"),
#                             "image": sub_group.get("image"),
#                         }
#         return "Not Available"

#     return sub_parent_item_groups


@frappe.whitelist(allow_guest=True)
def get_all_variant_items(customer_group, search=None, limit=None):
    """Fetch item variants and items in valid item groups, then merge and return enriched data."""

    valid_sub_group_names = frappe.get_all(
        "Item Group",
        filters={"parent_item_group": "Products", "is_group": 1},
        pluck="name",
    )

    name_filter = ["like", f"%{search}%"] if search else None

    variant_filters = {"disabled": 0, "variant_of": ["!=", ""]}
    if name_filter:
        variant_filters["name"] = name_filter

    variant_items = frappe.get_all(
        "Item", filters=variant_filters, fields=["name", "stock_uom", "item_group"]
    )

    group_filters = {
        "item_group": ["in", valid_sub_group_names],
        "has_variants": 0,
        "disabled": 0,
    }
    if name_filter:
        group_filters["name"] = name_filter

    group_items = frappe.get_all(
        "Item", filters=group_filters, fields=["name", "stock_uom", "item_group"]
    )

    item_map = {item["name"]: item for item in variant_items + group_items}
    all_items = list(item_map.values())

    # if limit:
    #     all_items = all_items[: int(limit)]

    final_items = []
    for item in all_items:
        name = item["name"]

        price_data = get_item_price_with_tax(customer_group, name)

        attributes = frappe.get_all(
            "Item Variant Attribute",
            filters={"parent": name},
            fields=["attribute", "attribute_value"],
        )

        uom_conversions = frappe.get_all(
            "UOM Conversion Detail",
            filters={"parent": name},
            fields=["uom", "conversion_factor"],
        )

        image = frappe.db.get_value("File", {"attached_to_name": name}, "file_url")

        final_items.append(
            {
                "name": name,
                "uom": item["stock_uom"],
                "price": price_data.get("price"),
                "tax_amount": price_data.get("tax_amount"),
                "final_price": price_data.get("final_price"),
                "image": image,
                "attributes": attributes,
                "uom_conversion": uom_conversions,
            }
        )

    return final_items


# for create a Sales Order
from erpnext.accounts.party import set_taxes


@frappe.whitelist(allow_guest=True)
def create_sales_order(
    customer,
    items,
    delivery_date,
    billing_address,
    shipping_address,
    custom_remark = None,
    company=None,
    tax_category=None,
    custom_delivery_priority=None,
    custom_start_time=None,
    custom_end_time=None,
):
    user = frappe.session.user
    employee = frappe.db.get_value(
        "Employee", {"user_id": user}, ["company", "name"], as_dict=True
    )
    if not employee:
        frappe.throw("Employee record not found for the logged-in user.")

    company = employee.company
    # Step 1: Try to get the primary contact
    primary_contact = frappe.db.sql(
        """
        SELECT parent FROM `tabDynamic Link`
        WHERE link_doctype = 'Customer' AND link_name = %s
        AND parenttype = 'Contact' AND parent IN (
            SELECT name FROM `tabContact` WHERE is_primary_contact = 1
        )
        LIMIT 1
    """,
        (customer,),
        as_dict=True,
    )

    # Step 2: Fallback to LIFO if no primary contact is found
    if not primary_contact:
        primary_contact = frappe.db.sql(
            """
            SELECT parent FROM `tabDynamic Link`
            WHERE link_doctype = 'Customer' AND link_name = %s
            AND parenttype = 'Contact'
            ORDER BY creation DESC
            LIMIT 1
        """,
            (customer,),
            as_dict=True,
        )

    # Step 3: Extract contact name
    primary_contact_name = primary_contact[0]["parent"] if primary_contact else None

    primary_contact_name = primary_contact[0]["parent"] if primary_contact else None
    sales_person = frappe.db.get_value(
        "Sales Person", {"employee": employee.name}, "name"
    )
    price_list = frappe.db.get_value("Customer", customer, "default_price_list")
    #     terms_and_conditions = frappe.db.sql("""
    #     SELECT name FROM `tabTerms and Conditions`
    #     WHERE selling = 1
    #     AND custom_applicable_doctype = %s
    #     ORDER BY creation DESC
    #     LIMIT 1
    # """, "Sales Order", as_dict=True)

    # tc_name = terms_and_conditions[0]["name"] if terms_and_conditions else None

    if not price_list:
        frappe.throw(f"Customer {customer} has no default Price List. Please set one.")

    price_list_currency = frappe.db.get_value("Price List", price_list, "currency")
    if not price_list_currency:
        frappe.throw(f"Price List {price_list} does not have a currency set.")

    sales_order = frappe.get_doc(
        {
            "doctype": "Sales Order",
            "customer": customer,
            "custom_sales_person": sales_person,
            "custom_delivery_priority": custom_delivery_priority,
            "custom_start_time": custom_start_time,
            "custom_remark": custom_remark,
            "custom_end_time": custom_end_time,
            "transaction_date": frappe.utils.today(),
            "delivery_date": delivery_date,
            "contact_person": primary_contact_name,
            "company": company,
            "selling_price_list": price_list,
            "currency": price_list_currency,
            # "tc_name": tc_name,
            "price_list_currency": price_list_currency,
            "tax_category": get_tax_category_based_on_gst_state(
                company, shipping_address
            ),
            "customer_address": billing_address,
            "shipping_address_name": shipping_address,
            "items": [],
        }
    )

    customer_group = frappe.db.get_value("Customer", customer, "customer_group")

    for item in items:
        item_code = item.get("item_code")
        item_details = frappe.get_doc("Item", item_code)

        pricing_rule = frappe.db.sql(
            """
            SELECT pr.rate 
            FROM `tabPricing Rule` pr
            JOIN `tabPricing Rule Item Code` pric ON pr.name = pric.parent
            WHERE pric.item_code = %s AND pr.selling = 1 AND pr.customer_group = %s
            LIMIT 1
        """,
            (item_code, customer_group),
            as_dict=True,
        )

        rate = pricing_rule[0].rate if pricing_rule else item.get("rate")
        sales_order.append(
            "items",
            {
                "item_code": item_code,
                "item_name": item_details.item_name,
                "delivery_date": delivery_date,
                "qty": item.get("qty"),
                "rate": rate,
                "uom": item_details.stock_uom,
                "conversion_factor": 1,
            },
        )

    set_taxes_for_sales_order(sales_order, customer_group)

    sales_order.run_method("set_missing_values")
    sales_order.run_method("calculate_taxes_and_totals")
    sales_order.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "sales_order_id": sales_order.name,
        "message": "Order Created successfully",
        "status": True,
    }


def get_tax_category_based_on_gst_state(company, shipping_address_name):
    shipping_address = frappe.get_doc("Address", shipping_address_name)
    shipping_gst_state_number = shipping_address.gst_state_number
    company_address_name = frappe.db.get_value(
        "Dynamic Link",
        {"link_doctype": "Company", "link_name": company, "parenttype": "Address"},
        "parent",
    )

    if not company_address_name:
        frappe.throw(f"No address found for company {company}.")

    company_address = frappe.get_doc("Address", company_address_name)
    company_gst_state_number = company_address.gst_state_number

    if shipping_gst_state_number == company_gst_state_number:
        return "In-State"
    else:
        return "Out-State"


def set_taxes_for_sales_order(sales_order, customer_group):
    """Set taxes based on customer billing territory."""
    sales_order.taxes_and_charges = set_taxes(
        sales_order.customer,
        "Customer",
        sales_order.transaction_date,
        sales_order.company,
        customer_group=customer_group,
        tax_category=sales_order.tax_category,
        billing_address=sales_order.customer_address,
        shipping_address=sales_order.shipping_address_name,
        use_for_shopping_cart=1,
    )
    sales_order.set("taxes", [])
    sales_order.append_taxes_from_master()
    sales_order.append_taxes_from_item_tax_template()


# New Update Sales Order
@frappe.whitelist(allow_guest=True)
def update_sales_order(
    sales_order_id,
    delivery_date=None,
    items=None,
    shipping_address=None,
    custom_remark=None,
    custom_delivery_priority=None,
    custom_start_time=None,
    custom_end_time=None,
):
    import json

    if isinstance(items, str):
        items = json.loads(items)

    sales_order = frappe.get_doc("Sales Order", sales_order_id)

    if not sales_order:
        frappe.throw("Sales Order not found.")

    updates_made = False

    if delivery_date:
        sales_order.delivery_date = delivery_date
        updates_made = True

    if shipping_address:
        sales_order.shipping_address_name = shipping_address
        updates_made = True

    if custom_delivery_priority:
        sales_order.custom_delivery_priority = custom_delivery_priority
        updates_made = True

    if custom_start_time:
        sales_order.custom_start_time = custom_start_time
        updates_made = True

    if custom_remark:
        sales_order.custom_remark = custom_remark
        updates_made = True

    if custom_end_time:
        sales_order.custom_end_time = custom_end_time
        updates_made = True

    if items is not None:
        incoming_item_codes = {item.get("item_code") for item in items}

        # Remove items not in the incoming list, excluding free items (rate = 0.0)
        for item in sales_order.items[:]:
            if item.item_code not in incoming_item_codes and item.rate != 0.0:
                sales_order.remove(item)
                updates_made = True

        # Add or update incoming items
        for updated_item in items:
            item_code = updated_item.get("item_code")
            qty = updated_item.get("qty", 1)
            rate = updated_item.get("rate", 0)

            # Find existing paid item (rate > 0)
            matched = False
            for item in sales_order.items:
                if item.item_code == item_code and item.rate > 0:
                    item.delivery_date = delivery_date or item.delivery_date
                    item.qty = qty
                    item.rate = rate
                    matched = True
                    break

            # If no paid item found, append as new item
            if not matched:
                sales_order.append(
                    "items",
                    {
                        "item_code": item_code,
                        "delivery_date": delivery_date,
                        "qty": qty,
                        "rate": rate,
                    },
                )
            updates_made = True

    if updates_made:
        sales_order.run_method("set_missing_values")
        sales_order.run_method("calculate_taxes_and_totals")
        sales_order.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "sales_order_id": sales_order.name,
            "message": "Sales Order updated successfully",
            "status": True,
        }

    return {
        "sales_order_id": sales_order.name,
        "message": "No updates were made",
        "status": False,
    }


# Apply Coupon Code in Sales Order
@frappe.whitelist(allow_guest=True)
def applyCoupon(name, coupon):
    try:
        sales_order = frappe.get_doc("Sales Order", name)
        customer = sales_order.customer
        items = sales_order.items
        coupon_doc = frappe.db.get_value(
            "Coupon Code",
            {"name": coupon},
            ["valid_from", "valid_upto", "pricing_rule"],
            as_dict=True,
        )
        if not coupon_doc:
            return {
                "status": "failed",
                "message": "Invalid coupon code",
                "code": "INVALID_COUPON",
            }
        valid_from = frappe.utils.get_datetime(coupon_doc.get("valid_from")).date()
        valid_upto = frappe.utils.get_datetime(coupon_doc.get("valid_upto")).date()
        now = now_datetime().date()
        if valid_from and valid_upto and not (valid_from <= now <= valid_upto):
            return {
                "status": "failed",
                "message": "Coupon expired or not yet active",
                "code": "INVALID_COUPON_DATE",
            }
        pricing_rule_name = coupon_doc.get("pricing_rule")
        if not pricing_rule_name:
            return {
                "status": "failed",
                "message": "No pricing rule linked to this coupon",
                "code": "NO_PRICING_RULE",
            }
        pricing_rule = frappe.get_doc("Pricing Rule", pricing_rule_name)
        customer_group = get_party_details(customer).get("customer_group")
        rule_items = {pr_item.item_code for pr_item in pricing_rule.items}
        coupon_applied = False
        if pricing_rule.price_or_product_discount == "Product":
            for item in items:
                if (
                    item.item_code in rule_items
                    and pricing_rule.customer_group == customer_group
                ):
                    free_item_code = pricing_rule.free_item
                    free_item_name = frappe.db.get_value(
                        "Item", free_item_code, "item_name"
                    )
                    item_qty = item.get("qty", 0)
                    if pricing_rule.get("is_recursive"):
                        recurse_for = pricing_rule.get("recurse_for") or 1
                        free_qty = pricing_rule.get("free_qty") or 1
                        multiplier = item_qty // recurse_for
                        free_item_qty = multiplier * free_qty
                    else:
                        free_item_qty = pricing_rule.get("free_qty") or 1
                    if free_item_qty > 0:
                        sales_order.append(
                            "items",
                            {
                                "item_code": free_item_code,
                                "item_name": free_item_name,
                                "uom": pricing_rule.free_item_uom,
                                "qty": free_item_qty,
                                "delivery_date": sales_order.delivery_date,
                                "rate": pricing_rule.free_item_rate or 0.0,
                                "amount": 0.0,
                            },
                        )
                        coupon_applied = True
        elif pricing_rule.price_or_product_discount == "Price":
            for item in items:
                if (
                    item.item_code in rule_items
                    and pricing_rule.customer_group == customer_group
                ):
                    discount_amount = pricing_rule.discount_amount or 0.0
                    updated_rate = item.price_list_rate - discount_amount
                    item.rate = updated_rate
                    item.discount_amount = discount_amount
                    item.amount = updated_rate * item.qty
                    coupon_applied = True
        if coupon_applied:
            sales_order.run_method("calculate_taxes_and_totals")
            sales_order.save()
            frappe.db.commit()
            return {"status": "success", "message": "Coupon applied successfully"}
        return {
            "status": "failed",
            "message": "Coupon cannot be applied to any of the Sales Order items",
            "code": "NO_MATCHING_ITEMS",
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Apply Coupon Error")
        return {"status": "error", "message": str(e), "code": "SERVER_ERROR"}
