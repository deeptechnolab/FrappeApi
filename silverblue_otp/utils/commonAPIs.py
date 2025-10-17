import frappe
from frappe.utils.file_manager import save_file
from frappe.utils import getdate
from datetime import date, timedelta, datetime
import calendar
from bs4 import BeautifulSoup
import frappe.utils
from frappe import request
from frappe.utils.file_manager import save_file
from silverblue_otp.py.imageUpload import lead_files
from collections import defaultdict
import datetime
from frappe.utils import cint

from silverblue_otp.py.imageUpload import upload_file_to_bucket


@frappe.whitelist()
def logged_in_sales_person_details(sales_person_id):
    if sales_person_id == "Administrator":
        return {
            "sales_person": "Sales Team",
            "designation": "Administrator",
        }
    else:
        employee = frappe.get_list(
            "Employee",
            filters={"user_id": sales_person_id},
            fields=["name", "company"],
        )
        sales_person = frappe.get_list(
            "Sales Person",
            filters={"employee": employee[0]["name"]},
            fields=["*"],
        )
        return {
            "sales_person": sales_person[0].get("name") if sales_person else None,
            "sales_person_name": (
                sales_person[0].get("sales_person_name") if sales_person else None
            ),
            "designation": (
                sales_person[0].get("custom_employee_designation")
                if sales_person
                else None
            ),
            "company": employee[0].get("company"),
        }


@frappe.whitelist()
def logged_in_user_details(user_id):
    if user_id == "Administrator":
        return {"employee": None}
    else:
        employee = frappe.get_list(
            "Employee",
            filters={"user_id": user_id},
            fields=["name", "user_id"],
        )
        return {
            "employee": employee[0].get("name"),
            "employee_email": employee[0].get("user_id"),
        }


# Fetching Industry Type
@frappe.whitelist()
def fetch_customer_groups_for_lead(user_id):
    if user_id == "Administrator":
        return []
    designation = logged_in_sales_person_details(user_id)
    if not designation:
        return {
            "message": "No designation allotted!",
        }
    customer_groups = frappe.get_list(
        "Customer Group",
        filters={"custom_is_lead_group": True},
        fields=["name"],
    )
    matching_groups = []
    for group in customer_groups:
        particular_record = frappe.get_doc("Customer Group", group.get("name"))
        if particular_record.get("custom_sales_person_designation"):
            designations = [
                d.get("designation")
                for d in particular_record.get("custom_sales_person_designation")
            ]
            if designation.get("designation") in designations:
                matching_groups.append({"name": group.get("name")})
    return matching_groups


# Fetching Industry Type
@frappe.whitelist(allow_guest=True)
def fetch_industry_type():
    return frappe.get_list(
        "Industry Type",
        fields=[
            "name",
        ],
    )


# Fetching Gender
@frappe.whitelist(allow_guest=True)
def fetch_genders():
    return frappe.get_list(
        "Gender",
        fields=[
            "name",
        ],
    )


# Fetching the Lead Group KYC Documents
@frappe.whitelist(allow_guest=True)
def fetch_lead_group_kyc_documents(LeadGroup=None):
    if not LeadGroup:
        return "Kindly Select The Lead Group"
    else:
        filtered_documents = []
        lead_group_record = frappe.get_doc("Customer Group", LeadGroup)
        for documents in lead_group_record.get("custom_document_checklist"):
            if documents.get("is_mandatory") == 1:
                filtered_documents.append(documents.required_documents)
        return filtered_documents


# Fetching All the Countries
@frappe.whitelist(allow_guest=True)
def fetch_countries():
    countries = frappe.get_list(
        "Country",
        fields=["name"],
    )
    if not any(country["name"] == "India" for country in countries):
        countries.append({"name": "India"})
    return countries


# Fetching All the States
@frappe.whitelist(allow_guest=True)
def fetch_states(Country):
    return frappe.get_list(
        "States",
        filters={
            "country": Country,
        },
        fields=[
            "country",
            "state_name",
        ],
    )


