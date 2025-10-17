import frappe, json
from bs4 import BeautifulSoup
import ast
import frappe.utils
from frappe import request
from frappe.utils.file_manager import save_file
from collections import defaultdict
import datetime
from silverblue_otp.utils.commonAPIs import get_creation_date_filter
from silverblue_otp.py.imageUpload import upload_file_to_bucket


@frappe.whitelist(allow_guest=True)
def sales_person_lead_details(
    salesPersonEmailId=None,
    lead_id=None,
    lead_status=None,
    lead_response=None,
    industry=None,
    mobile_no=None,
    phone=None,
    lead_group=None,
    limit=None,
    lead_pincode=None,
    email_id=None,
    company_name=None,
    start_date=None,
    end_date=None,
    full_name=None,
    SalesPersonName=None,
    search_sales_person_email=None,
    isTeam="Self",
):
    
    # return lead_id
    final_records = []
    lead_counts = {}

    filters = {}
    if lead_status:
        filters["status"] = lead_status
    if lead_id:
        if isinstance(lead_id, str):
            try:
                # Try to convert string like "['A', 'B']" into list
                parsed = ast.literal_eval(lead_id)
                if isinstance(parsed, list):
                    lead_id = parsed
            except Exception:
                pass  # keep as string if not parsable

        if isinstance(lead_id, list):
            filters["name"] = ["in", lead_id]
        else:
            filters["name"] = lead_id

    if lead_response:
        filters["custom_lead_response"] = lead_response
    if industry:
        filters["industry"] = industry
    if mobile_no:
        filters["mobile_no"] = ["like", f"%{mobile_no}%"]
    if phone:
        filters["phone"] = phone
    if lead_group:
        filters["custom_lead_group"] = lead_group
    if email_id:
        filters["email_id"] = email_id
    if company_name:
        filters["company_name"] = ["like", f"%{company_name}%"]
    if limit:
        limit = int(limit)
    if lead_pincode:
        filters["custom_pincode"] = ["like", f"%{lead_pincode}%"]
    if start_date and end_date:
        filters["creation"] = ("between", [start_date, end_date])
    if full_name:
        filters["lead_name"] = ["like", f"%{full_name}%"]
    if isTeam == "Self":
        filters["lead_owner"] = ["=", salesPersonEmailId]

    elif isTeam == "Team":
        filters["lead_owner"] = ["!=", salesPersonEmailId]
        if search_sales_person_email:
            try:
                sales_person_list = (
                    json.loads(search_sales_person_email)
                    if isinstance(search_sales_person_email, str)
                    else search_sales_person_email
                )
            except Exception:
                sales_person_list = []
            for sp in sales_person_list:
                employee_name = frappe.db.get_value(
                    "Sales Person", sp, "custom_employee_full_name"
                )
                count = frappe.db.count("Lead", {"custom_sales_person": sp})
                lead_counts[employee_name] = count
            filters["custom_sales_person"] = ["in", sales_person_list]

    if SalesPersonName:
        filters["custom_sales_person"] = ["=", SalesPersonName]

    all_lead_records = frappe.get_list(
        "Lead",
        filters=filters,
        fields=["name"],
        limit=limit,
    )

    for data in all_lead_records:
        lead_doc = frappe.get_doc("Lead", data.get("name"))

        event_count = frappe.db.count(
            "Event Participants", {"reference_docname": data.get("name")}
        )

        address = frappe.get_all(
            "Address",
            filters={"link_doctype": "Lead", "link_name": lead_doc.get("name")},
            fields=[
                "name",
                "address_type",
                "address_line1",
                "address_line2",
                "city",
                "state",
                "pincode",
                "country",
                "is_primary_address",
                "is_shipping_address",
            ],
        )

        contact = frappe.get_all(
            "Contact",
            filters={"link_doctype": "Lead", "link_name": lead_doc.get("name")},
            fields=[
                "name",
                "full_name",
                "company_name",
                "email_id",
                "mobile_no",
                "phone",
                "is_primary_contact",
            ],
        )

        assigned_territories = frappe.db.get_all(
            "Territory",
            filters={"name": lead_doc.get("territory")},
            fields=["name", "territory_name"],
        )

        lead_details = {
            "lead_name": lead_doc.get("name"),
            "creation": lead_doc.get("creation"),
            "first_name": lead_doc.get("first_name"),
            "lead_source": lead_doc.get("source"),
            "sales_person_email": lead_doc.get("lead_owner"),
            "sales_person": lead_doc.get("custom_sales_person"),
            "lead_response": lead_doc.get("custom_lead_response"),
            "lead_group": lead_doc.get("custom_lead_group"),
            "lead_status": lead_doc.get("status"),
            "request_type": lead_doc.get("request_type"),
            "mobile_no": lead_doc.get("mobile_no"),
            "industry": lead_doc.get("industry"),
            "company_name": lead_doc.get("company_name"),
            "qualification_status": lead_doc.get("qualification_status"),
            "lead_pincode": lead_doc.get("custom_pincode"),
            "lead_email": lead_doc.get("email_id"),
            "whatsapp_no": lead_doc.get("whatsapp_no"),
            "shopstarttime": lead_doc.get("custom_start_time"),
            "shopendtime": lead_doc.get("custom_end_time"),
            "deliveryfrom": lead_doc.get("custom_from"),
            "deliveryto": lead_doc.get("custom_to"),
            "event_count": event_count if event_count > 0 else 0,
            "documents": [],
            "attachments": [],
            "latitude": lead_doc.get("custom_latitude", 0),
            "longitude": lead_doc.get("custom_longitude", 0),
            "custom_owner_photo": lead_doc.get("custom_owner_photo"),
            "custom_shop_outside_photo": lead_doc.get("custom_shop_outside_photo"),
            "custom_shop_inside_photo": lead_doc.get("custom_shop_inside_photo"),
            "address": address,
            "contact": contact,
            "territory": assigned_territories,
            "customer_name": frappe.db.get_value(
                "Customer", {"lead_name": lead_doc.get("name")}, "name"
            ),
        }

        for document in lead_doc.get("custom_document_checklist") or []:
            lead_details["documents"].append(
                {
                    "document_name": document.get("document_name"),
                    "uploaded_document": document.get("upload_document"),
                }
            )

        final_records.append(lead_details)
    return {
        "leadCount": [{"sales_person": k, "count": v} for k, v in lead_counts.items()],
        "lead_details": final_records,
    }


