import frappe, re

# Get the Customers


@frappe.whitelist(allow_guest=True)
def get_customer(
    salesPersonEmailId,
    filter=None,
    customerName=None,
    customerPhone=None,
    customerCompany=None,
    isTeam="Self",
    limit=None,
):
    final_record = []

    # Get current sales person name
    sales_person_name = frappe.call(
        "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
        sales_person_id=salesPersonEmailId,
    ).get("sales_person")

    # Prepare filters
    filters = {}
    filters["custom_sales_person"] = sales_person_name
    if limit:
        limit = int(limit)
    if isTeam == "Self":
        filters["custom_sales_person"] = sales_person_name
    elif isTeam == "Team":
        filters["custom_sales_person"] = ["!=", sales_person_name]
    


    customer_records = frappe.get_list(
        "Customer",
        filters=filters,
        fields=[
            "customer_name",
            "customer_group",
            "lead_name",
            "custom_start_time",
            "custom_end_time",
            "custom_from",
            "custom_to",
            "name",
            "custom_email",
            "custom_mobile",
            "custom_sales_person",
            "territory",
            "company",
        ],
        limit=limit,
    )

    for data in customer_records:
        assigned_territories = frappe.db.get_all(
            "Territory",
            filters={"name": data.get("territory")},
            fields=["name", "territory_name"],
        )
        kyc_verification = frappe.get_list(
            "KYC Verification", {"reference_name": data.name}
        )

        assigned_sales_person = frappe.db.get_all(
            "Sales Person",
            filters={"name": data.get("custom_sales_person")},
            fields=["name", "sales_person_name"],
        )

        # Get related contact(s)
        contact_names = frappe.get_all(
            "Dynamic Link",
            filters={
                "link_doctype": "Customer",
                "link_name": data.name,
                "parenttype": "Contact",
            },
            pluck="parent",
            ignore_permissions=True,
        )

        contact_details_list = []
        for contact_name in contact_names:
            contact_details = frappe.db.get_value(
                "Contact",
                contact_name,
                ["company_name", "mobile_no", "email_id", "first_name"],
                as_dict=True,
            )
            if contact_details:
                contact_details_list.append(contact_details)

        # Get related addresses
        address_records = frappe.get_list(
            "Address",
            filters={"link_doctype": "Customer", "link_name": data.get("name")},
            fields=[
                "address_line1",
                "name",
                "address_line2",
                "city",
                "state",
                "country",
                "pincode",
                "address_type",
                "gstin",
                "is_primary_address",
                "is_shipping_address",
            ],
        )

        address_list = [
            {
                "address_id": address.get("name"),
                "address_line1": address.get("address_line1"),
                "address_line2": address.get("address_line2"),
                "city": address.get("city"),
                "state": address.get("state"),
                "country": address.get("country"),
                "pincode": address.get("pincode"),
                "address_type": address.get("address_type"),
                "gstin": address.get("gstin"),
                "is_shipping_address": address.get("is_shipping_address"),
                "is_primary_address": address.get("is_primary_address"),
            }
            for address in address_records
        ]

        customer_details = {
            "customer_name": data.get("customer_name"),
            "customer_group": data.get("customer_group"),
            "territory": assigned_territories,
            "lead_name": data.get("lead_name"),
            "customer_lead_company_name": frappe.db.get_value(
                "Lead", {"name": data.get("lead_name")}, "company_name"
            )
            or None,
            "shopstarttime": data.get("custom_start_time"),
            "shopendtime": data.get("custom_end_time"),
            "deliveryfrom": data.get("custom_from"),
            "deliveryto": data.get("custom_to"),
            "name": data.get("name"),
            "sales_person": assigned_sales_person,
            "address": address_list,
            "Kycverification": True if kyc_verification else False,
            "contact_details": contact_details_list,
        }

        final_record.append(customer_details)

    # Apply filter logic if provided
    if filter == "Name" and customerName:
        customerName_lower = customerName.lower()
        filtered_records = []
        for record in final_record:
            contact_details = record.get("contact_details", [])
            if contact_details:
                last_contact = contact_details[-1]
                if (
                    last_contact.get("first_name")
                    and customerName_lower in last_contact.get("first_name").lower()
                ):
                    filtered_records.append(record)
        return filtered_records

    elif filter == "Phone" and customerPhone:
        filtered_records = []
        normalized_input = re.sub(r"\D", "", customerPhone)
        for record in final_record:
            contact_details = record.get("contact_details", [])
            if contact_details:
                last_contact = contact_details[-1]
                mobile_no = last_contact.get("mobile_no", "")
                normalized_mobile = re.sub(r"\D", "", mobile_no)
                if normalized_input in normalized_mobile:
                    filtered_records.append(record)
        return filtered_records

    elif filter == "Organization" and customerCompany:
        customerOrganization_lower = customerCompany.lower()
        filtered_records = [
            record
            for record in final_record
            if customerOrganization_lower
            in (record.get("customer_lead_company_name") or "").lower()
        ]
        return filtered_records

    return final_record