# Fetching All the Cities
@frappe.whitelist(allow_guest=True)
def fetch_cities(State):
    final_records = []
    fetching_city_records = frappe.get_list(
        "Districts",
        fields=[
            "country",
            "state_zone",
            "district_name",
        ],
    )
    for data in fetching_city_records:
        state_zone = frappe.get_doc("State Zone", data.get("state_zone")).get("state")
        state_record = frappe.get_doc("States", state_zone).get("state_name")
        if state_record == State:
            final_records.append(
                {
                    "country": data["country"],
                    "state": state_record,
                    "city": data["district_name"],
                }
            )
    return final_records


# Fetching Lead Source
@frappe.whitelist(allow_guest=True)
def fetch_lead_source():
    return frappe.get_list(
        "Lead Source",
        fields=[
            "name",
        ],
    )


@frappe.whitelist(allow_guest=True)
def create_new_address(
    party_type,
    party,
    address_line_1,
    address_line_2,
    city,
    state,
    pincode,
    country,
    custom_latitude=None,
    custom_longitude=None,
    is_primary_address=None,
    is_shipping_address=None,
    gstin=None,
    address_type=None,
):
    """
    Create a new Address record if no meeting_address is provided.
    """
    if not party_type or not party:
        frappe.throw("Party Type and Party are required to create an address.")
    new_address = frappe.new_doc("Address")
    new_address.address_type = address_type
    new_address.address_title = f"{party}"
    new_address.address_line1 = address_line_1
    new_address.address_line2 = address_line_2
    new_address.custom_longitude = custom_longitude
    new_address.custom_latitude = custom_latitude
    new_address.city = city
    new_address.state = state
    new_address.pincode = pincode
    new_address.country = country
    new_address.is_primary_address = is_primary_address
    new_address.is_shipping_address = is_shipping_address
    new_address.gstin = gstin

    new_address.append("links", {"link_doctype": party_type, "link_name": party})

    new_address.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": "Address Created successfully",
        "address": new_address.name,
    }


@frappe.whitelist(allow_guest=True)
def update_address(
    address_name,
    address_line_1=None,
    address_line_2=None,
    custom_longitude=None,
    custom_latitude=None,
    city=None,
    state=None,
    pincode=None,
    country=None,
    is_primary_address=None,
    is_shipping_address=None,
    gstin=None,
):
    """
    Update an existing Address record.
    """
    if not address_name:
        frappe.throw("Address Name is required to update the address.")

    address = frappe.get_doc("Address", address_name)

    # Update only provided fields
    if address_line_1 is not None:
        address.address_line1 = address_line_1
    if address_line_2 is not None:
        address.address_line2 = address_line_2
    if city is not None:
        address.city = city
    if state is not None:
        address.state = state
    if pincode is not None:
        address.pincode = pincode
    if country is not None:
        address.country = country
    if is_primary_address is not None:
        address.is_primary_address = is_primary_address
    if is_shipping_address is not None:
        address.is_shipping_address = is_shipping_address
    if gstin is not None:
        address.gstin = gstin
    if custom_longitude is not None:
        address.custom_longitude = custom_longitude
    if custom_longitude is not None:
        address.custom_longitude = custom_longitude

    address.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": "Address updated successfully",
        "address": address.name,
    }


@frappe.whitelist(allow_guest=True)
def create_new_contact(
    party_type,
    party,
    contact_person_name,
    mobile_no,
    whatsapp_number=None,
    email_id=None,
    company_name=None,
    is_primary_contact=1,
):
    """
    Create a new Contact record linked to a Party (like Customer or Supplier).
    """

    if not party_type or not party:
        frappe.throw("Party Type and Party are required to create a contact.")

    if not contact_person_name or not mobile_no:
        frappe.throw("Contact person name and mobile number are required.")

    # Create the Contact document
    new_contact = frappe.new_doc("Contact")
    new_contact.first_name = contact_person_name.strip()
    new_contact.company_name = company_name
    new_contact.is_primary_contact = cint(is_primary_contact)

    # Add primary email if provided
    if email_id:
        new_contact.append("email_ids", {"email_id": email_id.strip(), "is_primary": 1})

    # Add mobile number
    if mobile_no:
        new_contact.append(
            "phone_nos", {"phone": mobile_no.strip(), "is_primary_mobile_no": 1}
        )

    # Add whatsapp number
    if whatsapp_number:
        new_contact.append(
            "phone_nos", {"phone": whatsapp_number.strip(), "is_primary_phone": 1}
        )

    new_contact.append("links", {"link_doctype": party_type, "link_name": party})

    new_contact.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": "Contact created successfully.",
        "contact": new_contact.name,
    }