@frappe.whitelist(allow_guest=True)
def all_records_count(salesPersonEmailId):
    return len(sales_person_lead_details(salesPersonEmailId))


@frappe.whitelist(allow_guest=True)
def sales_person_lead_details_today(salesPersonEmailId):
    sales_person_name = frappe.call(
        "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
        sales_person_id=salesPersonEmailId,
    ).get("sales_person")
    today = frappe.utils.nowdate()
    start_of_day = f"{today} 00:00:00"
    end_of_day = f"{today} 23:59:59"
    all_lead_records_today = frappe.get_list(
        "Lead",
        filters={
            "custom_sales_person": sales_person_name,
            "creation": ("between", [start_of_day, end_of_day]),
        },
        fields=[
            "name",
        ],
        limit=None,
    )
    return len(all_lead_records_today)


@frappe.whitelist(allow_guest=True)
def create_new_lead_record(
    SalesPersonEmailID,
    FirstName=None,
    Lead_Source=None,
    Lead_Response=None,
    Lead_Group=None,
    Lead_Type=None,
    Request_Type=None,
    CompanyName=None,
    Industry=None,
    LeadEmailId=None,
    LeadStatus="Lead",
    LeadMobileNo=None,
    WhatsAppNumber=None,
    LeadPincode=None,
    ShopStartTime=None,
    ShopEndTime=None,
    DeliveryFromTime=None,
    DeliveryEndTime=None,
    Latitude=None,
    Longitude=None,
    address_type=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    country=None,
):
    if not SalesPersonEmailID:
        return {"status": False, "message": "Sales Person Email Id is Mandatory!"}
    if not FirstName:
        return {"status": False, "message": "First Name is Mandatory!"}
    if LeadMobileNo:
        existing_lead = frappe.db.get_value("Lead", {"mobile_no": LeadMobileNo}, "name")
        if existing_lead:
            return {
                "status": False,
                "message": f"This mobile number ({LeadMobileNo}) is already associated with lead ID {existing_lead}.",
            }

    # Enqueue the task to create the lead in background
    frappe.enqueue(
        "silverblue_otp.py.leadApi.create_lead_record_task",
        SalesPersonEmailID=SalesPersonEmailID,
        FirstName=FirstName,
        Lead_Source=Lead_Source,
        Lead_Response=Lead_Response,
        Lead_Group=Lead_Group,
        Lead_Type=Lead_Type,
        Request_Type=Request_Type,
        CompanyName=CompanyName,
        Industry=Industry,
        LeadEmailId=LeadEmailId,
        LeadStatus=LeadStatus,
        LeadMobileNo=LeadMobileNo,
        WhatsAppNumber=WhatsAppNumber,
        LeadPincode=LeadPincode,
        ShopStartTime=ShopStartTime,
        ShopEndTime=ShopEndTime,
        DeliveryFromTime=DeliveryFromTime,
        DeliveryEndTime=DeliveryEndTime,
        Latitude=Latitude,
        Longitude=Longitude,
        address_type=address_type,
        address_line1=address_line1,
        address_line2=address_line2,
        city=city,
        state=state,
        country=country,
    )

    return {"status": True, "message": "Lead creation process started!"}


