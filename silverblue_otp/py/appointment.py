import frappe


@frappe.whitelist(allow_guest=True)
def create_appointment(
    scheduled_time=None,
    custom_scheduled_to_time=None,
    custom_appointmentwith=None,
    custom_search_by_contact=None,
    customer_details=None,
    customer_name=None,
    custom_last_name=None,
    custom_gender=None,
    customer_phone_number=None,
    customer_email=None,
    custom_attendees=None,
    custom_attendees_list=None, 
    custom_rfid_no=None,
    workflow_state=None,
):
    try:
        # Create new Appointment doc
        appointment = frappe.new_doc("Appointment")

        # Assign basic fields
        appointment.scheduled_time = scheduled_time
        appointment.custom_scheduled_to_time = custom_scheduled_to_time
        appointment.custom_appointmentwith = custom_appointmentwith
        appointment.workflow_state = workflow_state
        appointment.custom_search_by_contact = custom_search_by_contact
        appointment.customer_details = customer_details
        appointment.customer_name = customer_name
        appointment.custom_last_name = custom_last_name
        appointment.custom_gender = custom_gender
        appointment.customer_phone_number = customer_phone_number
        appointment.customer_email = customer_email
        appointment.custom_attendees = custom_attendees
        appointment.custom_rfid_no = custom_rfid_no
       

        # Add rows to the custom_attendees_list child table
        attendees_data = frappe.parse_json(custom_attendees_list) if custom_attendees_list else []
        for attendee in attendees_data:
            appointment.append(
                "custom_attendees_list",
                {
                    "search_by_contact": attendee.get("search_by_contact"),
                    "first_name": attendee.get("first_name"),
                    "phone_number": attendee.get("phone_number"),
                    "last_name": attendee.get("last_name"),
                    "email": attendee.get("email"),
                    "gender": attendee.get("gender")
                }
            )

        # Save the document
        appointment.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Appointment created successfully",
            "appointment_name": appointment.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Appointment Error")
        return {"status": "error", "message": str(e)}




@frappe.whitelist(allow_guest=True)
def update_appointment(
    appointment_id,
    scheduled_time=None,
    custom_scheduled_to_time=None,
    custom_appointmentwith=None,
    custom_search_by_contact=None,
    customer_details=None,
    customer_name=None,
    custom_last_name=None,
    custom_gender=None,
    customer_phone_number=None,
    customer_email=None,
    custom_attendees=None,
    custom_attendees_list=None,
    custom_rfid_no=None,
    workflow_state=None,
):
    try:
        if not appointment_id:
            return {"status": "error", "message": "Appointment Id is required for update."}

        if not frappe.db.exists("Appointment", appointment_id):
            return {"status": "error", "message": f"Appointment '{appointment_id}' not found."}

        appointment = frappe.get_doc("Appointment", appointment_id)

        # Update main fields if provided
        appointment.scheduled_time = scheduled_time if scheduled_time else appointment.scheduled_time
        appointment.custom_scheduled_to_time = custom_scheduled_to_time if custom_scheduled_to_time else appointment.custom_scheduled_to_time
        appointment.custom_appointmentwith = custom_appointmentwith if custom_appointmentwith else appointment.custom_appointmentwith
        appointment.workflow_state = workflow_state if workflow_state else appointment.workflow_state
        appointment.custom_search_by_contact = custom_search_by_contact if custom_search_by_contact else appointment.custom_search_by_contact
        appointment.customer_details = customer_details if customer_details else appointment.customer_details
        appointment.customer_name = customer_name   if customer_name else appointment.customer_name
        appointment.custom_last_name = custom_last_name if custom_last_name else appointment.custom_last_name
        appointment.custom_gender = custom_gender if custom_gender else appointment.custom_gender
        appointment.customer_phone_number = customer_phone_number if customer_phone_number else appointment.customer_phone_number
        appointment.customer_email = customer_email if customer_email else appointment.customer_email
        appointment.custom_attendees = custom_attendees if custom_attendees else appointment.custom_attendees
        appointment.custom_rfid_no = custom_rfid_no if custom_rfid_no else appointment.custom_rfid_no

        # Clear and update the child table
        appointment.set("custom_attendees_list", [])

        attendees_data = frappe.parse_json(custom_attendees_list) if custom_attendees_list else []
        for attendee in attendees_data:
            appointment.append(
                "custom_attendees_list",
                {
                    "search_by_contact": attendee.get("search_by_contact"),
                    "first_name": attendee.get("first_name"),
                    "phone_number": attendee.get("phone_number"),
                    "last_name": attendee.get("last_name"),
                    "email": attendee.get("email"),
                    "gender": attendee.get("gender")
                }
            )

        # Save updated document
        appointment.save(ignore_permissions=True)
        frappe.db.commit()

        workflow_messages = {
            "Scheduled": "Appointment has been scheduled",
            "Approval Pending": "Appointment is in approval pending",
            "Cancelled": "Appointment has been cancelled",
            "Approved": "Appointment approved successfully",
            "Rejected": "Appointment has been rejected",
            "Visitor Checkin": "Visitor has checked in",
            "Visitor Checkout": "Visitor has checked out",
            "Closed": "Appointment has been closed"
        }

        message = workflow_messages.get(workflow_state, "Appointment updated successfully")

        return {"status": "success", "message": message}
     
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Appointment Error")
        return {"status": "error", "message": str(e)}




