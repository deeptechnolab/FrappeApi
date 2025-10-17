import frappe
from collections import defaultdict


@frappe.whitelist(allow_guest=True)
def item_list():
    # Fetch all Website Items
    items = frappe.get_list("Website Item", fields=["*"])

    # Group items by 'item_group'
    grouped_items = defaultdict(list)
    for item in items:
        grouped_items[item["item_group"]].append(item)

    # Prepare the response in the desired format
    grouped_response = []
    for item_group, items in grouped_items.items():
        grouped_response.append({"item_group": item_group, "items": items})

    return grouped_response


import frappe
from collections import defaultdict

# @frappe.whitelist(allow_guest=True)
# def item_group_with_subgroups():
#     # Fetch all Website Items
#     # Fetch all Website Items
#     items = frappe.get_list("Website Item", fields=["item_group", "item_code", "*"])

#     # Fetch all Item Groups to get parent-child relationships
#     item_groups = frappe.get_all("Item Group", fields=["name", "parent_item_group"])
#     item_groups_products= frappe.get_all("Website Product Category", fields=["item_group","item_group_name","explore_product","popular_product","short_item_description","item_description"])

#     # Create a mapping of parent to child groups
#     group_hierarchy = defaultdict(list)
#     for group in item_groups:
#         group_hierarchy[group["parent_item_group"]].append(group["name"])

#     # Fetch and add Item Variant Attributes for each item
#     def get_item_variants(item_code):
#         return frappe.get_all("Item Variant Attribute", filters={"parent": item_code}, fields=["attribute", "attribute_value"])

#     # Function to recursively organize groups and sub-groups
#     def organize_groups(group_name):
#         subgroups = group_hierarchy.get(group_name, [])
#         return {
#             "item_group": group_name,
#             "sub_groups": [organize_groups(sub_group) for sub_group in subgroups],
#             "items": [
#                 {**item, "variant_attributes": get_item_variants(item["item_code"])}
#                 for item in items if item["item_group"] == group_name
#             ]
#         }

#     # Get all top-level (root) groups with no parent
#     root_groups = [group["name"] for group in item_groups if not group["parent_item_group"]]

#     # Organize the response by top-level groups and their sub-groups
#     grouped_response = [organize_groups(group) for group in root_groups]

#     return grouped_response
from collections import defaultdict
import frappe


@frappe.whitelist(allow_guest=True)
def item_group_with_subgroups():
    # Fetch all Website Items
    items = frappe.get_list("Website Item", fields=["item_group", "item_code", "*"])

    # Fetch all Item Groups to get parent-child relationships
    item_groups = frappe.get_all("Item Group", fields=["name", "parent_item_group"])

    # Fetch Website Product Categories to map with Item Groups
    item_groups_products = frappe.get_all(
        "Website Product Category",
        fields=[
            "item_group",
            "item_group_name",
            "product_listing",
            "short_item_description",
            "item_description",
        ],
    )

    # Create a mapping of item group to product categories
    product_category_mapping = {
        product["item_group"]: product for product in item_groups_products
    }

    # Create a mapping of items to their respective groups
    item_group_mapping = defaultdict(list)

    def get_item_variants(item_code):
        # Fetch only the first row of the Item Variant Attribute child table for the given item_code
        variant_attributes = frappe.get_all(
            "Item Variant Attribute",
            filters={"parent": item_code},
            fields=["attribute", "attribute_value"],
        )

        # Filter for the 'volumes' attribute and return the attribute_value, otherwise return None
        volume_attribute = next(
            (
                attr["attribute_value"]
                for attr in variant_attributes
                if attr["attribute"] == "volumes"
            ),
            None,
        )

        return volume_attribute  # This will return the "750" value or None if not found

    for item in items:
        item_details = frappe.get_all(
            "Item",
            filters={"item_code": item["item_code"]},
            fields=["valuation_rate", "standard_rate", "brand", "image"],
            limit=1,
        )
        item_price = frappe.get_all(
            "Item Price",
            filters={"item_code": item["item_code"]},
            fields=["price_list_rate"],
            limit=1,
        )

        # Handle case where item_price might be an empty list
        price = item_price[0]["price_list_rate"] if item_price else None

        item_group_mapping[item["item_group"]].append(
            {
                **item,
                **(item_details[0] if item_details else {}),
                "price": price,
                "volume_attribute": get_item_variants(item["item_code"]),
            }
        )

    # Create a mapping of parent groups to child groups
    parent_groups = defaultdict(list)
    for group in item_groups:
        parent_groups[group["parent_item_group"]].append(group["name"])

    # Prepare the final response
    result = []

    for group in item_groups:
        group_name = group["name"]
        parent_group = group["parent_item_group"]

        # Only include groups that have items directly
        if group_name in item_group_mapping:
            result.append(
                {
                    "item_group": group_name,
                    "parent_group": parent_group,  # Add parent group information here
                    "items": item_group_mapping[group_name],  # This should be a list
                    "product_category": product_category_mapping.get(
                        group_name, {}
                    ),  # Add product category data if available
                }
            )
        elif parent_group and parent_group in item_group_mapping:
            # If this group has items but is not included yet, add it as a parent
            parent_data = next(
                (item for item in result if item["item_group"] == parent_group), None
            )
            if parent_data:
                parent_data.setdefault("sub_groups", []).append(
                    {
                        "item_group": group_name,
                        "parent_group": parent_group,  # Add parent group information for subgroups too
                        "items": item_group_mapping.get(
                            group_name, []
                        ),  # Safely treat as list
                        "product_category": product_category_mapping.get(
                            group_name, {}
                        ),
                    }
                )

    return result