@frappe.whitelist(allow_guest=True)
def update_contact(
    contact_name,
    contact_person_name=None,
    mobile_no=None,
    email_id=None,
    is_primary_contact=None,
    whatsapp_number=None,
    company_name=None,
):
    if not contact_name:
        frappe.throw("Contact Name is required to update the contact.")

    contact = frappe.get_doc("Contact", contact_name)

    # Basic fields
    if contact_person_name:
        contact.first_name = contact_person_name.strip()

    if company_name:
        contact.company_name = company_name.strip()

    if is_primary_contact is not None:
        from frappe.utils import cint

        contact.is_primary_contact = cint(is_primary_contact)

    # ✅ Update email
    if email_id:
        email_id = email_id.strip()
        if contact.email_ids:
            contact.email_ids[0].email_id = email_id
        else:
            contact.append("email_ids", {"email_id": email_id, "is_primary": 1})

    # ✅ Update mobile_no if provided
    if mobile_no:
        updated = False
        for phone in contact.phone_nos:
            if phone.is_primary_mobile_no:
                phone.phone = mobile_no.strip()
                updated = True
                break
        if not updated:
            contact.append(
                "phone_nos", {"phone": mobile_no.strip(), "is_primary_mobile_no": 1}
            )

    # ✅ Update WhatsApp number if provided
    if whatsapp_number:
        updated = False
        for phone in contact.phone_nos:
            if phone.is_primary_phone:
                phone.phone = whatsapp_number.strip()
                updated = True
                break
        if not updated:
            contact.append(
                "phone_nos", {"phone": whatsapp_number.strip(), "is_primary_phone": 1}
            )

    # Save
    contact.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": "Contact updated successfully",
        "contact": contact.name,
    }


# Date Creation Filter
def get_creation_date_filter(period=None, start_date=None, end_date=None):
    """Returns posting_date filter in frappe query format."""
    if period == "yesterday":
        return ["timespan", "yesterday"]
    elif period == "this_week":
        return ["timespan", "this week"]
    elif period == "this_month":
        return ["timespan", "this month"]
    elif period == "last_week":
        return ["timespan", "last week"]
    elif period == "last_month":
        return ["timespan", "last month"]
    elif period == "custom":
        return ["between", (getdate(start_date), getdate(end_date))]
    else:
        return ["timespan", "today"]


# Get Date Ranges
def get_date_range(period=None, startDate=None, endDate=None):
    today = date.today()

    if startDate and endDate:
        return startDate, endDate

    if period == "Today":
        return today, today

    elif period == "This Week":
        start_of_week = today - timedelta(days=today.weekday())  # Monday
        end_of_week = start_of_week + timedelta(days=6)  # Sunday
        return start_of_week, end_of_week

    elif period == "This Month":
        start_of_month = today.replace(day=1)
        last_day = calendar.monthrange(today.year, today.month)[1]
        end_of_month = today.replace(day=last_day)
        return start_of_month, end_of_month

    elif period == "This Year":
        start_of_year = today.replace(month=1, day=1)
        end_of_year = today.replace(month=12, day=31)
        return start_of_year, end_of_year

    else:
        return startDate, endDate

    return None, None