@frappe.whitelist(allow_guest=True)
def get_appointments(appointment_id=None , limit=None , workflow_state=None , employee_name=None , custom_user=None):
    try:
        filters = {}
        if appointment_id:
            filters["name"] = appointment_id

        if workflow_state:
            filters["workflow_state"] = workflow_state

        if employee_name:
            filters["custom_appointmentwith"] = employee_name
        if custom_user:
            filters["custom_user"] = custom_user

        # Fetch appointment list
        appointments = frappe.get_all(
            "Appointment",
            filters=filters,
            fields=[
                "name", "scheduled_time", "customer_name", "customer_phone_number",
                "workflow_state", "creation", "modified"
            ],
            limit=limit,
            order_by="creation DESC"  # newest first
        )

        results = []

        for appt in appointments:
            doc = frappe.get_doc("Appointment", appt.name)
            appointment_user = frappe.get_value("Employee Appointment", doc.custom_appointmentwith, "user_name")
            results.append({
                "name": doc.name,
                "scheduled_time": doc.scheduled_time,
                "custom_scheduled_to_time": doc.custom_scheduled_to_time,
                "custom_appointmentwith": doc.custom_appointmentwith,
                "appointment_user": appointment_user,
                "custom_search_by_contact": doc.custom_search_by_contact,
                "customer_details": doc.customer_details,
                "customer_name": doc.customer_name,
                "custom_last_name": doc.custom_last_name,
                "custom_gender": doc.custom_gender,
                "customer_phone_number": doc.customer_phone_number,
                "customer_email": doc.customer_email,
                "custom_attendees": doc.custom_attendees,
                "workflow_state": doc.workflow_state,
                "custom_rfid_no": doc.custom_rfid_no,
                "custom_visitor_checkin": doc.custom_visitor_checkin,
                "custom_visitor_checkout": doc.custom_visitor_checkout,
                "custom_user": doc.custom_user,
                "custom_attendees_list": [
                    {
                        "search_by_contact": attendee.search_by_contact,
                        "first_name": attendee.first_name,
                        "last_name": attendee.last_name,
                        "phone_number": attendee.phone_number,
                        "email": attendee.email,
                        "gender": attendee.gender
                    } for attendee in doc.custom_attendees_list
                ],
                "created_on": doc.creation,
                "last_modified": doc.modified,
            })

        return {
            "status": "success",
            "appointments": results,
            "total": len(results)
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Appointments Error")
        return {"status": "error", "message": str(e)}
    


@frappe.whitelist(allow_guest=True)
def get_appointment_employee_data():
    Appointment_data = frappe.get_all(
        "Employee Appointment",
        fields=["name", "user_name", "from_time", "to_time", "user_id"],
    )
    return Appointment_data


@frappe.whitelist(allow_guest=True)
def get_appointments_count(custom_user=None, from_date=None, to_date=None):
    try:
        state_mapping = {
            "Scheduled": "Scheduled",
            "Approval Pending": "ApprovalPending",
            "Cancelled": "Cancelled",
            "Approved": "Approved",
            "Rejected": "Rejected",
            "Visitor Checkin": "VisitorCheckin",
            "Visitor Checkout": "VisitorCheckout",
            "Closed": "Closed"
        }

        counts = {frontend_key: 0 for frontend_key in state_mapping.values()}

        filters = {}
        if custom_user:
            filters["custom_user"] = custom_user

        if from_date:
            from_datetime = f"{from_date} 00:00:00"
            filters["scheduled_time"] = (">=", from_datetime)

        if to_date:
            to_datetime = f"{to_date} 23:59:59"
            filters["custom_scheduled_to_time"] = ("<=", to_datetime)

        data = frappe.get_all(
            "Appointment",
            fields=["workflow_state", "count(*) as total"],
            filters=filters,
            group_by="workflow_state"
        )

        for row in data:
            db_state = row.workflow_state
            if db_state in state_mapping:
                frontend_key = state_mapping[db_state]
                counts[frontend_key] = row.total

        return {
            "status": "success",
            "counts": counts,
            "total": sum(counts.values())
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Appointments Count Error")
        return {"status": "error", "message": str(e)}