# @frappe.whitelist(allow_guest=True)
# def item_group_with_subgroups():
#     # Fetch all Website Items
#     items = frappe.get_list("Website Item", fields=["item_group", "item_code", "*"])

#     # Fetch all Item Groups to get parent-child relationships
#     item_groups = frappe.get_all("Item Group", fields=["name", "parent_item_group"])

#     # Fetch Website Product Categories to map with Item Groups
#     item_groups_products = frappe.get_all(
#         "Website Product Category",
#         fields=["item_group", "item_group_name", "product_listing", "short_item_description", "item_description"]
#     )

#     # Create a mapping of item group to product categories
#     product_category_mapping = {product["item_group"]: product for product in item_groups_products}

#     # Fetch and add Item Variant Attributes for each item
#     def item_detail():
#         return  frappe.get_all("Item",fields=["item_code", "valuation_rate", "standard_rate"])
#     def get_item_variants(item_code):
#         return frappe.get_all("Item Variant Attribute", filters={"parent": item_code}, fields=["attribute", "attribute_value"])

#     # Create a mapping of items to their respective groups
#     item_group_mapping = defaultdict(list)
#     for item in items:
#         item_details=frappe.get_all("Item",fields=["item_code", "valuation_rate", "standard_rate"])
#         item_group_mapping[item["item_group"]].append({
#             **item,
#             "variant_attributes": get_item_variants(item["item_code"])
#         })

#     # Create a mapping of parent groups to child groups
#     parent_groups = defaultdict(list)
#     for group in item_groups:
#         parent_groups[group["parent_item_group"]].append(group["name"])

#     # Prepare the final response
#     result = []

#     for group in item_groups:
#         group_name = group["name"]
#         parent_group = group["parent_item_group"]

#         # Only include groups that have items directly
#         if group_name in item_group_mapping:
#             result.append({
#                 "item_group": group_name,
#                 "items": item_group_mapping[group_name],
#                 "product_category": product_category_mapping.get(group_name, {})  # Add product category data if available
#             })
#         elif parent_group and parent_group in item_group_mapping:
#             # If this group has items but is not included yet, add it as a parent
#             parent_data = next((item for item in result if item["item_group"] == parent_group), None)
#             if parent_data:
#                 parent_data.setdefault("sub_groups", []).append({
#                     "item_group": group_name,
#                     "items": item_group_mapping.get(group_name, []),
#                     "product_category": product_category_mapping.get(group_name, {})
#                 })

#     return result


import frappe