# Get working days between two dates
def getWorkingDays(
    start_date, end_date, include_sundays, include_holidays, holiday_list
):
    if isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
    if isinstance(end_date, str):
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
    working_days = (end_date - start_date).days + 1
    HolidayListRecord = frappe.get_doc("Holiday List", holiday_list).get("holidays")
    if include_sundays and include_holidays:
        pass
    elif not include_holidays and include_sundays:
        for dates in HolidayListRecord:
            holiday_date = dates.get("holiday_date")
            if start_date <= holiday_date <= end_date and dates.get("weekly_off") == 0:
                working_days -= 1
    elif include_holidays and not include_sundays:
        for dates in HolidayListRecord:
            holiday_date = dates.get("holiday_date")
            if start_date <= holiday_date <= end_date and dates.get("weekly_off") == 1:
                working_days -= 1
    else:
        for dates in HolidayListRecord:
            holiday_date = dates.get("holiday_date")
            if start_date <= holiday_date <= end_date:
                working_days -= 1
    print(working_days)
    return working_days


# Creating a Event
@frappe.whitelist(allow_guest=True)
def create_event(
    reference_docname=None,
    reference_doctype=None,
    EventSubject=None,
    EventStartsOn=None,
    EventDescription=None,
    EventOwner=frappe.session.user,
):
    try:
        if not EventSubject:
            return {"status": "error", "message": "Subject is required!"}
        if not EventStartsOn:
            return {"status": "error", "message": "Starts On is required!"}

        event_doc = frappe.new_doc("Event")
        event_doc.subject = EventSubject
        event_doc.starts_on = EventStartsOn
        event_doc.event_type = "Public"
        event_doc.owner = EventOwner
        event_doc.description = EventDescription

        event_doc.append(
            "event_participants",
            {
                "reference_doctype": reference_doctype,
                "reference_docname": reference_docname,
            },
        )

        event_doc.insert()
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Event created successfully.",
            "Record": event_doc.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Event Error")
        return {
            "status": "error",
            "message": "Failed to create event. Please check the input data and try again.",
            "error": str(e),
        }


@frappe.whitelist(allow_guest=True)
def update_event(
    eventId,
    new_status=None,
    new_description=None,
    new_subject=None,
    starts_on=None,
    custom_is_visited=None,
):
    if not eventId:
        return {"status": "error", "message": "Missing required parameters."}

    event = frappe.get_doc("Event", eventId)

    # ✅ Update Event fields
    event.description = new_description if new_description else event.description
    event.subject = new_subject if new_subject else event.subject
    event.status = new_status if new_status else event.status
    event.ends_on = frappe.utils.now_datetime()
    event.starts_on = starts_on if starts_on else event.starts_on
    event.custom_is_visited = (
        custom_is_visited if custom_is_visited else event.custom_is_visited
    )
    event.save(ignore_permissions=True)
    # current date and time

    file_uploaded = False
    file_url = None

    # ✅ Check and upload file
    uploaded_file = frappe.request.files.get("file")
    if uploaded_file:
        try:
            upload_response = upload_file_to_bucket()  # your custom function
            file_url = upload_response.get("file_url")
            filename = upload_response.get("filename")

            # ✅ Attach file to Event
            frappe.enqueue(
                "silverblue_otp.py.imageoptimization.create_file_record",
                file_name=filename,
                file_url=file_url,
                attached_to_doctype="Event",
                attached_to_name=event.name,
                attached_to_field=None,
            )
            file_uploaded = True
        except Exception as file_error:
            return {
                "status": "error",
                "message": f"Failed to upload file: {str(file_error)}",
            }

    frappe.db.commit()

    return {
        "status": "success",
        "message": "Event updated successfully."
        + (" File uploaded." if file_uploaded else ""),
        "event": event.name,
        "file_url": file_url if file_uploaded else None,
        "custom_route_log": event.custom_route_log if event.custom_route_log else None,
        "date": event.starts_on if event.starts_on else None,
        "ends_on": event.ends_on if event.ends_on else None,
        "custom_is_visited": event.custom_is_visited if event.custom_is_visited else 0,
    }


