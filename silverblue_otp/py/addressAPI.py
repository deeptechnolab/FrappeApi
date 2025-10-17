import frappe
from frappe import _
from silverblue_otp.utils.commonAPIs import (
    create_new_contact,
    create_new_address,
    update_address,
    update_contact,
)


@frappe.whitelist(allow_guest=True)
def add_customer_address(
    CustomerId=None,
    Doctype="Customer",
    AddressType=None,
    GSTIN=None,
    PostalCode=None,
    AddressLine1=None,
    AddressLine2=None,
    City=None,
    State=None,
    is_primary_address=None,
    is_shipping_address=None,
    gstin=None,
    Country="India",
):
    address_record = frappe.new_doc("Address")
    address_record.address_type = AddressType
    address_record.address_line1 = AddressLine1
    address_record.address_line2 = AddressLine2
    address_record.city = City
    address_record.state = State
    address_record.country = Country
    address_record.pincode = PostalCode
    address_record.is_primary_address = is_primary_address
    address_record.is_shipping_address = is_shipping_address
    address_record.gstin = gstin
    link_entry = address_record.append("links", {})
    link_entry.link_doctype = Doctype
    link_entry.link_name = CustomerId
    address_record.insert(ignore_permissions=True)
    frappe.db.commit()

    return address_record.name


# @frappe.whitelist(allow_guest=True)
# def create_customer_with_address(
#     customer_name,
#     customer_group,
#     territory="All Territories",
#     customer_type="Individual",
#     address_type=None,
#     postal_code=None,
#     address_line1=None,
#     address_line2=None,
#     city=None,
#     state=None,
#     is_primary_address=None,
#     is_shipping_address=False,
#     gstin=None,
#     country="India"
# ):
#     if not (customer_name and customer_group and territory):
#         frappe.throw(_("Customer name, group, and territory are required"))

#     if frappe.db.exists("Customer", {"customer_name": customer_name}):
#         return {"message": _("Customer already exists")}
#     employee =frappe.get_doc("Employee", {"user_id":frappe.session.user}  )

#     sales_person =frappe.get_doc("Sales Person",{"employee": employee.name})
#     customer_doc = frappe.get_doc({
#         "doctype": "Customer",
#         "customer_name": customer_name,
#         "customer_group": customer_group,
#         "territory": territory,
#         "customer_type": customer_type,
#         "custom_sales_person": sales_person.name
#     })
#     customer_doc.insert(ignore_permissions=True)

#     address_record = frappe.new_doc("Address")
#     address_record.address_type = address_type
#     address_record.address_line1 = address_line1
#     address_record.address_line2 = address_line2
#     address_record.city = city
#     address_record.state = state
#     address_record.country = country
#     address_record.pincode = postal_code
#     address_record.is_primary_address=is_primary_address
#     address_record.is_shipping_address=is_shipping_address
#     address_record.gstin=gstin
#     link_entry = address_record.append("links", {})
#     link_entry.link_doctype = "Customer"
#     link_entry.link_name = customer_doc.name
#     address_record.insert(ignore_permissions=True)

#     frappe.db.commit()

#     return {
#         "message": _("Customer and address created successfully"),
#         "customer_id": customer_doc.name,
#         "address_id": address_record.name
#     }