@frappe.whitelist(allow_guest=True)
def customer_details(customer_id):
    customer_doc = frappe.get_doc("Customer", customer_id)
    customer_details = customer_doc.as_dict()

    assigned_territories = frappe.db.get_all(
            "Territory",
            filters={"name": customer_details.get("territory")},
            fields=["name", "territory_name"],
        )
    contact_names = frappe.get_all(
        "Dynamic Link",
        filters={
            "link_doctype": "Customer",
            "link_name": customer_id,
            "parenttype": "Contact",
        },
        pluck="parent",
        ignore_permissions=True,
    )
    kyc_verification = frappe.get_list(
        "KYC Verification", {"reference_name": customer_id}
    )

    contact_details_list = []
    for contact_name in contact_names:
        contact_details = frappe.db.get_value(
            "Contact",
            contact_name,
            [
                "company_name",
                "mobile_no",
                "email_id",
                "name",
                "phone",
                "is_primary_contact",
                "first_name",
            ],
            as_dict=True,
        )
        if contact_details:
            contact_details_list.append(contact_details)

    address_records = frappe.get_list(
        "Address",
        filters={"link_doctype": "Customer", "link_name": customer_id},
        fields=[
            "address_line1",
            "name",
            "address_line2",
            "city",
            "state",
            "country",
            "pincode",
            "address_type",
            "gstin",
            "is_primary_address",
            "is_shipping_address",
        ],
    )

    address_list = []
    for address in address_records:
        address_list.append(
            {
                "address_id": address.get("name"),
                "address_line1": address.get("address_line1"),
                "address_line2": address.get("address_line2"),
                "city": address.get("city"),
                "state": address.get("state"),
                "country": address.get("country"),
                "pincode": address.get("pincode"),
                "address_type": address.get("address_type"),
                "gstin": address.get("gstin"),
                "is_shipping_address": address.get("is_shipping_address"),
                "is_primary_address": address.get("is_primary_address"),
            }
        )

    order_count = frappe.db.count("Sales Order", {"customer": customer_id})
    invoice_count = frappe.db.count("Sales Invoice", {"customer": customer_id})
    total_order_amt = (
        frappe.db.sql(
            """
        SELECT SUM(rounded_total) 
        FROM `tabSales Order` 
        WHERE customer=%s AND docstatus=1
        """,
            (customer_id),
        )[0][0]
        or 0
    )
    total_invoiced = (
        frappe.db.sql(
            """
        SELECT SUM(grand_total) 
        FROM `tabSales Invoice` 
        WHERE customer=%s AND docstatus=1
        """,
            (customer_id),
        )[0][0]
        or 0
    )

    # due_amount = frappe.db.sql(
    #     """
    #     SELECT SUM(outstanding_amount)
    #     FROM `tabSales Invoice`
    #     WHERE customer=%s AND docstatus=1
    #     """, (customer_id)
    # )[0][0] or 0

    response = {
        "customer_name": customer_details.get("customer_name"),
        "territory": assigned_territories,
        "custom_sales_person": customer_details.get("custom_sales_person"),
        "customer_group": customer_details.get("customer_group"),
        "lead_name": customer_details.get("lead_name"),
        "shop_start_time": customer_details.get("custom_start_time"),
        "shop_end_time": customer_details.get("custom_end_time"),
        "delivery_from": customer_details.get("custom_from"),
        "delivery_to": customer_details.get("custom_to"),
        "contact_details": contact_details_list,
        "address_details": address_list,
        "order_count": order_count,
        "total_order_amt": total_order_amt,
        "invoice_count": invoice_count,
        "total_invoiced": total_invoiced,
        "id": customer_details.get("name"),
        "Kycverification": True if kyc_verification else False,
        # "due_amount": due_amount,
    }

    return response  # Return JSON response