# The actual task function for creating the lead in background
def create_lead_record_task(
    SalesPersonEmailID,
    FirstName=None,
    Lead_Source=None,
    Lead_Response=None,
    Lead_Group=None,
    Lead_Type=None,
    Request_Type=None,
    CompanyName=None,
    Industry=None,
    LeadEmailId=None,
    LeadStatus="Lead",
    LeadMobileNo=None,
    WhatsAppNumber=None,
    LeadPincode=None,
    ShopStartTime=None,
    ShopEndTime=None,
    DeliveryFromTime=None,
    DeliveryEndTime=None,
    Latitude=None,
    Longitude=None,
    address_type=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    country=None,
):
    sales_person_data = frappe.call(
        "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
        sales_person_id=SalesPersonEmailID,
    )
    sales_person_name = sales_person_data.get("sales_person")

    # Create Lead record
    lead_doc = frappe.new_doc("Lead")
    lead_doc.update(
        {
            "lead_owner": SalesPersonEmailID,
            "first_name": FirstName,
            "custom_sales_person": sales_person_name,
            "source": Lead_Source,
            "custom_lead_response": Lead_Response,
            "custom_lead_group": Lead_Group,
            "type": Lead_Type,
            "request_type": Request_Type,
            "company_name": CompanyName,
            "industry": Industry,
            "email_id": LeadEmailId,
            "mobile_no": LeadMobileNo,
            "whatsapp_no": WhatsAppNumber,
            "custom_pincode": LeadPincode,
            "custom_start_time": ShopStartTime,
            "custom_end_time": ShopEndTime,
            "custom_from": DeliveryFromTime,
            "custom_to": DeliveryEndTime,
            "custom_latitude": Latitude,
            "custom_longitude": Longitude,
            "status": LeadStatus,
        }
    )
    lead_doc.insert(ignore_permissions=True)

    # Create Address record
    address_doc = frappe.get_doc(
        {
            "doctype": "Address",
            "address_type": address_type,
            "address_line1": address_line1,
            "address_line2": address_line2,
            "city": city,
            "state": state,
            "country": country,
            "pincode": LeadPincode,
            "links": [{"link_doctype": "Lead", "link_name": lead_doc.name}],
        }
    )
    address_doc.insert(ignore_permissions=True)

    # Handle image fields
    image_fields = [
        "custom_owner_photo",
        "custom_shop_outside_photo",
        "custom_shop_inside_photo",
    ]
    for field in image_fields:
        file_data = frappe.request.files.get(field)
        if file_data:
            file_doc = save_file(
                file_data.filename,
                file_data.read(),
                "Lead",
                lead_doc.name,
                is_private=1,
            )
            setattr(lead_doc, field, file_doc.file_url)

    # Handle Lead Group documents if present
    if Lead_Group:
        lead_group_data = frappe.get_doc("Customer Group", Lead_Group)
        if lead_group_data:
            document_list = [
                {"document_name": doc.get("required_documents")}
                for doc in lead_group_data.get("custom_document_checklist", [])
                if doc.get("is_mandatory")
            ]
            lead_doc.set("custom_document_checklist", document_list)

    lead_doc.save(ignore_permissions=True)
    frappe.db.commit()


