import frappe
from sbw_logistics.public.py.salesOrder import process_advance_entry,get_advance_details
from frappe.utils import strip_html
from frappe.utils import today, getdate, get_first_day, get_last_day
from sbw_logistics.public.py.numberCards import get_date_filter,get_receiver_filter,get_last_month,get_last_week,get_this_month,get_this_week,get_yesterday
@frappe.whitelist(allow_guest=True)
def cashCollections(email_id,Order_id):
    cash_collection_list =frappe.get_list("Cash Collection",{"reference_docname":Order_id,"receiver":email_id,"reference_doctype":"Sales Order"},["mode_of_collection","amount","reference_docname","name","outstanding_amount","grand_total","reference_doctype"])
    return cash_collection_list

@frappe.whitelist(allow_guest=True)
def mode_of_payments():
    return frappe.get_list("Mode of Payment")

@frappe.whitelist(allow_guest=True)
def customerOrder(order_id):
    return frappe.db.get_value("Sales Order",{"name":order_id},"customer")


@frappe.whitelist(allow_guest=True)
def create_advance_entry(
    doctype="Sales Order",
    name=None,
    sales_person=None,
    grand_total=None,
    customer=None,
    mode_of_payment=None,
    advance_amount=None,
    customer_name=None,
    otp_verified=None,
):
    if float(advance_amount) > float(grand_total):
        frappe.throw("Advance amount cannot be greater than grand total.")
    process_advance_entry(
        doctype=doctype,
        name=name,
        sales_person=sales_person,
        grand_total=grand_total,
        customer=customer,
        mode_of_payment=mode_of_payment,
        advance_amount=advance_amount,
        customer_name=customer_name,
        otp_verified="1",
    )
@frappe.whitelist(allow_guest=True)
def get_sales_order(name):
    """Fetch Sales Order details including items, taxes, and address info."""
    try:
        sales_order = frappe.get_doc("Sales Order", name)

        def get_address_fields(address_name):
            if not address_name:
                return None
            address = frappe.get_doc("Address", address_name)
            return {
                "address_id": address.name,
                "address_line1": address.address_line1,
                "address_line2": address.address_line2,
                "city": address.city,
                "state": address.state,
                "pincode": address.pincode,
                "is_primary_address": address.is_primary_address,
                "is_shipping_address": address.is_shipping_address,
            }

        response = {
            "order_id": sales_order.name,
            "sales_person": sales_order.custom_sales_person,
            "custom_remark": sales_order.custom_remark,
            "custom_delivery_priority": sales_order.custom_delivery_priority,
            "custom_start_time": sales_order.custom_start_time,
            "custom_end_time": sales_order.custom_end_time,
            "customer": sales_order.customer,
            "customer_name": sales_order.customer_name,
            "delivery_date": sales_order.delivery_date,
            "items": [],
            "total": sales_order.total,
            "taxes": [],
            "total_amount": sales_order.grand_total,
            "round_total": sales_order.rounded_total,
            "tax_category": sales_order.tax_category,
            "till_date_amount": get_advance_details(sales_order.name),
            "status": sales_order.docstatus,
            "customer_address_details": get_address_fields(sales_order.customer_address),
            "shipping_address_details": get_address_fields(sales_order.shipping_address_name),
            "coupons": []
        }

        for item in sales_order.items:
            response["items"].append({
                "item_code": item.item_code,
                "item_name": item.item_name,
                "qty": item.qty,
                "rate": item.rate,
                "amount": item.amount,
                "uom": item.uom,
                "free_items":item.is_free_item
            })

        for tax in sales_order.taxes:
            response["taxes"].append({
                "tax_type": tax.account_head,
                "tax_amount": tax.tax_amount
            })

        # Match applicable coupons
        coupons = frappe.get_list("Coupon Code", fields=["name", "coupon_code", "valid_from", "valid_till", "valid_upto", "description"])
        if coupons:
            for coupon in coupons:
                coupon_doc = frappe.get_doc("Coupon Code", coupon.get("name"))
                pricing_rule_doc = frappe.get_doc("Pricing Rule" ,coupon_doc.get("pricing_rule"))

                if not pricing_rule_doc:
                    continue

                try:
                    rule_items = {item.item_code for item in pricing_rule_doc.get("items")}
                    for order_item in sales_order.items:
                        if order_item.item_code in rule_items:
                            response["coupons"].append({
                                "coupon_name": coupon.get("name"),
                                "coupon_code": coupon.get("coupon_code"),
                                "valid_from": coupon.get("valid_from"),
                                "valid_upto": coupon.get("valid_upto"),
                                "description": strip_html(coupon.get("description") or ""),
                                "applied": True if sales_order.get("coupon_code") == coupon.get("name") else False,
                            })

                            break  
                except frappe.DoesNotExistError:
                    continue

        return response

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Sales Order API Error")
        return {"error": str(e)}



# @frappe.whitelist(allow_guest=True)
# def cash_collection_history(email, type=None):
#     filters = {}
#     if type == "received":
#         filters["receiver"] = email
#         filters["collection_type"] = "Received"

#     elif type == "transfer":
#         filters["receiver"] = email
#         filters["collection_type"] = "Internal Transfer"
#     else:
#         # If type is not provided, or unknown type, default to only receiver
#         filters["receiver"] = email
#     cash_collections = frappe.get_all(
#         "Cash Collection",
#         filters=filters,
#         fields=["name", "remarks", "reference_docname", "amount", "posting_date", 
#                 "party", "outstanding_amount", "grand_total","collection_type"]
#     )
#     return cash_collections 



@frappe.whitelist(allow_guest=True)
def cash_collection_history(email,user_scope="Self", type=None, mode_of_collection=None, from_date=None, to_date=None, period=None, custom=None):
    filters = {
        "receiver": email
    }
    receiver_filter = get_receiver_filter(email_id=email, user_scope=user_scope)
    if receiver_filter:
        filters["receiver"] = receiver_filter

    if type == "received":  
        filters["collection_type"] = "Received"
    elif type == "transfer":
        filters["collection_type"] = "Internal Transfer"

    date_filter = get_date_filter(period=period, start_date=from_date, end_date=to_date)
    if isinstance(date_filter, list):  
        filters["posting_date"] = date_filter
    else:
        filters["posting_date"] = date_filter 

    if mode_of_collection:
        if mode_of_collection == "Cash in Hand":
            filters["mode_of_collection"] = "Cash"
            filters["settled"] = 0
        elif mode_of_collection=="Total Cash":
            filters["settled"] = 0


        else:
            filters["mode_of_collection"] = mode_of_collection


    if custom:
        try:
            import json
            custom_filters = json.loads(custom)
            if isinstance(custom_filters, dict):
                filters.update(custom_filters)
        except Exception as e:
            frappe.log_error(frappe.get_traceback(), "Custom Filter Error")

    cash_collections = frappe.get_all(
        "Cash Collection",
        filters=filters,
        fields=[
            "name", "remarks", "reference_docname", "amount", "posting_date", 
            "party", "outstanding_amount", "grand_total", "collection_type", "reference_doctype", "mode_of_collection"
        ]
    )

    return cash_collections