@frappe.whitelist(allow_guest=True)
def website_product_category():
    # Fetch data from the relevant doctypes
    item_groups_products = frappe.get_all(
        "Website Product Category",
        fields=[
            "item_group",
            "item_group_name",
            "product_listing",
            "short_item_description",
            "item_description",
        ],
    )

    # Initialize the response structure
    response = []

    # Organize data based on product listing
    for item_group in item_groups_products:
        # Create a section for each unique product listing
        section = next(
            (sec for sec in response if sec["name"] == item_group["product_listing"]),
            None,
        )

        if not section:
            section = {"name": item_group["product_listing"], "groups": []}
            response.append(section)

        # Add item group details to the corresponding section
        section["groups"].append(
            {
                "item_group_name": item_group["item_group_name"],
                "item_group": item_group["item_group"],
                # "image": "https://example.com/path/to/image.jpg",  # Placeholder, adjust as needed
                "short_item_description": item_group["short_item_description"],
                "item_description": item_group["item_description"] or None,
            }
        )

    # Return the structured response
    if not response:
        # Return an empty JSON object if no data is found
        return {}

    return {"message": response}


# @frappe.whitelist(allow_guest=True)
# def item_group_with_subgroups():
#     from collections import defaultdict

#     # Fetch all Website Items
#     items = frappe.get_list("Website Item", fields=["item_group", "item_code", "*"])

#     # Fetch all Item Groups to get parent-child relationships
#     item_groups = frappe.get_all("Item Group", fields=["name", "parent_item_group"])

#     # Fetch Website Product Categories to map with Item Groups
#     item_groups_products = frappe.get_all(
#         "Website Product Category",
#         fields=["item_group", "item_group_name", "explore_product", "popular_product", "short_item_description", "item_description"]
#     )

#     # Create a mapping of parent to child groups
#     group_hierarchy = defaultdict(list)
#     for group in item_groups:
#         group_hierarchy[group["parent_item_group"]].append(group["name"])

#     # Create a mapping of item group to product categories
#     product_category_mapping = {product["item_group"]: product for product in item_groups_products}

#     # Fetch and add Item Variant Attributes for each item
#     def get_item_variants(item_code):
#         return frappe.get_all("Item Variant Attribute", filters={"parent": item_code}, fields=["attribute", "attribute_value"])

#     # Function to recursively organize groups and sub-groups
#     def organize_groups(group_name):
#         subgroups = group_hierarchy.get(group_name, [])

#         # Fetch product category data for this group if available
#         product_category_data = product_category_mapping.get(group_name, {})

#         return {
#             "item_group": group_name,
#             "sub_groups": [organize_groups(sub_group) for sub_group in subgroups],
#             "items": [
#                 {**item, "variant_attributes": get_item_variants(item["item_code"])}
#                 for item in items if item["item_group"] == group_name
#             ],
#             "product_category": product_category_data  # Add product category data if available
#         }

#     # Get all top-level (root) groups with no parent
#     root_groups = [group["name"] for group in item_groups if not group["parent_item_group"]]

#     # Organize the response by top-level groups and their sub-groups
#     grouped_response = [organize_groups(group) for group in root_groups]

#     return grouped_response


@frappe.whitelist(allow_guest=True)
def item_list_with_variants():
    # Fetch all Website Items
    items = frappe.get_list("Website Item", fields=["*"])

    # Group items by 'item_group'
    grouped_items = defaultdict(list)
    for item in items:
        # Fetch item variants for each item
        variants = frappe.get_all(
            "Item", filters={"variant_of": item["item_code"]}, fields=["*"]
        )
        item_data = item.copy()  # Copy item data to avoid direct mutation
        item_data["variants"] = variants  # Attach variants to each item
        grouped_items[item["item_group"]].append(item_data)

    # Prepare the response in the desired format
    grouped_response = []
    for item_group, items in grouped_items.items():
        grouped_response.append({"item_group": item_group, "items": items})

    return grouped_response


@frappe.whitelist(allow_guest=True)
def template_groups():
    # Fetch all "Website Item" documents where has_variants is '1'
    items = frappe.get_all("Website Item", filters={"has_variants": 1}, fields=["*"])

    # Return the items as JSON
    return items