@frappe.whitelist(allow_guest=True)
def update_lead_record(
    LeadRecordName=None,
    FirstName=None,
    LeadSource=None,
    LeadResponse=None,
    LeadGroup=None,
    LeadType=None,
    LeadStatus="Lead",
    RequestType=None,
    CompanyName=None,
    Industry=None,
    LeadEmailId=None,
    LeadMobileNo=None,
    WhatsAppNumber=None,
    LeadPincode=None,
    ShopStartTime=None,
    ShopEndTime=None,
    DeliveryFromTime=None,
    DeliveryEndTime=None,
    Latitude=None,
    Longitude=None,
    OwnerPhoto=None,
    ShopOutsidePhoto=None,
    ShopInsidePhoto=None,
    Territory=None,
    address_id=None,
    address_type=None,
    # postal_code=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    country=None,
):
    lead_doc = frappe.get_doc("Lead", LeadRecordName)

    lead_doc.first_name = FirstName if FirstName else lead_doc.first_name
    lead_doc.source = LeadSource if LeadSource else lead_doc.source
    lead_doc.custom_lead_response = (
        LeadResponse if LeadResponse else lead_doc.custom_lead_response
    )
    lead_doc.custom_lead_group = LeadGroup if LeadGroup else lead_doc.custom_lead_group
    lead_doc.status = LeadStatus if LeadStatus else lead_doc.status
    lead_doc.type = LeadType if LeadType else lead_doc.type
    lead_doc.request_type = RequestType if RequestType else lead_doc.request_type
    lead_doc.company_name = CompanyName if CompanyName else lead_doc.company_name
    lead_doc.industry = Industry if Industry else lead_doc.industry
    lead_doc.email_id = LeadEmailId if LeadEmailId else lead_doc.email_id
    lead_doc.mobile_no = LeadMobileNo if LeadMobileNo else lead_doc.mobile_no
    lead_doc.whatsapp_no = WhatsAppNumber if WhatsAppNumber else lead_doc.whatsapp_no
    lead_doc.custom_pincode = LeadPincode if LeadPincode else lead_doc.custom_pincode
    lead_doc.custom_start_time = (
        ShopStartTime if ShopStartTime else lead_doc.custom_start_time
    )
    lead_doc.custom_end_time = ShopEndTime if ShopEndTime else lead_doc.custom_end_time
    lead_doc.custom_from = (
        DeliveryFromTime if DeliveryFromTime else lead_doc.custom_from
    )
    lead_doc.custom_to = DeliveryEndTime if DeliveryEndTime else lead_doc.custom_to
    lead_doc.custom_latitude = Latitude if Latitude else lead_doc.custom_latitude
    lead_doc.custom_longitude = Longitude if Longitude else lead_doc.custom_longitude
    lead_doc.custom_owner_photo = "" if OwnerPhoto else lead_doc.custom_owner_photo
    lead_doc.custom_shop_outside_photo = (
        "" if ShopOutsidePhoto else lead_doc.custom_shop_outside_photo
    )
    lead_doc.custom_shop_inside_photo = (
        "" if ShopInsidePhoto else lead_doc.custom_shop_inside_photo
    )

    lead_doc.territory = Territory if Territory else lead_doc.territory

    # Save lead changes first
    lead_doc.save()

    frappe.db.commit()

    return {
        "lead_id": lead_doc.name,
        "Status": "Lead Updated Successfully",
    }

    # # Check if any address-related fields are provided
    # address_fields_provided = any([
    #     address_id, address_type, address_line1, address_line2,
    #     city, state, country, LeadPincode
    # ])

    # if address_fields_provided:
    #     if address_id:
    #         # Update existing address
    #         address_record = frappe.get_doc("Address", address_id)
    #     else:
    #         # Create new address
    #         address_record = frappe.new_doc("Address")
    #         address_record.append("links", {"link_doctype": "Lead", "link_name": LeadRecordName})
    #         address_record.address_title = LeadRecordName

    #     # Set address fields if provided
    #     if address_type: address_record.address_type = address_type
    #     if address_line1: address_record.address_line1 = address_line1
    #     if address_line2: address_record.address_line2 = address_line2
    #     if city: address_record.city = city
    #     if state: address_record.state = state
    #     if country: address_record.country = country
    #     if LeadPincode: address_record.pincode = LeadPincode

    #     # Save address
    #     address_record.save(ignore_permissions=True)
    # else:
    #     address_record = None

    # Final commit

    # frappe.db.commit()

    # image_files = {
    #     "custom_owner_photo": request.files.get("custom_owner_photo"),
    #     "custom_shop_outside_photo": request.files.get("custom_shop_outside_photo"),
    #     "custom_shop_inside_photo": request.files.get("custom_shop_inside_photo")
    # }

    # for field_name in image_files.keys():
    #     if getattr(lead_doc, field_name):
    #         lead_doc.set(field_name, None)

    # for field_name, file_data in image_files.items():
    #     if file_data:
    #         file_content = file_data.stream.read()
    #         file_doc = save_file(
    #             file_data.filename,
    #             file_content,
    #             "Lead",
    #             lead_doc.name,
    #             is_private=1,
    #         )
    #         setattr(lead_doc, field_name, file_doc.file_url)


# Fetching the Tasks Related to Lead with filter
@frappe.whitelist(allow_guest=True)
def get_lead_tasks(leadRecordName, TaskStatus=None, TaskPriority=None):
    filters = {
        "reference_type": "Lead",
        "reference_name": leadRecordName,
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
def create_task(
    leadRecordName,
    TaskPriority="Medium",
    TaskStatus="Open",
    TaskDueDate=None,
    TaskDescription=None,
):
    try:
        task_doc = frappe.new_doc("ToDo")
        task_doc.reference_type = "Lead"
        task_doc.reference_name = leadRecordName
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
def update_task(
    salesPersonEmailID,
    LeadRecordName,
    TaskPriority=None,
    TaskStatus=None,
    TaskDueDate=None,
    OldTaskDescription=None,
    NewTaskDescription=None,
):
    try:
        task_docs = frappe.get_all(
            "ToDo",
            filters={
                "reference_name": LeadRecordName,
                "reference_type": "Lead",
                "allocated_to": salesPersonEmailID,
            },
        )

        if not task_docs:
            return {
                "status": "error",
                "message": "No matching tasks found for the given LeadRecordName and sales person.",
            }

        get_detailed_data = []

        for task_doc in task_docs:
            task = frappe.get_doc("ToDo", task_doc.get("name"))
            task_data = {
                "TaskId": task.get("name"),
                "TaskStatus": task.get("status"),
                "TaskDescription": task.get("description"),
                "TaskDueDate": task.get("date"),
                "TaskPriority": task.get("priority"),
                "LeadRecordID": task.get("reference_name"),
            }

            if task_data.get("TaskDescription"):
                from bs4 import BeautifulSoup

                soup = BeautifulSoup(task_data["TaskDescription"], "html.parser")
                task_data["TaskDescription"] = soup.get_text()

            get_detailed_data.append(task_data)

        if not LeadRecordName or not OldTaskDescription:
            return {
                "status": "error",
                "message": "LeadRecordName and OldTaskDescription are required.",
            }

        filtered_data = [
            data
            for data in get_detailed_data
            if data["LeadRecordID"] == LeadRecordName
            and data["TaskDescription"] == OldTaskDescription
        ]

        if not filtered_data:
            return {
                "status": "error",
                "message": "No matching task found with the provided LeadRecordName and OldTaskDescription.",
            }

        task_record = frappe.get_doc("ToDo", filtered_data[0].get("TaskId"))
        if TaskPriority:
            task_record.priority = TaskPriority
        if TaskStatus:
            task_record.status = TaskStatus
        if TaskDueDate:
            task_record.date = TaskDueDate
        if NewTaskDescription:
            task_record.description = NewTaskDescription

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


from bs4 import BeautifulSoup
import frappe


@frappe.whitelist(allow_guest=True)
def get_event_records(
    leadRecordName, EventStatus=None, EventCategory=None, EventOwner=None
):
    # Step 1: Filter by owner and lead (via participants)
    all_event_records = frappe.get_all(
        "Event",
        fields=[
            "name",
            "subject",
            "event_category",
            "event_type",
            "status",
            "starts_on",
            "description",
            "custom_is_visited",
        ],
        filters={
            # "owner": EventOwner,
            "reference_doctype": "Lead",
            "reference_docname": leadRecordName,
        },
        distinct=True,
    )

    final_event_records = []

    # Step 2: Process each event
    for event in all_event_records:
        event_doc = frappe.get_doc("Event", event.name)

        # ✅ Get all files attached to this event
        file_list = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "Event",
                "attached_to_name": event_doc.name,
            },
            fields=["file_url", "file_name"],
        )

        # ✅ Build record
        event_data = {
            "EventID": event_doc.name,
            "EventSubject": event_doc.subject,
            "EventStartsOn": event_doc.starts_on,
            "EventEndson": event_doc.ends_on,
            "EventCategory": event_doc.event_category,
            "EventType": event_doc.event_type,
            "EventStatus": event_doc.status,
            "custom_is_visited": event_doc.custom_is_visited,
            "EventDescription": BeautifulSoup(
                event_doc.description or "", "html.parser"
            ).get_text(),
            "EventsLeadName": leadRecordName,
            "Attachments": file_list,
        }

        final_event_records.append(event_data)

    if EventStatus:
        final_event_records = [
            event
            for event in final_event_records
            if event.get("EventStatus") == EventStatus
        ]
    if EventCategory:
        final_event_records = [
            event
            for event in final_event_records
            if event.get("EventCategory") == EventCategory
        ]

    return final_event_records