# Fetching the Tasks Related to Lead with filter
@frappe.whitelist(allow_guest=True)
def get_todo_tasks(
    reference_doctype=None, reference_docname=None, TaskStatus=None, TaskPriority=None
):
    filters = {
        "reference_type": reference_doctype,
        "reference_name": reference_docname,
    }
    if TaskStatus:
        filters["status"] = TaskStatus
    if TaskPriority:
        filters["priority"] = TaskPriority
    lead_tasks = frappe.get_list(
        "ToDo",
        filters=filters,
        fields=[
            "status",
            "priority",
            "reference_name",
            "date",
            "allocated_to",
            "description",
        ],
    )
    for task in lead_tasks:
        if task.get("description"):
            soup = BeautifulSoup(task["description"], "html.parser")
            task["description"] = soup.get_text()
    return lead_tasks


# Creating a Task
@frappe.whitelist(allow_guest=True)
def create_todo_task(
    reference_docname=None,
    reference_doctype=None,
    TaskPriority="Medium",
    TaskStatus="Open",
    TaskDueDate=None,
    TaskDescription=None,
):
    try:
        task_doc = frappe.new_doc("ToDo")
        task_doc.reference_type = reference_doctype
        task_doc.reference_name = reference_docname
        task_doc.priority = TaskPriority
        task_doc.date = TaskDueDate
        task_doc.status = TaskStatus
        task_doc.allocated_to = frappe.session.user
        task_doc.description = TaskDescription

        task_doc.insert()
        frappe.db.commit()

        return {
            "status": "success",
            "message": "To Do created successfully.",
            "Record": task_doc.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Task Error")
        return {
            "status": "error",
            "message": "Failed to create to do. Please check the input data and try again.",
            "error": str(e),
        }


# Updating Task
@frappe.whitelist(allow_guest=True)
def update_todo_task(
    taskId, TaskPriority=None, TaskStatus=None, TaskDueDate=None, TaskDescription=None
):
    try:
        if not taskId:
            return {"status": "error", "message": "Missing required parameters."}

        task_record = frappe.get_doc("ToDo", taskId)
        task_record.priority = TaskPriority if TaskPriority else task_record.priority
        task_record.status = TaskStatus if TaskStatus else task_record.status
        task_record.date = TaskDueDate if TaskDueDate else task_record.date
        task_record.description = (
            TaskDescription if TaskDescription else task_record.description
        )

        task_record.save()
        frappe.db.commit()

        return {
            "status": "success",
            "message": "To do updated successfully.",
            "Record": task_record.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Task Error")
        return {
            "status": "error",
            "message": "Failed to update to do. Please try again.",
            "error": str(e),
        }


@frappe.whitelist(allow_guest=True)
def get_sales_stage_data():
    try:
        data = frappe.get_all("Sales Stage", fields=["name"])
        return {"status": "success", "data": data}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_doctype_data_error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def get_opportunity_type_data():
    try:
        data = frappe.get_all("Opportunity Type", fields=["name"])
        return {"status": "success", "data": data}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_opportunity_types_error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def get_market_segment_data():
    try:
        data = frappe.get_all("Market Segment", fields=["name"])
        return {"status": "success", "data": data}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_market_segment_error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def get_territory_data():
    try:
        data = frappe.get_all("Territory", fields=["name", "territory_name"])
        return {"status": "success", "data": data}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_territory_error")
        return {"status": "error", "message": str(e)}



# helper functions
from frappe.utils import getdate, nowdate, add_days, add_months, now_datetime
from datetime import datetime, timedelta
def get_creation_date_filters(period=None, start_date=None, end_date=None):
    """Returns tuple (start_date, end_date) as date strings."""
    today = getdate(nowdate())
    
    if period == "yesterday":
        return (today - timedelta(days=1), today - timedelta(days=1))
    elif period == "this_week":
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
        return (start, end)
    elif period == "last_week":
        end = today - timedelta(days=today.weekday() + 1)
        start = end - timedelta(days=6)
        return (start, end)
    elif period == "this_month":
        start = today.replace(day=1)
        next_month = add_months(start, 1)
        end = next_month - timedelta(days=1)
        return (start, end)
    elif period == "last_month":
        start = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
        end = start.replace(day=1) + timedelta(days=(getdate(add_months(start, 1)) - start).days - 1)
        return (start, end)
    elif period == "custom" and start_date and end_date:
        return (getdate(start_date), getdate(end_date))
    else:
        # Default to today
        return (today, today)