import frappe
from collections import defaultdict


@frappe.whitelist(allow_guest=True)
def get_all_published_website_items():
    # Fetch all published Website Items (where published == 1)
    website_items = frappe.get_all(
        "Website Item",
        filters={"published": 1},
        fields=["name", "item_name", "item_code", "route", "published"],
    )

    # Prepare the response
    response = []
    for item in website_items:
        # Fetch the corresponding Item details like image, description, and price
        item_details = frappe.get_value(
            "Item",
            {"item_code": item["item_code"]},
            ["image", "description", "standard_rate"],
        )

        # Prepare the combined data
        item_data = {
            "name": item.get("name"),
            "item_name": item.get("item_name"),
            "item_code": item.get("item_code"),
            "route": item.get("route"),
            "image": (
                item_details[0] if item_details else None
            ),  # Fetch image from Item doctype
            "description": (
                item_details[1] if item_details else None
            ),  # Fetch description from Item doctype
            "price": (
                item_details[2] if item_details else None
            ),  # Fetch standard rate from Item doctype
            "published": item.get("published"),
        }
        response.append(item_data)

    return response


# @frappe.whitelist(allow_guest=True)
# def get_popular_items():
#     # Fetch popular items from Item doctype where sales_count is greater than a threshold (e.g., 50)
#     popular_items = frappe.get_all("Item", filters={"sales_count": [">", 50]}, fields=["name", "item_name", "item_code", "image", "description", "standard_rate"], order_by="sales_count desc")

#     # Prepare the response
#     response = []
#     for item in popular_items:
#         item_data = {
#             "name": item.get("name"),
#             "item_name": item.get("item_name"),
#             "item_code": item.get("item_code"),
#             "image": item.get("image"),
#             "description": item.get("description"),
#             "price": item.get("standard_rate")
#         }
#         response.append(item_data)

#     return response


import frappe


@frappe.whitelist(allow_guest=True)
def get_website_items_with_offers():
    # Fetch all Website Items
    website_items = frappe.get_all(
        "Website Item", fields=["name", "item_name", "item_code", "route", "published"]
    )

    # Prepare the response
    response = []
    for item in website_items:
        # Fetch corresponding offers from the Website Offer child table
        offers = frappe.get_all(
            "Website Offer",
            filters={"parent": item["name"]},
            fields=["offer_title", "offer_subtitle"],
        )

        # Prepare the combined data for each item and its offers
        item_data = {
            "name": item.get("name"),
            "item_name": item.get("item_name"),
            "item_code": item.get("item_code"),
            "route": item.get("route"),
            "offers": offers,  # List of offers related to this item
        }
        response.append(item_data)

    return response


import frappe
from datetime import datetime


@frappe.whitelist(allow_guest=True)
def add_to_cart(item_code, quantity, customer, delivery_date=None):
    # Function to convert date format from DD-MM-YYYY to YYYY-MM-DD
    def convert_date_format(date_str):
        try:
            # Parse the date string in DD-MM-YYYY format
            date_obj = datetime.strptime(date_str, "%d-%m-%Y")
            # Format it in YYYY-MM-DD format
            return date_obj.strftime("%Y-%m-%d")
        except ValueError:
            # Return None or handle invalid date format
            return None

    # Check if a Sales Order already exists for the customer (if any)
    existing_order = frappe.get_all(
        "Sales Order", filters={"customer": customer, "docstatus": 0}, fields=["name"]
    )

    if existing_order:
        # If there's an existing open Sales Order, fetch it
        order_name = existing_order[0]["name"]
        sales_order = frappe.get_doc("Sales Order", order_name)
    else:
        # Create a new Sales Order if none exists
        sales_order = frappe.get_doc(
            {"doctype": "Sales Order", "customer": customer, "items": []}
        )

    # Add or update the item in the Sales Order
    item_exists = False
    for item in sales_order.items:
        if item.item_code == item_code:
            item.qty += quantity
            item_exists = True
            break

    if not item_exists:
        sales_order.append("items", {"item_code": item_code, "qty": quantity})

    # Convert the delivery date format if provided
    if delivery_date:
        formatted_date = convert_date_format(delivery_date)
        if formatted_date:
            sales_order.delivery_date = formatted_date
        else:
            frappe.throw(_("Invalid date format. Please use DD-MM-YYYY format."))

    # Save the Sales Order
    sales_order.save()

    return {
        "message": "Item added to cart successfully.",
        "sales_order": sales_order.name,
    }