@frappe.whitelist(allow_guest=True)
def get_today_event(employee_id):

    today = datetime.date.today()
    sales_person_name = frappe.get_value(
        "Sales Person", {"employee": employee_id}, "name"
    )

    # Fetch raw events data
    raw_events = frappe.db.sql(
        """
    SELECT 
        e.name as EventID, 
        e.subject as EventSubject, 
        e.starts_on as EventStartsOn, 
        e.event_category as EventCategory,
        e.event_type as EventType,
        e.status as EventStatus,
        e.description as EventDescription,
        ep.reference_docname as EventsLeadName
    FROM `tabEvent` e
    LEFT JOIN `tabEvent Participants` ep ON ep.parent = e.name
    WHERE e.custom_sales_person = %s
    AND DATE(e.starts_on) = %s
    """,
        (sales_person_name, today),
        as_dict=True,
    )
    grouped_events = defaultdict(lambda: {})
    for event in raw_events:
        event_id = event["EventID"]
        if event_id not in grouped_events:
            grouped_events[event_id].update(
                {
                    "EventID": event["EventID"],
                    "EventSubject": event["EventSubject"],
                    "EventStartsOn": event["EventStartsOn"],
                    "EventCategory": event["EventCategory"],
                    "EventType": event["EventType"],
                    "EventStatus": event["EventStatus"],
                    "EventDescription": event["EventDescription"],
                    "EventsLeadName": event["EventsLeadName"],
                }
            )

    return {
        "sales_person": sales_person_name,
        "events": list(grouped_events.values()),
        "event_count": len(grouped_events),
    }