@frappe.whitelist(allow_guest=True)
def create_customer_with_address(
    company_name,
    customer_name,
    customer_group,
    mobile,
    email,
    whatsapp_number=None,
    lead_name=None,
    territory=None,
    address_type=None,
    postal_code=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    is_shipping_address=None,
    gstin=None,
    country="India",
    is_primary_address=None,
    secondary_address=None,
):
    try:
        # Validate required fields
        if not (customer_name and customer_group and territory):
            frappe.throw(_("Customer name, group, and territory are required"))

        # Check if the customer already exists
        if frappe.db.exists("Customer", {"customer_name": customer_name}):
            return {"status": "error", "message": _("Customer already exists")}

        # Fetch sales person linked to the current user
        employee = frappe.get_doc("Employee", {"user_id": frappe.session.user})
        sales_person = frappe.get_doc("Sales Person", {"employee": employee.name})

        # Create the customer document
        customer_doc = frappe.get_doc(
            {
                "doctype": "Customer",
                "customer_name": customer_name,
                "customer_group": customer_group,
                "custom_mobile": mobile,
                "custom_whatsapp_number": whatsapp_number,
                "custom_email": email,
                "territory": territory,
                "custom_sales_person": sales_person.name,
                "lead_name": lead_name,
                "customer_type": "Company",
            }
        )

        customer_doc.insert(ignore_permissions=True)
        create_new_contact(
            party_type="Customer",
            party=customer_doc.name,
            whatsapp_number=whatsapp_number,
            contact_person_name=customer_name,
            mobile_no=mobile,
            email_id=email,
            company_name=company_name,
        )

        if lead_name:
            # Create a link between the customer and lead
            address_doc = frappe.get_list(
                "Address", filters={"link_name": lead_name}, fields=["name"]
            )
            if address_doc:
                address_doc = frappe.get_doc("Address", address_doc[0].name)
                address_doc.append(
                    "links",
                    {"link_doctype": "Customer", "link_name": customer_doc.name},
                )
                if is_shipping_address:
                    address_doc.address_type = address_type
                    address_doc.address_line1 = address_line1
                    address_doc.address_line2 = address_line2
                    address_doc.city = city
                    address_doc.state = state
                    address_doc.country = country
                    address_doc.pincode = postal_code
                    address_doc.is_primary_address = True
                    address_doc.is_shipping_address = True
                    address_doc.gstin = gstin

                    address_doc.save()
                    frappe.db.commit()
                else:
                    if secondary_address:
                        shipping_address = frappe.new_doc("Address")
                        shipping_address.address_type = secondary_address.get(
                            "address_type", "Home"
                        )
                        shipping_address.address_line1 = secondary_address.get(
                            "address_line1"
                        )
                        shipping_address.address_line2 = secondary_address.get(
                            "address_line2"
                        )
                        shipping_address.city = secondary_address.get("city")
                        shipping_address.state = secondary_address.get("state")
                        shipping_address.country = secondary_address.get("country")
                        shipping_address.pincode = secondary_address.get("postal_code")
                        shipping_address.is_primary_address = False
                        shipping_address.is_shipping_address = True
                        shipping_address.gstin = secondary_address.get("gstin")

                        link_entry = shipping_address.append("links", {})
                        link_entry.link_doctype = "Customer"
                        link_entry.link_name = customer_doc.name
                        shipping_address.insert(ignore_permissions=True)
                        frappe.db.commit()
                        # address_records.append(shipping_address)
                return {
                    "status": "success",
                    "message": _("Customer created successfully."),
                    "customer_id": customer_doc.name,
                }
            else:
                frappe.throw(_("Address does not exist"))

        else:
            address_records = []

            # Case 1: Single address with both primary and shipping set to True
            if is_shipping_address:
                address_record = frappe.new_doc("Address")
                address_record.address_type = address_type
                address_record.address_line1 = address_line1
                address_record.address_line2 = address_line2
                address_record.city = city
                address_record.state = state
                address_record.country = country
                address_record.pincode = postal_code
                address_record.is_primary_address = True
                address_record.is_shipping_address = True
                address_record.gstin = gstin

                link_entry = address_record.append("links", {})
                link_entry.link_doctype = "Customer"
                link_entry.link_name = customer_doc.name
                address_record.insert(ignore_permissions=True)
                address_records.append(address_record)

            # Case 2: Separate primary and shipping addresses
            else:
                # Primary address
                primary_address = frappe.new_doc("Address")
                primary_address.address_type = address_type or "Office"
                primary_address.address_line1 = address_line1
                primary_address.address_line2 = address_line2
                primary_address.city = city
                primary_address.state = state
                primary_address.country = country
                primary_address.pincode = postal_code
                primary_address.is_primary_address = True
                primary_address.is_shipping_address = False
                primary_address.gstin = gstin

                link_entry = primary_address.append("links", {})
                link_entry.link_doctype = "Customer"
                link_entry.link_name = customer_doc.name
                primary_address.insert(ignore_permissions=True)
                address_records.append(primary_address)

                # Shipping address (if secondary address data is provided)
                if secondary_address:
                    shipping_address = frappe.new_doc("Address")
                    shipping_address.address_type = secondary_address.get(
                        "address_type", "Home"
                    )
                    shipping_address.address_line1 = secondary_address.get(
                        "address_line1"
                    )
                    shipping_address.address_line2 = secondary_address.get(
                        "address_line2"
                    )
                    shipping_address.city = secondary_address.get("city")
                    shipping_address.state = secondary_address.get("state")
                    shipping_address.country = secondary_address.get("country")
                    shipping_address.pincode = secondary_address.get("postal_code")
                    shipping_address.is_primary_address = False
                    shipping_address.is_shipping_address = True
                    shipping_address.gstin = secondary_address.get("gstin")

                    link_entry = shipping_address.append("links", {})
                    link_entry.link_doctype = "Customer"
                    link_entry.link_name = customer_doc.name
                    shipping_address.insert(ignore_permissions=True)
                    address_records.append(shipping_address)

            # Commit changes to the database
            frappe.db.commit()

        return {
            "status": "success",
            "message": _("Customer created successfully."),
            "customer_id": customer_doc.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Customer With Address Error")
        return {
            "status": "error",
            "message": _(
                "Failed to create customer. Please check the input data and try again."
            ),
            "error": str(e),  # Optional: Include error details for debugging
        }


# @frappe.whitelist(allow_guest=True)
# def create_customer(
#     company_name,
#     customer_name,
#     customer_group,
#     mobile,
#     email,
#     custom_start_time,
#     custom_end_time,
#     custom_from,
#     custom_to,
#     lead_name=None,
#     territory="All Territories",
#     postal_code=None,
#     address_line1=None,
#     address_line2=None,
#     city=None,
#     state=None,
#     gstin=None,
#     country="India",
#     is_primary_address=None,
#     is_shipping_address=None,
# ):
#     try:
#         if not (customer_name and customer_group and territory):
#             frappe.throw(_("Customer name, group, and territory are required"))

#         # if frappe.db.exists("Customer", {"customer_name": customer_name}):
#         #     return {"status": "error", "message": _("Customer already exists")}

#         existing_contact = frappe.db.exists("Contact", {"mobile_no": mobile})
#         if existing_contact:
#             return {"status": "error", "message": _("A customer with this mobile number already exists.")}

#         employee = frappe.get_doc("Employee", {"user_id": frappe.session.user})
#         sales_person = frappe.get_doc("Sales Person", {"employee": employee.name})

#         # Create Customer
#         customer_doc = frappe.get_doc(
#             {
#                 "doctype": "Customer",
#                 "customer_name": company_name,
#                 "customer_group": customer_group,
#                 "territory": territory,
#                 "custom_sales_person": sales_person.name,
#                 "lead_name": lead_name,
#                 "customer_type": "Company",
#                 "custom_start_time": custom_start_time,
#                 "custom_end_time": custom_end_time,
#                 "custom_from": custom_from,
#                 "custom_to": custom_to,
#             }
#         )

#         customer_doc.insert(ignore_permissions=True)

#         # Create Contact
#         create_new_contact(
#             party_type="Customer",
#             party=customer_doc.name,
#             contact_person_name=customer_name,
#             mobile_no=mobile,
#             email_id=email,
#             company_name=company_name
#         )

#         # Create Address
#         create_new_address(
#             party_type="Customer",
#             party=customer_doc.name,
#             address_line_1=address_line1,
#             address_line_2=address_line2,
#             city=city,
#             state=state,
#             pincode=postal_code,
#             country=country,
#             is_primary_address=is_primary_address,
#             is_shipping_address=is_shipping_address,
#             gstin=gstin
#         )

#         return {
#             "status": "success",
#             "message": _("Customer created successfully."),
#             "customer_id": customer_doc.name,
#         }

#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "Create Customer With Address Error")
#         return {
#             "status": "error",
#             "message": _("Failed to create customer. Please check the input data and try again."),
#             "error": str(e),
#         }


@frappe.whitelist(allow_guest=True)
def create_customer(
    company_name,
    customer_name,
    customer_group,
    mobile,
    custom_start_time,
    custom_end_time,
    custom_from,
    custom_to,
    lead_name=None,
    territory="All Territories",
    postal_code=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    gstin=None,
    country="India",
    is_primary_address=None,
    is_shipping_address=None,
    email=None,
):
    try:
        if not (customer_name and customer_group and territory):
            frappe.throw(_("Customer name, group, and territory are required"))
        if lead_name:
            existing_customer = frappe.db.get_value(
                "Customer", {"lead_name": lead_name}, "name"
            )
            if existing_customer:
                if existing_customer:
                    return {
                        "status": "error",
                        "message": "Customer already created from this lead.",
                    }

        existing_contact = frappe.db.get_value("Contact", {"mobile_no": mobile}, "name")

        if existing_contact and not frappe.db.exists(
            "Dynamic Link",
            {
                "link_doctype": "Lead",
                "link_name": lead_name,
                "parent": existing_contact,
            },
        ):
            return {
                "status": "error",
                "message": _("A customer with this mobile number already exists."),
            }

        employee = frappe.get_doc("Employee", {"user_id": frappe.session.user})
        sales_person = frappe.get_doc("Sales Person", {"employee": employee.name})

        customer_doc = frappe.get_doc(
            {
                "doctype": "Customer",
                "customer_name": company_name,
                "customer_group": customer_group,
                "territory": territory,
                "custom_sales_person": sales_person.name,
                "lead_name": lead_name,
                "customer_type": "Company",
                "custom_start_time": custom_start_time,
                "custom_end_time": custom_end_time,
                "custom_from": custom_from,
                "custom_to": custom_to,
            }
        )

        customer_doc.insert(ignore_permissions=True)

        if lead_name:
            contact_name = frappe.db.get_value(
                "Dynamic Link",
                {
                    "link_doctype": "Lead",
                    "link_name": lead_name,
                    "parenttype": "Contact",
                },
                "parent",
            )
            address_name = frappe.db.get_value(
                "Dynamic Link",
                {
                    "link_doctype": "Lead",
                    "link_name": lead_name,
                    "parenttype": "Address",
                },
                "parent",
            )

            # Update existing contact if found
            if contact_name:
                update_contact(
                    contact_name,
                    contact_person_name=customer_name,
                    mobile_no=mobile,
                    email_id=(
                        email if email else None
                    ),  # Pass None if email is empty or not provided
                    company_name=company_name,
                )
            else:
                create_new_contact(
                    party_type="Customer",
                    party=customer_doc.name,
                    contact_person_name=customer_name,
                    mobile_no=mobile,
                    email_id=(
                        email if email else None
                    ),  # Pass None if email is empty or not provided
                    company_name=company_name,
                    is_primary_contact=1,
                )

            # Update existing address if found
            if address_name:
                update_address(
                    address_name,
                    address_line_1=address_line1,
                    address_line_2=address_line2,
                    city=city,
                    state=state,
                    pincode=postal_code,
                    country=country,
                    is_primary_address=is_primary_address,
                    is_shipping_address=is_shipping_address,
                    gstin=gstin,
                )
            else:
                create_new_address(
                    party_type="Customer",
                    party=customer_doc.name,
                    address_line_1=address_line1,
                    address_line_2=address_line2,
                    city=city,
                    state=state,
                    pincode=postal_code,
                    country=country,
                    is_primary_address=is_primary_address,
                    is_shipping_address=is_shipping_address,
                    gstin=gstin,
                )
        else:
            # If not from a Lead, create new Contact and Address
            create_new_contact(
                party_type="Customer",
                party=customer_doc.name,
                contact_person_name=customer_name,
                mobile_no=mobile,
                email_id=email,
                company_name=company_name,
            )

            create_new_address(
                party_type="Customer",
                party=customer_doc.name,
                address_line_1=address_line1,
                address_line_2=address_line2,
                city=city,
                state=state,
                pincode=postal_code,
                country=country,
                is_primary_address=is_primary_address,
                is_shipping_address=is_shipping_address,
                gstin=gstin,
            )

        # return {
        #     "status": "success",
        #     "message": _("Customer created successfully.") + (" Lead process has been successfully completed." if lead_name else ""),
        #     "customer_id": customer_doc.name,
        # }
        return {
            "status": "success",
            "message": (
                _("Lead process has been successfully completed.")
                if lead_name
                else _("Customer created successfully.")
            ),
            "customer_id": customer_doc.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Customer With Address Error")
        return {
            "status": "error",
            "message": _(
                "Failed to create customer. Please check the input data and try again."
            ),
            "error": str(e),
        }


@frappe.whitelist(allow_guest=True)
def update_customer(
    customer_id,
    customer_name,
    customer_group=None,
    mobile=None,
    email=None,
    custom_start_time=None,
    custom_end_time=None,
    custom_from=None,
    custom_to=None,
    lead_name=None,
    territory=None,
    postal_code=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    gstin=None,
    country="India",
    is_primary_address=None,
    is_shipping_address=None,
    is_primary_contact=None,
    company_name=None,
):
    try:
        customer_doc = frappe.get_doc("Customer", {"name": customer_id})

        if not customer_doc:
            return {"status": "error", "message": _("Customer does not exist")}

        if customer_group:
            customer_doc.customer_group = customer_group
        if mobile:
            customer_doc.custom_mobile = mobile
        if email:
            customer_doc.custom_email = email
        if territory:
            customer_doc.territory = territory
        if custom_start_time:
            customer_doc.custom_start_time = custom_start_time
        if custom_end_time:
            customer_doc.custom_end_time = custom_end_time
        if custom_from:
            customer_doc.custom_from = custom_from
        if custom_to:
            customer_doc.custom_to = custom_to
        if lead_name:
            customer_doc.lead_name = lead_name
        contact_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": "Customer",
                "link_name": customer_id,
                "parenttype": "Contact",
            },
            "parent",
        )
        address_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": "Customer",
                "link_name": customer_id,
                "parenttype": "Address",
            },
            "parent",
        )

        customer_doc.save(ignore_permissions=True)
        update_address(
            address_name,
            address_line_1=address_line1,
            address_line_2=address_line2,
            city=city,
            state=state,
            pincode=postal_code,
            country=country,
            is_primary_address=is_primary_address,
            is_shipping_address=is_shipping_address,
            gstin=gstin,
        )
        update_contact(
            contact_name,
            contact_person_name=customer_name,
            mobile_no=mobile,
            email_id=email,
            is_primary_contact=is_primary_contact,
            company_name=company_name,
        )

        return {"status": "success", "message": _("Customer updated successfully.")}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Customer With Address Error")
        return {
            "status": "error",
            "message": _("Failed to update customer."),
            "error": str(e),
        }