# import frappe

# @frappe.whitelist(allow_guest=True)
# def remove_from_cart(item_code, customer):
#     # Fetch the existing Sales Order for the customer
#     existing_order = frappe.get_all("Sales Order", filters={"customer": customer, "docstatus": 0}, fields=["name"])

#     if not existing_order:
#         return {"message": "No open sales order found for the customer."}

#     order_name = existing_order[0]['name']
#     sales_order = frappe.get_doc("Sales Order", order_name)

#     # Remove the item from the Sales Order
#     item_removed = False
#     items_to_remove = [item for item in sales_order.items if item.item_code == item_code]

#     for item in items_to_remove:
#         sales_order.items.remove(item)
#         item_removed = True

#     if item_removed:
#         sales_order.save()
#         return {"message": "Item removed from cart successfully."}

#     return {"message": "Item not found in the cart."}


import frappe


@frappe.whitelist(allow_guest=True)
def get_order_history(customer):
    # Fetch the Sales Orders for the customer
    orders = frappe.get_all(
        "Sales Order",
        filters={"customer": customer, "docstatus": 1},
        fields=["name", "transaction_date", "grand_total", "status"],
    )

    # Prepare the response
    response = []
    for order in orders:
        response.append(
            {
                "order_id": order["name"],
                "transaction_date": order["transaction_date"],
                "grand_total": order["grand_total"],
                "status": order["status"],
            }
        )

    return response


# Cart Items list
@frappe.whitelist(allow_guest=True)
def cart_items():
    all_records = []
    items_records = []
    final_items_in_cart = []
    cart_details_list = frappe.get_list(
        "Quotation", filters={"owner": frappe.session.user, "docstatus": 0}
    )
    for records in cart_details_list:
        single_record = frappe.get_doc("Quotation", records.name)
        all_records.append(single_record)
    for items in all_records:
        items_records.append(items.items)
    for single_items in items_records:
        for item in single_items:
            final_items_in_cart.append(
                {"item_code": item.item_code, "qty": item.qty, "MRP": item.net_amount}
            )
    return final_items_in_cart


# Fetch


# parent item group
@frappe.whitelist()
def get_parent_item_groups():
    parent_item_groups = frappe.get_list(
        "Item Group", filters={"is_group": "1"}, fields=["name"]
    )
    return parent_item_groups


# Profile API


# create_notification_log
import frappe
from frappe import _
from frappe.utils import strip_html

@frappe.whitelist(allow_guest=True)
def get_notifications_by_user(username):
    """
    Get notifications for a specific user.
    """
    try:
        notifications = frappe.get_all(
            "Notification Log", 
            filters={"for_user": username}, 
            fields=["*"]
        )

        for n in notifications:
            if n.get("email_content"):
                n["email_content"] = strip_html(n["email_content"])

        return {"notifications": notifications}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), _("Failed to retrieve notifications"))
        return {"error": str(e), "message": _("Failed to retrieve notifications")}



# mycart api


import frappe
from frappe import _