@frappe.whitelist()
def set_primary_contact(doc, method=None):
    if not doc.get("is_primary_contact"):
        return

    # Get linked doctype and name (Lead or Customer)
    link_doctype = None
    link_name = None
    for link in doc.get("links", []):
        if link.link_doctype in ["Lead", "Customer"]:
            link_doctype = link.link_doctype
            link_name = link.link_name
            break

    if not link_doctype or not link_name:
        return

    # Get all other contacts linked to the same Lead or Customer
    other_links = frappe.get_all(
        "Dynamic Link",
        filters={
            "link_doctype": link_doctype,
            "link_name": link_name,
            "parenttype": "Contact",
            "parent": ["!=", doc.name],
        },
        fields=["parent"],
    )

    contact_names = [d.parent for d in other_links]

    # Set is_primary_contact = 0 for all other contacts
    if contact_names:
        frappe.db.set_value(
            "Contact", {"name": ["in", contact_names]}, "is_primary_contact", 0
        )


def activity_mobileset_primary_contact(doc, method):
    if doc.is_primary_contact:
        if doc.links and doc.links[0].link_name:
            customer_name = doc.links[0].link_name

            # Unset primary contact for all other contacts linked to the same customer
            frappe.db.sql(
                """
                UPDATE `tabContact`
                SET is_primary_contact = 0
                WHERE name != %s
                AND exists (
                    SELECT 1 FROM `tabDynamic Link` dl
                    WHERE dl.parent = `tabContact`.name
                    AND dl.link_doctype = 'Customer'
                    AND dl.link_name = %s
                )
            """,
                (doc.name, customer_name),
            )

            frappe.db.commit()

        # Ensure the current document keeps is_primary_contact = 1
        frappe.db.set_value("Contact", doc.name, "is_primary_contact", 1)


def activity_mobileset_primary_address(doc, method):
    if doc.is_primary_contact:
        if doc.links and doc.links[0].link_name:
            customer_name = doc.links[0].link_name

            # Unset primary contact for all other contacts linked to the same customer
            frappe.db.sql(
                """
                UPDATE `tabAddress`
                SET is_primary_contact = 0
                WHERE name != %s
                AND exists (
                    SELECT 1 FROM `tabDynamic Link` dl
                    WHERE dl.parent = `tabContact`.name
                    AND dl.link_doctype = 'Customer'
                    AND dl.link_name = %s
                )
            """,
                (doc.name, customer_name),
            )

            frappe.db.commit()

        # Ensure the current document keeps is_primary_contact = 1
        frappe.db.set_value("Contact", doc.name, "is_primary_contact", 1)


# Get the Customers
# @frappe.whitelist(allow_guest=True)
# def get_customer(salesPersonEmailId):
#     final_record = []

#     sales_person_name = frappe.call(
#         "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
#         sales_person_id=salesPersonEmailId,
#     ).get("sales_person")

#     customer_records = frappe.get_list(
#         "Customer",
#         filters={"custom_sales_person": sales_person_name},
#         fields=[
#             "customer_name", "customer_group", "lead_name",
#             "custom_start_time", "custom_end_time",
#             "custom_from", "custom_to","name"
#         ]
#     )

#     for data in customer_records:
#         customer_details = {
#             "customer_name": data.get("customer_name"),
#             "customer_group": data.get("customer_group"),
#             "lead_name": data.get("lead_name"),
#             "shopstarttime": data.get("custom_start_time"),
#             "shopendtime": data.get("custom_end_time"),
#             "deliveryfrom": data.get("custom_from"),
#             "deliveryto": data.get("custom_to"),
#             "name":data.get("name"),
#             "address": []
#         }

#         address_records = frappe.get_list(
#             "Address",
#             filters={
#                 "link_doctype": "Customer",
#                 "link_name": data.get("name")
#             },
#             fields=["address_line1", "address_line2", "city", "state", "country", "pincode", "address_type"]
#         )
#         for address in address_records:
#             customer_details["address"].append({
#                 "address_line1": address.get("address_line1"),
#                 "address_line2": address.get("address_line2"),
#                 "city": address.get("city"),
#                 "state": address.get("state"),
#                 "country": address.get("country"),
#                 "pincode": address.get("pincode"),
#                 "address_type": address.get("address_type")

#             })

#         final_record.append(customer_details)

#     return final_record


def set_default_price_list(doc, method):
    if not doc.default_price_list:
        frappe.db.set_value(
            "Customer", doc.name, "default_price_list", "Standard Selling"
        )
        frappe.db.commit()