@frappe.whitelist(allow_guest=True)
def update_customer_and_address(
    customer_id,
    customer_name=None,
    customer_group=None,
    primary_address_id=None,
    shipping_address_id=None,
    new_address_type=None,
    gstin=None,
    new_postal_code=None,
    new_address_line1=None,
    new_address_line2=None,
    new_city=None,
    new_state=None,
    is_shipping_address=None,
    mobile=None,
    whatsapp_number=None,
    territory=None,
    email=None,
    secondary_address=None,
):
    if not customer_id:
        frappe.throw(_("Customer ID is required for updating"))

    try:
        # Fetch the Customer record
        customer_doc = frappe.get_doc("Customer", customer_id)

        created_shipping_address_id = None  # Initialize variable

        # Update Customer details
        if customer_name:
            customer_doc.customer_name = customer_name
        if customer_group:
            customer_doc.customer_group = customer_group
        if mobile:
            customer_doc.custom_mobile = mobile
        if whatsapp_number:
            customer_doc.custom_whatsapp_number = whatsapp_number
        if email:
            customer_doc.custom_email = email
        if territory:
            customer_doc.territory = territory

        customer_doc.save(ignore_permissions=True)

        # Update the primary address (is_shipping_address=False)
        if is_shipping_address:
            if primary_address_id:
                address_record = frappe.get_doc("Address", primary_address_id)

                if new_address_type:
                    address_record.address_type = new_address_type
                if new_address_line1:
                    address_record.address_line1 = new_address_line1
                if new_address_line2:
                    address_record.address_line2 = new_address_line2
                if new_city:
                    address_record.city = new_city
                if new_state:
                    address_record.state = new_state
                if new_postal_code:
                    address_record.pincode = new_postal_code
                if gstin:
                    address_record.gstin = gstin

                address_record.is_primary_address = True
                address_record.is_shipping_address = True
                address_record.save(ignore_permissions=True)

        else:
            if primary_address_id:
                address_record = frappe.get_doc("Address", primary_address_id)

                if new_address_type:
                    address_record.address_type = new_address_type
                if new_address_line1:
                    address_record.address_line1 = new_address_line1
                if new_address_line2:
                    address_record.address_line2 = new_address_line2
                if new_city:
                    address_record.city = new_city
                if new_state:
                    address_record.state = new_state
                if new_postal_code:
                    address_record.pincode = new_postal_code
                if gstin:
                    address_record.gstin = gstin

                address_record.is_primary_address = True
                address_record.is_shipping_address = False
                address_record.save(ignore_permissions=True)

            # Update the shipping address (is_shipping_address=True)
            if shipping_address_id:
                address_record = frappe.get_doc("Address", shipping_address_id)

                address_record.address_type = secondary_address.get("address_type")
                address_record.address_line1 = secondary_address.get("address_line1")
                address_record.address_line2 = secondary_address.get("address_line2")
                address_record.city = secondary_address.get("city")
                address_record.state = secondary_address.get("state")
                address_record.country = secondary_address.get("country")
                address_record.pincode = secondary_address.get("postal_code")
                address_record.gstin = secondary_address.get("gstin")

                address_record.is_primary_address = False
                address_record.is_shipping_address = True

                address_record.save(ignore_permissions=True)
                created_shipping_address_id = address_record.name

            elif secondary_address:
                address_record.address_type = secondary_address.get("address_type")
                address_record.address_line1 = secondary_address.get("address_line1")
                address_record.address_line2 = secondary_address.get("address_line2")
                address_record.city = secondary_address.get("city")
                address_record.state = secondary_address.get("state")
                address_record.country = secondary_address.get("country")
                address_record.pincode = secondary_address.get("postal_code")
                address_record.gstin = secondary_address.get("gstin")

                address_record.is_primary_address = False
                address_record.is_shipping_address = True

                address_record.insert(ignore_permissions=True)
                created_shipping_address_id = address_record.name

            frappe.db.commit()

        return {
            "status": "success",
            "message": _("Customer and address updated successfully"),
            "customer_id": customer_doc.name,
            "primary_address_id": primary_address_id if primary_address_id else None,
            "shipping_address_id": (
                created_shipping_address_id
                if not shipping_address_id
                else shipping_address_id
            ),
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Customer and Address Error")
        return {
            "status": "error",
            "message": _(
                "Failed to update customer or address. Please check the input data and try again."
            ),
            "error": str(e),  # Optional: Include error details for debugging
        }