@frappe.whitelist(allow_guest=True)
def get_cart_history(username):
    """
    Get cart history along with items and taxes for a specific user.
    """
    try:
        # Fetch sales orders for the given user
        sales_orders = frappe.get_all(
            "Sales Order",
            filters={"customer": username, "docstatus": 1},
            fields=["name", "customer", "transaction_date", "grand_total"],
        )

        # Initialize a list to store sales orders with items and taxes
        cart_history = []

        # For each sales order, fetch its items and taxes (child tables)
        for order in sales_orders:
            # Fetch the Sales Order document including child table items and taxes
            sales_order_doc = frappe.get_doc("Sales Order", order["name"])

            # Add items and taxes to the order details
            order_with_items_and_taxes = {
                "name": sales_order_doc.name,
                "customer": sales_order_doc.customer,
                "transaction_date": sales_order_doc.transaction_date,
                "grand_total": sales_order_doc.grand_total,
                "items": [],
                "taxes": [],
            }

            # Loop through the items (child table)
            for item in sales_order_doc.items:
                order_with_items_and_taxes["items"].append(
                    {
                        "item_code": item.item_code,
                        "item_name": item.item_name,
                        "qty": item.qty,
                        "rate": item.rate,
                        "amount": item.amount,
                    }
                )

            # Loop through the taxes (child table)
            for tax in sales_order_doc.taxes:
                order_with_items_and_taxes["taxes"].append(
                    {
                        "account_head": tax.account_head,
                        "rate": tax.rate,
                        "tax_amount": tax.tax_amount,
                        "description": tax.description,
                    }
                )

            # Append the order with its items and taxes to the cart history
            cart_history.append(order_with_items_and_taxes)

        return {"cart_history": cart_history}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), _("Failed to retrieve cart history"))
        return {"error": str(e), "message": _("Failed to retrieve cart history")}


import urllib.parse


@frappe.whitelist(allow_guest=True)
def generate_pdf_link(order_name):
    """
    Generates the URL to download the PDF of a Sales Order.
    """
    base_url = frappe.utils.get_url()
    docname = urllib.parse.quote(order_name)
    pdf_url = f"{base_url}/printview?doctype=Sales%20Order&name={docname}&trigger_print=1&format=Standard&no_letterhead=1&letterhead=No%20Letterhead&_lang=en"

    return pdf_url


from webshop.webshop.shopping_cart.cart import *
from webshop.webshop.shopping_cart.cart import _get_cart_quotation


@frappe.whitelist(allow_guest=True)
def update_cart_items(items, with_items=False):
    quotation = _get_cart_quotation()
    empty_cart = False

    # Check if `items` is passed as a JSON string, convert it to a Python list if needed
    if isinstance(items, str):
        items = frappe.parse_json(items)

    # Loop through the list of items
    for item in items:
        item_code = item.get("item_code")
        qty = flt(item.get("qty", 0))
        additional_notes = item.get("additional_notes", None)

        # Remove item if qty is 0
        if qty == 0:
            quotation_items = [
                q_item
                for q_item in quotation.get("items")
                if q_item.item_code != item_code
            ]
            if quotation_items:
                quotation.set("items", quotation_items)
            else:
                empty_cart = True
        else:
            # Fetch warehouse for the item
            warehouse = frappe.get_cached_value(
                "Website Item", {"item_code": item_code}, "website_warehouse"
            )

            # Check if item already exists in the cart
            quotation_items = [
                q_item
                for q_item in quotation.get("items")
                if q_item.item_code == item_code
            ]
            if not quotation_items:
                # Add new item to the cart
                quotation.append(
                    "items",
                    {
                        "doctype": "Quotation Item",
                        "item_code": item_code,
                        "qty": qty,
                        "additional_notes": additional_notes,
                        "warehouse": warehouse,
                    },
                )
            else:
                # Update quantity and other details for the existing item
                quotation_items[0].qty = qty
                quotation_items[0].warehouse = warehouse
                quotation_items[0].additional_notes = additional_notes

    apply_cart_settings(quotation=quotation)

    quotation.flags.ignore_permissions = True
    quotation.payment_schedule = []

    # Save or delete the quotation based on the status
    if not empty_cart:
        quotation.save()
    else:
        quotation.delete()
        quotation = None

    set_cart_count(quotation)

    # Return appropriate response with or without items
    if cint(with_items):
        context = get_cart_quotation(quotation)
        return {
            "items": frappe.render_template(
                "templates/includes/cart/cart_items.html", context
            ),
            "total": frappe.render_template(
                "templates/includes/cart/cart_items_total.html", context
            ),
            "taxes_and_totals": frappe.render_template(
                "templates/includes/cart/cart_payment_summary.html", context
            ),
        }
    else:
        return {"name": quotation.name if quotation else None}