# Creating a Event
@frappe.whitelist(allow_guest=True)
def create_event(
    leadRecordName,
    EventSubject=None,
    EventStartsOn=None,
    EventEndsOn=None,
    EventDescription=None,
    EventOwner=frappe.session.user,
):
    try:
        # ✅ Validate required fields
        if not EventSubject:
            return {"status": "error", "message": "Subject is required!"}
        if not EventStartsOn:
            return {"status": "error", "message": "Starts On is required!"}

        # ✅ Create new Event
        event_doc = frappe.new_doc("Event")
        event_doc.subject = EventSubject
        event_doc.starts_on = EventStartsOn
        event_doc.ends_on = EventEndsOn
        event_doc.event_type = "Public"
        event_doc.owner = EventOwner
        event_doc.description = EventDescription

        # ✅ Add Lead as participant
        event_doc.append(
            "event_participants",
            {
                "reference_doctype": "Lead",
                "reference_docname": leadRecordName,
            },
        )

        event_doc.insert(ignore_permissions=True)

        # ✅ Commit to ensure Event exists before attachment
        frappe.db.commit()

        # ✅ Handle optional file upload
        uploaded_file = frappe.request.files.get("file")
        if uploaded_file:
            try:
                # You must define this function in your codebase
                upload_response = upload_file_to_bucket()

                file_url = upload_response.get("file_url")
                filename = upload_response.get("filename")

                # ✅ Enqueue async attachment to Event
                frappe.enqueue(
                    "silverblue_otp.py.imageoptimization.create_file_record",
                    file_name=filename,
                    file_url=file_url,
                    attached_to_doctype="Event",
                    attached_to_name=event_doc.name,
                    attached_to_field=None,
                )

            except Exception as file_error:
                frappe.log_error(frappe.get_traceback(), "File Upload Failed")
                return {
                    "status": "error",
                    "message": "Event created, but file upload failed.",
                    "event_name": event_doc.name,
                    "file_error": str(file_error),
                }

        return {
            "status": "success",
            "message": "Event created successfully.",
            "record": event_doc.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Event Error")
        return {
            "status": "error",
            "message": "Failed to create event. Please check the input data and try again.",
            "error": str(e),
        }


# Update Event API
# @frappe.whitelist(allow_guest=True)
# def update_event_from_lead(eventId, lead_record_name, new_status,  new_description=None, new_subject=None):
#     participant = frappe.get_value(
#         "Event Participants",
#         {"reference_docname": lead_record_name, "parent": eventId},
#         ["parent"],
#         as_dict=True,
#     )
#     if participant:
#         event_name = participant["parent"]
#         event = frappe.get_doc("Event", event_name)
#         event.description = new_description if new_description else event.get("description")
#         event.subject = new_subject if new_subject else event.get("subject")
#         event.status = new_status if new_status else event.get("status")
#         event.save()
#         frappe.db.commit()
#         return {"Record": event.name, "Status": "Event Update Successfully"}
#     return "No Event Participant found for the given Lead."


@frappe.whitelist(allow_guest=True)
def update_event_from_lead(
    eventId,
    lead_record_name,
    new_status=None,
    ends_on=None,
    new_description=None,
    new_subject=None,
    starts_on=None,
    custom_is_visited=None,
):
    if not eventId or not lead_record_name:
        return {"status": "error", "message": "Missing required parameters."}

    participant = frappe.get_value(
        "Event Participants",
        {"reference_docname": lead_record_name, "parent": eventId},
        ["parent"],
        as_dict=True,
    )

    if not participant:
        return {
            "status": "error",
            "message": "No Event Participant found for the given Lead.",
        }

    event_name = participant["parent"]
    event = frappe.get_doc("Event", event_name)

    # ✅ Update Event fields
    event.description = new_description if new_description else event.description
    event.subject = new_subject if new_subject else event.subject
    event.status = new_status if new_status else event.status
    event.ends_on = frappe.utils.now_datetime()
    event.starts_on = starts_on if starts_on else event.starts_on
    event.ends_on = ends_on if ends_on else event.ends_on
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


@frappe.whitelist(allow_guest=True)
def createLead(
    FirstName=None,
    SalesPersonEmailID=None,
    Lead_Source=None,
    Lead_Response=None,
    Lead_Group=None,
    Request_Type=None,
    CompanyName=None,
    Industry=None,
    LeadEmailId=None,
    LeadMobileNo=None,
    WhatsAppNumber=None,
    LeadPincode=None,
    ShopStartTime=None,
    ShopEndTime=None,
    DeliveryFromTime=None,
    DeliveryEndTime=None,
    Latitude=None,
    Longitude=None,
    AddressLine1=None,
    AddressLine2=None,
    City=None,
    State=None,
    Country=None,
    Territory=None,
):
    files = frappe.request.files
    owner_pic = files.get("OwnerPic")
    shop_outside = files.get("ShopOutsidePic")
    shop_inside = files.get("ShopInsidePic")

    if not all([owner_pic, shop_outside, shop_inside]):
        return {
            "status": "error",
            "message": "OwnerPic, ShopOutsidePic and ShopInsidePic are required",
        }

    # Optional: prevent duplicates before enqueueing
    if LeadMobileNo and frappe.db.exists("Lead", {"mobile_no": LeadMobileNo}):
        existing_lead = frappe.db.get_value("Lead", {"mobile_no": LeadMobileNo}, "name")
        return {
            "status": "error",
            "message": f"Mobile number already exists! Lead Name: {existing_lead}",
        }

    if LeadEmailId and frappe.db.exists("Lead", {"email_id": LeadEmailId}):
        existing_lead = frappe.db.get_value("Lead", {"email_id": LeadEmailId}, "name")
        return {
            "status": "error",
            "message": f"Email ID already exists! Lead Name: {existing_lead}",
        }

    frappe.enqueue(
        method="silverblue_otp.py.leadApi.createLeadAndAddressAsync",
        queue="short",
        timeout=300,
        is_async=True,
        job_name=f"Lead Creation for {FirstName or 'New Lead'}",
        FirstName=FirstName,
        SalesPersonEmailID=SalesPersonEmailID,
        Lead_Source=Lead_Source,
        Lead_Response=Lead_Response,
        Lead_Group=Lead_Group,
        Request_Type=Request_Type,
        CompanyName=CompanyName,
        Industry=Industry,
        LeadEmailId=LeadEmailId,
        LeadMobileNo=LeadMobileNo,
        WhatsAppNumber=WhatsAppNumber,
        phoneNumber=WhatsAppNumber,
        LeadPincode=LeadPincode,
        ShopStartTime=ShopStartTime,
        ShopEndTime=ShopEndTime,
        DeliveryFromTime=DeliveryFromTime,
        DeliveryEndTime=DeliveryEndTime,
        Latitude=Latitude,
        Longitude=Longitude,
        AddressLine1=AddressLine1,
        AddressLine2=AddressLine2,
        City=City,
        State=State,
        Country=Country,
        Territory=Territory,
        owner_pic_content=owner_pic.read(),
        owner_pic_filename=owner_pic.filename,
        owner_pic_type=owner_pic.content_type,
        shop_outside_content=shop_outside.read(),
        shop_outside_filename=shop_outside.filename,
        shop_outside_type=shop_outside.content_type,
        shop_inside_content=shop_inside.read(),
        shop_inside_filename=shop_inside.filename,
        shop_inside_type=shop_inside.content_type,
    )

    return {"status": "success", "message": "Lead creation process started!"}


def createLeadAndAddressAsync(**kwargs):
    from silverblue_otp.awsBucket.configurations import s3, bucket_name, aws_region

    def upload_to_s3(content, filename, content_type):
        try:
            s3.put_object(
                Bucket=bucket_name,
                Key=filename,
                Body=content,
                ContentType=content_type,
            )
            return f"https://{bucket_name}.s3.{aws_region}.amazonaws.com/{filename}"
        except Exception as e:
            frappe.log_error(f"S3 Upload Error: {str(e)}")
            return None

    try:
        # Upload 3 files to S3
        owner_url = upload_to_s3(
            kwargs["owner_pic_content"],
            kwargs["owner_pic_filename"],
            kwargs["owner_pic_type"],
        )
        outside_url = upload_to_s3(
            kwargs["shop_outside_content"],
            kwargs["shop_outside_filename"],
            kwargs["shop_outside_type"],
        )
        inside_url = upload_to_s3(
            kwargs["shop_inside_content"],
            kwargs["shop_inside_filename"],
            kwargs["shop_inside_type"],
        )

        sales_person_name = frappe.db.get_value(
            "Sales Person",
            {
                "employee": frappe.db.get_value(
                    "Employee", {"user_id": kwargs.get("SalesPersonEmailID")}, "name"
                )
            },
            "name",
        )

        lead = frappe.get_doc(
            {
                "doctype": "Lead",
                "first_name": kwargs.get("FirstName"),
                "lead_owner": kwargs.get("SalesPersonEmailID"),
                "custom_sales_person": sales_person_name,
                "source": kwargs.get("Lead_Source"),
                "custom_lead_response": kwargs.get("Lead_Response"),
                "custom_lead_group": kwargs.get("Lead_Group"),
                "request_type": kwargs.get("Request_Type"),
                "company_name": kwargs.get("CompanyName"),
                "industry": kwargs.get("Industry"),
                "email_id": kwargs.get("LeadEmailId"),
                "mobile_no": kwargs.get("LeadMobileNo"),
                "whatsapp_no": kwargs.get("WhatsAppNumber"),
                "city": kwargs.get("City"),
                "state": kwargs.get("State"),
                "country": kwargs.get("Country"),
                "phone": kwargs.get("phoneNumber"),
                "custom_start_time": kwargs.get("ShopStartTime"),
                "custom_end_time": kwargs.get("ShopEndTime"),
                "custom_from": kwargs.get("DeliveryFromTime"),
                "custom_to": kwargs.get("DeliveryEndTime"),
                "latitude": kwargs.get("Latitude"),
                "longitude": kwargs.get("Longitude"),
                "custom_owner_photo": owner_url,
                "custom_shop_outside_photo": outside_url,
                "custom_shop_inside_photo": inside_url,
                "custom_pincode": kwargs.get("LeadPincode"),
                "territory": kwargs.get("Territory"),
            }
        )
        lead.insert(ignore_permissions=True)

        # Create Address
        if any(
            [kwargs.get("AddressLine1"), kwargs.get("City"), kwargs.get("LeadPincode")]
        ):
            address = frappe.get_doc(
                {
                    "doctype": "Address",
                    "address_type": "Billing",
                    "address_line1": kwargs.get("AddressLine1"),
                    "address_line2": kwargs.get("AddressLine2"),
                    "city": kwargs.get("City"),
                    "state": kwargs.get("State"),
                    "country": kwargs.get("Country"),
                    "custom_latitude": kwargs.get("Latitude"),
                    "custom_longitude": kwargs.get("Longitude"),
                    "pincode": kwargs.get("LeadPincode"),
                    "links": [{"link_doctype": "Lead", "link_name": lead.name}],
                }
            )
            address.insert(ignore_permissions=True)

    except Exception as e:
        frappe.db.rollback()
        frappe.log_error(frappe.get_traceback(), "Lead Creation Failed")


# Events List API
@frappe.whitelist(allow_guest=True)
def getEvents(
    limit=10,
    category="Self",
    status=None,
    period=None,
    start_date=None,
    end_date=None,
    custom_route_log=None,
    event_id=None,
):
    from bs4 import BeautifulSoup
    import datetime

    today = datetime.date.today()

    # Get current logged-in sales person
    loggedInSalesPerson = frappe.call(
        "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
        sales_person_id=frappe.session.user,
    ).get("sales_person")
    
    filters ={}

    # Filters for Event
    if period and start_date and end_date:
        filters = {
            "event_type": "Public",
            "starts_on": get_creation_date_filter(period, start_date, end_date),
        }

    if status and status != "All":
        filters["status"] = status

    if category == "Self":
        filters["custom_sales_person"] = loggedInSalesPerson
    elif category == "Team":
        filters["custom_sales_person"] = ["!=", loggedInSalesPerson]

    if custom_route_log:
        filters["custom_route_log"] = custom_route_log

    if limit:
        limit = int(limit)

    if event_id:
        filters["name"] = event_id

    all_event_records = frappe.get_list(
        "Event",
        filters=filters,
        fields=["name"],
        limit=limit,
    )

    final_records = []

    for data in all_event_records:
        event_doc = frappe.get_doc("Event", data.get("name"))

        # Basic event info
        event_data = {
            "name": event_doc.name,
            "subject": event_doc.subject,
            "startsOn": event_doc.starts_on,
            "eventCategory": event_doc.event_category,
            "eventType": event_doc.event_type,
            "status": event_doc.status,
            "eventDescription": BeautifulSoup(
                event_doc.description or "", "html.parser"
            ).get_text(),
            "salesPersonId": frappe.db.get_value(
                "Employee",
                frappe.db.get_value(
                    "Sales Person", event_doc.custom_sales_person, "employee"
                ),
                "user_id",
            ),
            "ends_on": event_doc.ends_on,
            "custom_is_visited": event_doc.custom_is_visited or 0,
            "custom_duration_in_minutes": event_doc.custom_duration_in_minutes or 0,
            "route_log":event_doc.custom_route_log
        }

        # Get lead & sales order info
        for participant in event_doc.get("event_participants") or []:
            if participant.get("reference_doctype") == "Lead":
                lead_id = participant.get("reference_docname")
                event_data["EventsLeadName"] = lead_id
                event_data["customer"] = frappe.db.get_value(
                    "Customer", {"lead_name": lead_id}
                )

                # Get Primary or Shipping Address of the Customer
                address_links = frappe.get_all(
                    "Dynamic Link",
                    filters={
                        "link_doctype": "Lead",
                        "link_name": lead_id,
                        "parenttype": "Address",
                    },
                    fields=["parent"],
                )

                primary_or_shipping_address = None

                if address_links:
                    for link in address_links:
                        address_doc = frappe.get_doc("Address", link.parent)

                        # Priority 1: If both are ticked, still prefer Primary
                        if address_doc.is_primary_address:
                            primary_or_shipping_address = address_doc
                            break

                    # If no primary found, look for shipping
                    if not primary_or_shipping_address:
                        for link in address_links:
                            address_doc = frappe.get_doc("Address", link.parent)
                            if address_doc.is_shipping_address:
                                primary_or_shipping_address = address_doc
                                break

                    # If neither found, just pick the first address
                    if not primary_or_shipping_address:
                        first_link = address_links[0]
                        primary_or_shipping_address = frappe.get_doc("Address", first_link.parent)

                if primary_or_shipping_address:
                    event_data["PrimaryAddress"] = {
                        "name": primary_or_shipping_address.name,
                        "address_line1": primary_or_shipping_address.address_line1,
                        "address_line2": primary_or_shipping_address.address_line2,
                        "city": primary_or_shipping_address.city,
                        "state": primary_or_shipping_address.state,
                        "country": primary_or_shipping_address.country,
                        "pincode": primary_or_shipping_address.pincode,
                        "custom_latitude": primary_or_shipping_address.custom_latitude,
                        "custom_longitude": primary_or_shipping_address.custom_longitude,
                    }

        # Attachments
        event_data["attachments"] = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "Event",
                "attached_to_name": event_doc.name,
            },
            fields=["file_name", "file_url"],
        )

        final_records.append(event_data)

    return final_records


# Todo List
@frappe.whitelist(allow_guest=True)
def getTodo(data):
    limit, status, category, period, start_date, end_date = data.values()
    filters = {}
    filters = {"creation": get_creation_date_filter(period, start_date, end_date)}
    if category == "Self":
        filters["allocated_to"] = frappe.session.user
    elif category == "Team":
        filters["allocated_to"] = ["!=", frappe.session.user]
    if status != "All":
        filters["status"] = status
    todo_list = frappe.get_list(
        "ToDo",
        filters=filters,
        fields=[
            "name",
            "priority",
            "date",
            "description",
            "reference_type",
            "reference_name",
            "status",
        ],
        limit=limit,
    )
    final_records = []
    for record in todo_list:
        todo_doc = frappe.get_doc("ToDo", record.name)
        final_records.append(
            {
                "name": todo_doc.name,
                "priority": todo_doc.priority,
                "date": todo_doc.date,
                "description": BeautifulSoup(
                    todo_doc.description or "", "html.parser"
                ).get_text(),
                "reference_type": todo_doc.reference_type,
                "reference_name": todo_doc.reference_name,
                "status": todo_doc.status,
            }
        )
    return final_records