@frappe.whitelist(allow_guest=True)  # This makes the function accessible via API
def get_item_tax(item_code, customer=None):
    # Example of fetching tax rule for a specific item
    item = frappe.get_doc("Item", item_code)
    taxes = frappe.get_all("Item Tax", filters={"parent": item_code}, fields=["*"])

    if not taxes:
        frappe.throw(_("No tax rule found for item {0}").format(item_code))

    tax_details = []
    for tax in taxes:
        tax_details.append(
            {"tax_type": tax.item_tax_template, "rate": tax.tax_category}
        )

    return {"item_code": item_code, "tax_details": tax_details}


@frappe.whitelist(allow_guest=1)
def item_wise_assets(
    filters={},
    fields=["*"],
    limit_start=0,
    limit_page_length=100,
    order_by=None,
    group_by=None,
):
    # Adjust order
    item_order_by = order_by
    if order_by and "price_list_rate" in order_by:
        item_order_by = None

    # Fetch items
    items = frappe.db.get_list(
        "Item",
        filters=frappe.parse_json(filters),
        fields=frappe.parse_json(fields),
        limit_start=limit_start,
        limit_page_length=limit_page_length,
        order_by=item_order_by,
        group_by=group_by,
    )

    # print(items, "\n\n\n\n\n\n\nn\n\nn\n\n")

    # Fetch product images
    custom_assets_list = frappe.db.get_all(
        "Product Image - Child",
        filters={"parenttype": "Item"},
        fields=["*"],
        order_by="parent",
        limit=None,
    )

    # Group images
    grouped_asset_list = {}
    for item in custom_assets_list:
        parent = item["parent"]
        if parent not in grouped_asset_list:
            grouped_asset_list[parent] = []
        grouped_asset_list[parent].append(item)

    today = datetime.datetime.now().date()

    # Fetch item prices
    item_prices = frappe.db.get_all(
        "Item Price",
        fields=[
            "item_code",
            "uom",
            "price_list",
            "price_list_rate",
            "valid_from",
            "valid_upto",
        ],
        filters={"valid_from": ["<=", today]},
        or_filters=[
            {"valid_upto": [">=", today]},
            {"valid_upto": ["is", "not set"]},
        ],
        limit=None,
    )

    # Group prices
    item_price_list = {}
    for price in item_prices:
        item_code = price["item_code"]
        if item_code not in item_price_list:
            item_price_list[item_code] = []
        item_price_list[item_code].append(price)

    attributes = frappe.get_all(
        "Variant Attribute",
        fields=["*"],
        filters={"parenttype": "Item"},
    )

    item_attribute_list = {}
    for attribute in attributes:
        parent = attribute["parent"]
        if parent not in item_attribute_list:
            item_attribute_list[parent] = []
        item_attribute_list[parent].append(attribute)

    def get_item_variants(item_name):
        item_variants = frappe.db.get_all(
            "Item",
            fields=["name", "variant_of"],
            filters={
                "variant_of": item_name,
                "has_variants": 0,
            },
        )

        attribute_groups = {}

        for variant in item_variants:
            # Fetch attributes for each variant
            attributes = frappe.get_all(
                "Item Variant Attribute",
                fields=["attribute", "attribute_value"],
                filters={"parent": variant["name"]},
            )

            for attr in attributes:
                attribute_name = attr["attribute"]
                attribute_value = attr["attribute_value"]

                if attribute_name not in attribute_groups:
                    attribute_groups[attribute_name] = {}

                if attribute_value not in attribute_groups[attribute_name]:
                    attribute_groups[attribute_name][attribute_value] = set()

                for other_attr in attributes:
                    if other_attr["attribute"] != attribute_name:
                        attribute_groups[attribute_name][attribute_value].add(
                            other_attr["attribute_value"]
                        )

        for attribute_name, value_group in attribute_groups.items():
            for attribute_value, related_values in value_group.items():
                attribute_groups[attribute_name][attribute_value] = list(related_values)

        return attribute_groups
