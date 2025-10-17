import frappe
import re
import json, os, datetime
from frappe.model.document import Document
from frappe.model.mapper import get_mapped_doc
from frappe import msgprint, db, _
from frappe.core.doctype.communication.email import make
from frappe.translate import strip_html_tags
from frappe.utils import get_datetime
from frappe.contacts.doctype.address.address import (
    get_address_display,
    get_default_address,
)
from frappe.contacts.doctype.contact.contact import (
    get_contact_details,
    get_default_contact,
)
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email.utils import COMMASPACE, formatdate
from email import encoders
from frappe.email.smtp import SMTPServer
import smtplib
from frappe.utils.user import get_user_fullname

from frappe.utils.password import get_decrypted_password
from frappe.email.doctype.email_account.email_account import EmailAccount
from frappe.utils.file_manager import save_file
from frappe import request
from silverblue_otp.utils.commonAPIs import logged_in_user_details
from frappe.utils import nowdate, getdate, add_days, get_first_day, get_last_day ,get_url
from datetime import datetime, timedelta


@frappe.whitelist(allow_guest=True)
def get_email_template():
    try:
        data = frappe.get_all(
            "Email Template",
            fields=["name"],
        )
        return data
    except Exception as e:
        return {"error": str(e)}


@frappe.whitelist()
def user_data(limit=None):
    try:
        users = frappe.get_all(
            "User",
            filters={"enabled": 1},
            fields=["name", "full_name"],
            limit=limit,
        )
        return users
    except Exception as e:
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_email_account():
    try:
        data = frappe.get_all(
            "Email Account",
            filters={"enable_outgoing": 1},
            fields=["name", "email_id"],
        )
        return data
    except Exception as e:
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_country_data():
    try:
        data = frappe.get_all(
            "Country",
            fields=["name"],
        )
        return data
    except Exception as e:
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_state_data(country=None):
    filters = {}
    if country:
        filters["country"] = country
    try:
        data = frappe.get_all(
            "States",
            filters=filters,
            fields=["name", "state_name"],
        )
        return data
    except Exception as e:
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_company_data():
    try:
        data = frappe.get_all(
            "Company",
            fields=["name"],
        )
        return data
    except Exception as e:
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_doctype_data(doctype=None, limit=None):
    if not doctype:
        return {"error": "Doctype is required"}

    if not frappe.has_permission(doctype, "read"):
        return {"error": "Permission denied"}

    doctype_field_map = {
        "Lead": "lead_name",
        "Meeting Participant": "participate_name",
        "Customer": "customer_name",
        "Supplier": "supplier_name",
        "Sales Partner": "partner_name",
        "Employee": "employee_name",
        "Prospect":"company_name"
    }

    try:
        if doctype not in doctype_field_map:
            return {"error": f"Invalid Doctype: {doctype}"}

        filtername = doctype_field_map[doctype]
        fields = ["name", filtername]

        records = frappe.get_all(doctype, fields=fields, limit=limit)

        data = [
            {"name": record["name"], "customer_name": record[filtername]}
            for record in records
        ]

        return data
    except Exception as e:
        return {"error": str(e)}


from frappe.query_builder import DocType


@frappe.whitelist(allow_guest=True)
def get_contact_filter_data(doctype=None, link_name=None, limit=None, search=None):
    Contact = DocType("Contact")
    DynamicLink = DocType("Dynamic Link")

    # Select all Contact fields explicitly and alias Contact.name
    query = (
        frappe.qb.from_(Contact)
        .left_join(DynamicLink)
        .on(Contact.name == DynamicLink.parent)
        .select(
            DynamicLink.parent.as_("name"),
            Contact.creation,
            Contact.modified,
            Contact.modified_by,
            Contact.owner,
            Contact.docstatus,
            Contact.idx,
            Contact.first_name,
            Contact.middle_name,
            Contact.last_name,
            Contact.full_name,
            Contact.email_id,
            Contact.user,
            Contact.address,
            Contact.sync_with_google_contacts,
            Contact.status,
            Contact.salutation,
            Contact.designation,
            Contact.gender,
            Contact.phone,
            Contact.mobile_no,
            Contact.company_name,
            Contact.image,
            Contact.google_contacts,
            Contact.google_contacts_id,
            Contact.pulled_from_google_contacts,
            Contact.is_primary_contact,
            Contact.department,
            Contact.unsubscribed,
            Contact._user_tags,
            Contact._comments,
            Contact._assign,
            Contact._liked_by,
            Contact.is_billing_contact,
            DynamicLink.link_doctype,
            DynamicLink.link_name,
            DynamicLink.link_title,
        )
    )

    if doctype:
        query = query.where(DynamicLink.link_doctype == doctype)
    if link_name:
        query = query.where(DynamicLink.link_name == link_name)
    if search:
        or_filter = (
            (Contact.full_name.like(f"%{search}%"))
            | (Contact.email_id.like(f"%{search}%"))
            | (Contact.phone.like(f"%{search}%"))
            | (Contact.mobile_no.like(f"%{search}%"))
        )
        query = query.where(or_filter)

    if limit:
        query = query.limit(int(limit))

    try:
        return query.run(as_dict=True)
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_contact_filter_data error")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_address_filter_data(doctype=None, link_name=None, limit=None):
    try:
        filters = {}

        filters["link_doctype"] = doctype
        if link_name:
            filters["link_name"] = link_name

        data = frappe.get_all(
            "Address",
            filters=filters,
            fields=[
                "name",
                "address_line1",
                "address_line2",
                "city",
                "state",
                "pincode",
                "county",
            ],
            limit=limit,
        )

        return data if data else {"error": "No addresses found"}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Address Filter Data Error")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def create_meeting(
    meeting_agenda=None,
    party_type=None,
    reference_name=None,
    party=None,
    meeting_type=None,
    meeting_source=None,
    meeting_from=None,
    meeting_to=None,
    meeting_arranged_by=None,
    contact_person=None,
    meeting_location=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    pincode=None,
    country=None,
    meeting_address=None,
    meeting_agendas=None,
    meeting_company_representative=None,
    meeting_party_representative=None,
    meeting_id=None,
    meeting_schedule=None,
    company=None,
    organisation=None,
    contact=None,
    mobile_no=None,
    email_id=None,
    virtual_id = None
):
    try:
        new_meeting = frappe.new_doc("Meeting")
        new_meeting.meeting_agenda = meeting_agenda
        new_meeting.party_type = party_type
        new_meeting.party = party
        new_meeting.meeting_type = meeting_type
        new_meeting.meeting_source = meeting_source
        new_meeting.reference_name = reference_name
        new_meeting.meeting_from = meeting_from
        new_meeting.meeting_to = meeting_to
        new_meeting.meeting_arranged_by = meeting_arranged_by
        new_meeting.contact_person = contact_person
        new_meeting.meeting_location = meeting_location
        new_meeting.meeting_id = meeting_id
        new_meeting.meeting_schedule = meeting_schedule
        new_meeting.mobile_no = mobile_no
        new_meeting.contact = contact
        new_meeting.email_id = email_id
        new_meeting.company = company
        new_meeting.organisation = organisation
        new_meeting.meeting_address = meeting_address
        new_meeting.virtual_id = virtual_id

        meeting_agendas = frappe.parse_json(meeting_agendas) if meeting_agendas else []
        meeting_company_representative = (
            frappe.parse_json(meeting_company_representative)
            if meeting_company_representative
            else []
        )
        meeting_party_representative = (
            frappe.parse_json(meeting_party_representative)
            if meeting_party_representative
            else []
        )

        for meeting_agenda in meeting_agendas:
            new_meeting.append(
                "actionables",
                {
                    "meeting_agenda": meeting_agenda.get("meeting_agenda"),
                    "actionable": meeting_agenda.get("actionable"),
                    "conclusion": meeting_agenda.get("conclusion"),
                    "task_id": meeting_agenda.get("task_id"),
                    "date": meeting_agenda.get("date"),
                },
            )

        for meeting_com in meeting_company_representative:
            new_meeting.append(
                "meeting_company_representative",
                {
                    "participate_type": meeting_com.get("participate_type"),
                    "participate": meeting_com.get("participate"),
                },
            )

        for meeting_party in meeting_party_representative:
            new_meeting.append(
                "meeting_party_representative",
                {"contact": meeting_party.get("contact")},
            )

        new_meeting.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Meeting has been successfully created",
            "template_name": new_meeting.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Meeting Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def create_meeting_schedule(
    meeting_schedule_agenda=None,
    meeting_id=None,
    party_type=None,
    reference_name=None,
    party=None,
    meeting_type=None,
    meeting_source=None,
    scheduled_from=None,
    scheduled_to=None,
    meeting_arranged_by=None,
    contact=None,
    meeting_location=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    pincode=None,
    country=None,
    meeting_address=None,
    meeting_agendas=None,
    email_cc_list=None,
    company=None,
    organisation=None,
    contact_person_name=None,
    mobile_no=None,
    email_id=None,
    virtual_id = None
):
    try:
        new_meeting = frappe.new_doc("Meeting Schedule")
        new_meeting.meeting_id = meeting_id
        new_meeting.reference_name = reference_name
        new_meeting.meeting_schedule_agenda = meeting_schedule_agenda
        new_meeting.party_type = party_type
        new_meeting.party = party
        new_meeting.meeting_type = meeting_type
        new_meeting.meeting_source = meeting_source
        new_meeting.scheduled_from = scheduled_from
        new_meeting.scheduled_to = scheduled_to
        new_meeting.meeting_arranged_by = meeting_arranged_by
        new_meeting.contact = contact
        new_meeting.meeting_location = meeting_location
        new_meeting.contact_person_name = contact_person_name
        new_meeting.mobile_no = mobile_no
        new_meeting.email_id = email_id
        new_meeting.company = company
        new_meeting.organisation = organisation
        new_meeting.meeting_address = meeting_address
        new_meeting.virtual_id = virtual_id

        meeting_agendas = frappe.parse_json(meeting_agendas) if meeting_agendas else []
        email_cc_list = frappe.parse_json(email_cc_list) if email_cc_list else []

        for meeting_agenda in meeting_agendas:
            new_meeting.append(
                "meeting_agendas",
                {
                    "meeting_agenda": meeting_agenda.get("meeting_agenda"),
                    "date": meeting_agenda.get("date"),
                },
            )

        for email_list in email_cc_list:
            new_meeting.append("email_cc_list", {"cc": email_list.get("cc")})

        new_meeting.insert(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Meeting schedule has been created successfully.",
            "template_name": new_meeting.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Meeting Schedule Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def create_pre_meeting(
    party_type=None,
    party=None,
    reference_name=None,
    contact_person_name=None,
    pre_meeting_agenda=None,
    meeting_type=None,
    meeting_source=None,
    meeting_from=None,
    meeting_to=None,
    meeting_arranged_by=None,
    contact=None,
    meeting_location=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    pincode=None,
    country=None,
    meeting_address=None,
    meeting_agendas=None,
    company=None,
    organisation=None,
    mobile_no=None,
    email_id=None,
    meeting_schedule=None,
    virtual_id = None
):
    try:
        new_meeting = frappe.new_doc("Pre Meeting")
        new_meeting.pre_meeting_agenda = pre_meeting_agenda
        new_meeting.meeting_schedule = meeting_schedule
        new_meeting.reference_name = reference_name
        new_meeting.contact_person_name = contact_person_name
        new_meeting.party_type = party_type
        new_meeting.party = party
        new_meeting.meeting_type = meeting_type
        new_meeting.meeting_source = meeting_source
        new_meeting.meeting_from = meeting_from
        new_meeting.meeting_to = meeting_to
        new_meeting.meeting_arranged_by = meeting_arranged_by
        new_meeting.contact = contact
        new_meeting.meeting_location = meeting_location
        new_meeting.mobile_no = mobile_no
        new_meeting.email_id = email_id
        new_meeting.company = company
        new_meeting.organisation = organisation
        new_meeting.meeting_address = meeting_address
        new_meeting.virtual_id = virtual_id

        meeting_agendas = frappe.parse_json(meeting_agendas) if meeting_agendas else []

        for agenda in meeting_agendas:
            new_meeting.append(
                "meeting_agendas",
                {
                    "meeting_agenda": agenda.get("meeting_agenda"),
                    "date": agenda.get("date"),
                },
            )

        new_meeting.save()
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Pre-meeting has been created successfully.",
            "template_name": new_meeting.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Pre Meeting Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def get_meeting_schedule(
    meeting_id=None,isTeam = None, limit=None, start_date=None, end_date=None, workflow_state=None
):
    try:
        filters = {}
        if meeting_id:
            filters["name"] = meeting_id
        if start_date and end_date:
            filters["scheduled_from"] = ["between", [start_date, end_date]]
        
        employee = logged_in_user_details(user_id=frappe.session.user).get("employee")

        if workflow_state:
            filters["workflow_state"] = workflow_state
        if isTeam == "Self":
            filters["employee"] = employee

        # Team: customize this block if you have a team structure
        if isTeam == "Team":
            # Get all employees under this manager (excluding self)
            team_employees = get_nested_team_members(employee)
            team_employees = [emp for emp in team_employees if emp != employee]  # exclude self
            if team_employees:
                filters["employee"] = ["in", team_employees]
            else:
                return {"status": "error", "message": "No team members found"}


        meetings = frappe.get_all(
            "Meeting Schedule",
            filters=filters,
            fields=[
                "name",
                "meeting_schedule_agenda",
                "party_type",
                "reference_name",
                "party",
                "meeting_type",
                "meeting_source",
                "scheduled_from",
                "scheduled_to",
                "meeting_id",
                "pre_meeting",
                "meeting_arranged_by",
                "contact",
                "contact_person_name",
                "mobile_no",
                "email_id",
                "meeting_location",
                "meeting_address",
                "invitation_message",
                "workflow_state",
                "company",
                "organisation",
                "virtual_id",
            ],
            limit=limit,
            order_by="name DESC",
        )

        for meeting in meetings:
            if meeting.get("meeting_arranged_by"):
                meeting["full_name"] = frappe.get_value(
                    "User", meeting["meeting_arranged_by"], "full_name"
                )

        if not meetings:
            return {"status": "error", "message": "No meeting schedule found"}

        for meeting in meetings:
            meeting["email_cc_list"] = frappe.get_all(
                "Email list", filters={"parent": meeting["name"]}, fields=["cc"]
            )

            meeting["meeting_agendas"] = frappe.get_all(
                "Meeting Agenda",
                filters={"parent": meeting["name"]},
                fields=["meeting_agenda", "date"],
            )

            if meeting.get("meeting_address"):
                address = frappe.get_value(
                    "Address",
                    meeting["meeting_address"],
                    [
                        "address_title",
                        "address_line1",
                        "address_line2",
                        "city",
                        "state",
                        "pincode",
                        "country",
                    ],
                    as_dict=True,
                )
                meeting["address_details"] = address if address else {}

            meeting["attachments"] = frappe.get_all(
                "File",
                filters={
                    "attached_to_doctype": "Meeting Schedule",
                    "attached_to_name": meeting["name"],
                },
                fields=["file_name", "file_url"],
            )

            meeting["email"] = frappe.get_all(
                "Communication",
                filters={
                    "reference_doctype": "Meeting Schedule",
                    "reference_name": meeting["name"],
                },
                fields=[
                    "sent_or_received",
                    "subject",
                    "email_account",
                    "communication_date",
                ],
            )

            if meeting.get("invitation_message"):
                meeting["invitation_message"] = clean_text(
                    meeting["invitation_message"]
                )

        return {"status": "success", "data": meetings}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Meeting Schedule Error")
        return {"status": "error", "message": str(e)}


def clean_text(text):
    if not text:
        return ""
    text = re.sub(r"<.*?>", "", text)
    text = re.sub(r"[\n\t]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


@frappe.whitelist(allow_guest=True)
def get_meeting(
    meeting_id=None, isTeam = None ,  meeting_status = None , limit=None, start_date=None, end_date=None, workflow_state=None 
):
    try:
        filters = {}
        if meeting_id:
            filters["name"] = meeting_id
        if start_date and end_date:
            filters["meeting_from"] = ["between", [start_date, end_date]]
        if workflow_state:
            filters["workflow_state"] = workflow_state
        if meeting_status:
            filters["meeting_status"] = meeting_status
        
        employee = logged_in_user_details(user_id=frappe.session.user).get("employee")

        if isTeam == "Self":
            filters["employee"] = employee

        # Team: customize this block if you have a team structure
        if isTeam == "Team":
            # Get all employees under this manager (excluding self)
            team_employees = get_nested_team_members(employee)
            team_employees = [emp for emp in team_employees if emp != employee]  # exclude self
            if team_employees:
                filters["employee"] = ["in", team_employees]
            else:
                return {"status": "error", "message": "No team members found"}

        meetings = frappe.get_all(
            "Meeting",
            filters=filters,
            fields=[
                "name",
                "meeting_agenda",
                "party_type",
                "reference_name",
                "party",
                "meeting_id",
                "meeting_type",
                "meeting_source",
                "meeting_from",
                "meeting_to",
                "meeting_arranged_by",
                "contact",
                "meeting_address",
                "contact_person",
                "mobile_no",
                "email_id",
                "meeting_location",
                "content_writer",
                "discussion",
                "email_template",
                "email_content",
                "contact_by",
                "contact_date",
                "workflow_state",
                "company",
                "meeting_status",
                "organisation",
                "virtual_id"
            ],
            limit=limit,
            order_by="name DESC",
        )

        if not meetings:
            return {"status": "error", "message": "No meeting found"}

        for meeting in meetings:
            if meeting.get("meeting_arranged_by"):
                meeting["full_name"] = frappe.get_value(
                    "User", meeting["meeting_arranged_by"], "full_name"
                )

        for meeting in meetings:
            meeting["email_cc_list"] = frappe.get_all(
                "Email list", filters={"parent": meeting["name"]}, fields=["cc"]
            )

            meeting["actionables"] = frappe.get_all(
                "Meeting Actionable",
                filters={"parent": meeting["name"]},
                fields=[
                    "name",
                    "meeting_agenda",
                    "actionable",
                    "conclusion",
                    "task_id",
                    "task_create_type",
                    "date",
                    "meeting_id",
                ],
            )

            # Fetch task details for each actionable item
            for actionable in meeting["actionables"]:
                if actionable.get("task_id"):
                    task_data = frappe.db.get_value(
                        "Task",
                        actionable["task_id"],
                        ["custom_employee", "exp_end_date"],
                        as_dict=True,
                    )
                    if task_data:
                        actionable["task_employee_name"] = (
                            frappe.db.get_value(
                                "Employee",
                                task_data["custom_employee"],
                                "employee_name",
                            )
                            if task_data["custom_employee"]
                            else None
                        )
                        actionable["exp_end_date"] = task_data["exp_end_date"]

            meeting["meeting_company_representative"] = frappe.get_all(
                "Meeting Company Representative",
                filters={"parent": meeting["name"]},
                fields=["participate_type", "participate", "participate_name"],
            )

            meeting["meeting_party_representative"] = frappe.get_all(
                "Meeting Party Representative",
                filters={"parent": meeting["name"]},
                fields=["contact", "designation", "mobile_no", "email_id"],
            )

            if meeting.get("meeting_address"):
                address = frappe.get_value(
                    "Address",
                    meeting["meeting_address"],
                    [
                        "address_title",
                        "address_line1",
                        "address_line2",
                        "city",
                        "state",
                        "pincode",
                        "country",
                    ],
                    as_dict=True,
                )
                meeting["address_details"] = address if address else {}

            meeting["attachments"] = frappe.get_all(
                "File",
                filters={
                    "attached_to_doctype": "Meeting",
                    "attached_to_name": meeting["name"],
                },
                fields=["file_name", "file_url"],
            )

            meeting["email"] = frappe.get_all(
                "Communication",
                filters={
                    "reference_doctype": "Meeting",
                    "reference_name": meeting["name"],
                },
                fields=[
                    "sent_or_received",
                    "subject",
                    "email_account",
                    "communication_date",
                ],
            )

            if meeting.get("email_content"):
                meeting["email_content"] = clean_text(meeting["email_content"])

        return {"status": "success", "data": meetings}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Meeting Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def get_pre_meeting(meeting_id=None, isTeam=None, limit=None ,start_date=None, end_date=None):

    try:
        filters = {}
        if meeting_id:
            filters["name"] = meeting_id

        employee = logged_in_user_details(user_id=frappe.session.user).get("employee")

        if isTeam == "Self":
            filters["employee"] = employee

        # Team: customize this block if you have a team structure
        if isTeam == "Team":
            # Get all employees under this manager (excluding self)
            team_employees = get_nested_team_members(employee)
            team_employees = [emp for emp in team_employees if emp != employee]  # exclude self
            if team_employees:
                filters["employee"] = ["in", team_employees]
            else:
                return {"status": "error", "message": "No team members found"}
            
        if start_date and end_date:
            filters["meeting_from"] = ["between", [start_date, end_date]]

        meetings = frappe.get_all(
            "Pre Meeting",
            filters=filters,
            fields=[
                "name",
                "pre_meeting_agenda",
                "party_type",
                "reference_name",
                "party",
                "meeting_type",
                "meeting_source",
                "meeting_from",
                "meeting_to",
                "meeting_arranged_by",
                "contact",
                "meeting_address",
                "contact_person_name",
                "mobile_no",
                "email_id",
                "meeting_location",
                "company",
                "organisation",
                "meeting_schedule",
                "virtual_id"
            ],
            limit=limit,
            order_by="name DESC",
        )

        if not meetings:
            return {"status": "error", "message": "No pre meeting found"}

        for meeting in meetings:
            if meeting.get("meeting_arranged_by"):
                meeting["full_name"] = frappe.get_value(
                    "User", meeting["meeting_arranged_by"], "full_name"
                )

        for meeting in meetings:
            meeting["meeting_agendas"] = frappe.get_all(
                "Pre Meeting Agenda",
                filters={"parent": meeting["name"]},
                fields=["meeting_agenda", "discussion", "date"],
            )

            meeting["shared_users"] = frappe.get_all(
                "DocShare",
                filters={"share_doctype": "Pre Meeting", "share_name": meeting["name"]},
                fields=["user"],
            )

            if meeting.get("meeting_address"):
                address = frappe.get_value(
                    "Address",
                    meeting["meeting_address"],
                    [
                        "address_title",
                        "address_line1",
                        "address_line2",
                        "city",
                        "state",
                        "pincode",
                        "country",
                    ],
                    as_dict=True,
                )
                meeting["address_details"] = address if address else {}

            meeting["attachments"] = frappe.get_all(
                "File",
                filters={
                    "attached_to_doctype": "Pre Meeting",
                    "attached_to_name": meeting["name"],
                },
                fields=["file_name", "file_url"],
            )

        return {"status": "success", "data": meetings}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Pre Meeting Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def update_meeting(
    meeting_id,
    meeting_agenda=None,
    party_type=None,
    reference_name=None,
    party=None,
    meeting_type=None,
    meeting_source=None,
    meeting_from=None,
    meeting_to=None,
    meeting_arranged_by=None,
    contact_person=None,
    contact=None,
    mobile_no=None,
    email_id=None,
    meeting_address=None,
    workflow_state=None,
    meeting_status=None,
    meeting_location=None,
    email_template=None,
    contact_by=None,
    contact_date=None,
    email_content=None,
    email_cc_list=None,
    discussion=None,
    actionables=None,
    meeting_company_representative=None,
    meeting_party_representative=None,
    next_meeting_from=None,
    next_meeting_to=None,
    virtual_id = None,
    content_writer=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    pincode=None,
    country=None,
):
    try:
        if not meeting_id:
            return {
                "status": "error",
                "message": "Meeting ID is required to update the record.",
            }

        meeting = frappe.get_doc("Meeting", meeting_id)
        meeting.meeting_agenda = meeting_agenda or meeting.meeting_agenda
        meeting.party_type = party_type or meeting.party_type
        meeting.party = party or meeting.party
        meeting.reference_name = reference_name or meeting.reference_name
        meeting.contact_person = mobile_no or meeting.contact_person
        meeting.contact = contact or meeting.contact
        meeting.discussion = discussion or meeting.discussion
        meeting.mobile_no = mobile_no or meeting.mobile_no
        meeting.content_writer = content_writer or meeting.content_writer
        meeting.email_id = email_id or meeting.email_id
        meeting.meeting_type = meeting_type or meeting.meeting_type
        meeting.meeting_source = meeting_source or meeting.meeting_source
        meeting.meeting_from = meeting_from or meeting.meeting_from
        meeting.meeting_to = meeting_to or meeting.meeting_to
        meeting.meeting_arranged_by = meeting_arranged_by or meeting.meeting_arranged_by
        meeting.workflow_state = workflow_state or meeting.workflow_state
        meeting.meeting_status = meeting_status or meeting.meeting_status
        meeting.meeting_location = meeting_location or meeting.meeting_location
        meeting.email_template = email_template or meeting.email_template
        meeting.contact_by = contact_by or meeting.contact_by
        meeting.contact_date = contact_date or meeting.contact_date
        meeting.email_content = email_content or meeting.email_content
        meeting.meeting_address = meeting_address or meeting.meeting_address
        meeting.next_meeting_from = next_meeting_from or meeting.next_meeting_from
        meeting.next_meeting_to = next_meeting_to or meeting.next_meeting_to
        meeting.virtual_id = virtual_id or meeting.virtual_id

        email_cc_list = frappe.parse_json(email_cc_list) if email_cc_list else []
        actionables = frappe.parse_json(actionables) if actionables else []
        meeting_company_representative = (
            frappe.parse_json(meeting_company_representative)
            if meeting_company_representative
            else []
        )
        meeting_party_representative = (
            frappe.parse_json(meeting_party_representative)
            if meeting_party_representative
            else []
        )

        if email_cc_list:
            meeting.email_cc_list = []
            for email in email_cc_list:
                meeting.append("email_cc_list", {"cc": email.get("cc")})

        if actionables:
            meeting.actionables = []
            for agenda in actionables:
                meeting.append(
                    "actionables",
                    {
                        "meeting_agenda": agenda.get("meeting_agenda"),
                        "actionable": agenda.get("actionable"),
                        "conclusion": agenda.get("conclusion"),
                        "task_id": agenda.get("task_id"),
                        "date": agenda.get("date"),
                        "task_create_type": agenda.get("task_create_type"),
                        "meeting_id": agenda.get("meeting_id"),
                    },
                )

        if meeting_company_representative:
            meeting.meeting_company_representative = []
            for rep in meeting_company_representative:
                meeting.append(
                    "meeting_company_representative",
                    {
                        "participate_type": rep.get("participate_type"),
                        "participate": rep.get("participate"),
                    },
                )

        if meeting_party_representative:
            meeting.meeting_party_representative = []
            for rep in meeting_party_representative:
                meeting.append(
                    "meeting_party_representative", {"contact": rep.get("contact")}
                )

        meeting.save(ignore_permissions=True)
        frappe.db.commit()

        # Custom message based on workflow state
        message = "Meeting has been updated successfully."
        if workflow_state == "Start Meeting":
            message = "The meeting has started."
        elif workflow_state == "Meeting End":
            message = "The meeting has ended."
        elif workflow_state == "Approval Pending":
            message = "The meeting is awaiting approval."
        elif workflow_state == "Approved":
            message = "Meeting has been approved."
        elif workflow_state == "Rejected":
            message = "Meeting has been rejected."
        elif workflow_state == "Meeting Rescheduled":
            message = "Meeting has been rescheduled."

        return {"status": "success", "message": message}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Meeting Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def update_meeting_schedule(
    meeting_id,
    meeting_schedule_agenda=None,
    party_type=None,
    party=None,
    meeting_type=None,
    meeting_source=None,
    scheduled_from=None,
    reference_name=None,
    scheduled_to=None,
    meeting_arranged_by=None,
    contact=None,
    meeting_address=None,
    workflow_state=None,
    meeting_location=None,
    email_cc_list=None,
    meeting_agendas=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    pincode=None,
    country=None,
    contact_person_name=None,
    mobile_no=None,
    email_id=None,
    virtual_id =None
):
    try:
        if not meeting_id:
            return {
                "status": "error",
                "message": "Meeting ID is required to update the record.",
            }

        meeting = frappe.get_doc("Meeting Schedule", meeting_id)

        # Set all fields if passed
        meeting.meeting_schedule_agenda = (
            meeting_schedule_agenda or meeting.meeting_schedule_agenda
        )
        meeting.reference_name = reference_name or meeting.reference_name
        meeting.party_type = party_type or meeting.party_type
        meeting.party = party or meeting.party
        meeting.contact_person_name = contact_person_name or meeting.contact_person_name
        meeting.mobile_no = mobile_no or meeting.mobile_no
        meeting.email_id = email_id or meeting.email_id
        meeting.meeting_type = meeting_type or meeting.meeting_type
        meeting.meeting_source = meeting_source or meeting.meeting_source
        meeting.scheduled_from = scheduled_from or meeting.scheduled_from
        meeting.scheduled_to = scheduled_to or meeting.scheduled_to
        meeting.meeting_arranged_by = meeting_arranged_by or meeting.meeting_arranged_by
        meeting.contact = contact or meeting.contact
        meeting.workflow_state = workflow_state or meeting.workflow_state
        meeting.meeting_location = meeting_location or meeting.meeting_location
        meeting.meeting_address = meeting_address or meeting.meeting_address
        meeting.virtual_id = virtual_id or meeting.virtual_id

        email_cc_list = frappe.parse_json(email_cc_list) if email_cc_list else []
        meeting_agendas = frappe.parse_json(meeting_agendas) if meeting_agendas else []

        if email_cc_list:
            meeting.email_cc_list = []
            for email in email_cc_list:
                meeting.append("email_cc_list", {"cc": email.get("cc")})

        if meeting_agendas:
            meeting.meeting_agendas = []
            for agenda in meeting_agendas:
                meeting.append(
                    "meeting_agendas",
                    {
                        "meeting_agenda": agenda.get("meeting_agenda"),
                        "date": agenda.get("date"),
                    },
                )

        meeting.save(ignore_permissions=True)
        frappe.db.commit()

        # Custom message based on workflow state
        message = "Meeting Schedule has been updated successfully"
        if workflow_state == "Start Meeting":
            message = "The meeting has started."
        elif workflow_state == "Meeting End":
            message = "The meeting has ended."
        elif workflow_state == "Cancel Meeting":
            message = "The meeting has been cancelled."

        return {"status": "success", "message": message}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Meeting Schedule Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def update_pre_meeting(
    meeting_id,
    meeting_schedule=None,
    party_type=None,
    pre_meeting_agenda=None,
    reference_name=None,
    party=None,
    meeting_type=None,
    meeting_source=None,
    meeting_from=None,
    meeting_to=None,
    meeting_arranged_by=None,
    contact=None,
    meeting_address=None,
    meeting_location=None,
    meeting_agendas=None,
    address_line1=None,
    address_line2=None,
    city=None,
    state=None,
    pincode=None,
    country=None,
    contact_person_name=None,
    mobile_no=None,
    email_id=None,
    virtual_id =None
):
    try:
        if not meeting_id:
            return {
                "status": "error",
                "message": "Meeting ID is required to update the record.",
            }

        meeting = frappe.get_doc("Pre Meeting", meeting_id)
        meeting.pre_meeting_agenda = pre_meeting_agenda or meeting.pre_meeting_agenda
        # Updating meeting details
        meeting.meeting_schedule = meeting_schedule or meeting.meeting_schedule
        meeting.reference_name = reference_name or meeting.reference_name
        meeting.party_type = party_type or meeting.party_type
        meeting.contact_person_name = contact_person_name or meeting.contact_person_name
        meeting.mobile_no = mobile_no or meeting.mobile_no
        meeting.email_id = email_id or meeting.email_id
        meeting.party = party or meeting.party
        meeting.meeting_type = meeting_type or meeting.meeting_type
        meeting.meeting_source = meeting_source or meeting.meeting_source
        meeting.meeting_arranged_by = meeting_arranged_by or meeting.meeting_arranged_by
        meeting.contact = contact or meeting.contact
        meeting.virtual_id  =  virtual_id or meeting.virtual_id 

        meeting.meeting_location = meeting_location or meeting.meeting_location
        meeting.meeting_address = meeting_address or meeting.meeting_address

        # Handling Date Fields (if passed)
        if meeting_from:
            meeting.meeting_from = get_datetime(meeting_from)
        if meeting_to:
            meeting.meeting_to = get_datetime(meeting_to)

        # Handling Meeting Agendas
        meeting_agendas = frappe.parse_json(meeting_agendas) if meeting_agendas else []
        if meeting_agendas:
            meeting.set("meeting_agendas", [])
            for agenda in meeting_agendas:
                meeting.append(
                    "meeting_agendas",
                    {
                        "meeting_agenda": agenda.get("meeting_agenda"),
                        "discussion": agenda.get("discussion"),
                        "date": agenda.get("date"),
                    },
                )

        meeting.save(ignore_permissions=True)
        frappe.db.commit()

        return {"status": "success", "message": "Pre-meeting has been updated successfully."}

    except frappe.DoesNotExistError:
        return {"status": "error", "message": "Pre Meeting not found."}
    except frappe.ValidationError as e:
        return {"status": "error", "message": f"Validation failed: {str(e)}"}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Pre Meeting Error")
        return {"status": "error", "message": "An unexpected error occurred."}


@frappe.whitelist()
def manage_shared_users(meeting_name, users):
    try:
        if not frappe.db.exists("Pre Meeting", meeting_name):
            return {
                "status": "error",
                "message": f"Pre Meeting {meeting_name} not found",
            }

        users = frappe.parse_json(users)

        # Fetch full names of new users
        user_fullnames = {}
        for user in users:
            user_doc = frappe.get_doc("User", user)
            full_name = (
                user_doc.full_name
                or f"{user_doc.first_name or ''} {user_doc.last_name or ''}".strip()
                or user
            )
            user_fullnames[user] = full_name

        # Get existing shared users
        existing_users = frappe.get_all(
            "DocShare",
            filters={"share_doctype": "Pre Meeting", "share_name": meeting_name},
            pluck="user",
        )

        # Remove old shares
        for user in existing_users:
            frappe.share.remove(doctype="Pre Meeting", name=meeting_name, user=user)

        # Add new shares
        for user in users:
            frappe.share.add(
                doctype="Pre Meeting",
                name=meeting_name,
                user=user,
                write=1,
                share=1,
            )

        # 🔁 Update discussion in meeting_agendas
        doc = frappe.get_doc("Pre Meeting", meeting_name)
        current_names = list(user_fullnames.values())  # Full names of users to keep

        for row in doc.meeting_agendas:
            existing_lines = (row.discussion or "").split("\n")
            user_note_map = {}

            for line in existing_lines:
                if ":-" in line:
                    user, _, text = line.partition(":-")
                    user = user.strip()
                    user_note_map[user] = text.strip()

            # Rebuild discussion with current shared users only
            new_discussion_lines = []
            for full_name in current_names:
                note = user_note_map.get(full_name, "")
                new_discussion_lines.append(
                    f"{full_name} :-{(' ' + note) if note else ''}"
                )

            row.db_set(
                "discussion", "\n".join(new_discussion_lines), update_modified=False
            )

        frappe.db.commit()

        return {
            "status": "success",
            "message": f"The Meeting {meeting_name} has been successfully shared with Employee .",
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Manage Shared Users Error")
        return {"status": "error", "message": str(e)}


# Add Template Api
@frappe.whitelist()
def Add_template(docname, email_template):
    doc = frappe.get_doc("Meeting", docname)

    template = frappe.get_doc("Email Template", email_template)

    email_content = template.response

    email_content = email_content.replace(
        "{{ meeting_from }}",
        doc.meeting_from.strftime("%Y-%m-%d %H:%M:%S") if doc.meeting_from else "",
    )

    email_content = email_content.replace(
        "{{ meeting_to }}",
        doc.meeting_to.strftime("%Y-%m-%d %H:%M:%S") if doc.meeting_to else "",
    )

    email_content = email_content.replace(
        "{{ contact_date }}",
        doc.contact_date.strftime("%Y-%m-%d") if doc.contact_date else "",
    )

    email_content = email_content.replace(
        "{{ contact_person }}", doc.contact_person or ""
    )
    meeting_details = (
        get_address_message(doc.meeting_address)
        if doc.meeting_address
        else "No address details available."
    )
    email_content = email_content.replace("{{ address_display }}", meeting_details)

    email_content = email_content.replace("{{ discussion }}", doc.discussion or "")
    email_content = email_content.replace(
        "{{ organisation }}", doc.organisation or doc.contact or ""
    )

    email_content = email_content.replace(
        "{{ representative.participate_name }}",
        get_representative_names(
            doc.meeting_company_representative, "participate_name"
        ),
    )

    email_content = email_content.replace(
        "{{ representative.full_name }}",
        get_representative_names(doc.meeting_party_representative, "full_name"),
    )

    email_content = re.sub(r"{{.*?}}", "", email_content)

    email_content = re.sub(r"{%.*?for.*?%}", "", email_content)
    email_content = re.sub(r"{%.*?endfor.*?%}", "", email_content)

    # return email_content
    return clean_text(email_content)


def get_representative_names(representatives, field):
    """Helper function to get names/contacts of representatives, comma separated and new line"""
    if representatives:
        return ",\n".join(
            [getattr(rep, field) for rep in representatives if getattr(rep, field)]
        )
    return ""


# send Mail
@frappe.whitelist()
def send_mail(doc, email_account=None, Doctype=None):
    try:
        if not Doctype:
            frappe.throw(_("Please provide a valid Doctype."))

        meeting_doc = frappe.get_doc(Doctype, doc)

        if not meeting_doc.email_id:
            frappe.throw(_("Please enter an email ID."))

        if not email_account:
            frappe.throw(_("Please select an Email Account."))

        email_account_doc = frappe.get_doc("Email Account", email_account)
        default_sender = email_account_doc.email_id
        default_sender_name = email_account_doc.name

        CRLF = "\r\n"

        doctype_fields = {
            "Meeting Schedule": {
                "start_field": "scheduled_from",
                "end_field": "scheduled_to",
                "content_field": "invitation_message",
            },
            "Meeting": {
                "start_field": "meeting_from",
                "end_field": "meeting_to",
                "content_field": "email_content",
            },
        }

        if Doctype not in doctype_fields:
            frappe.throw(_("Unsupported Doctype: {0}").format(Doctype))

        fields = doctype_fields[Doctype]

        dtstamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        dtstart = get_datetime(getattr(meeting_doc, fields["start_field"])).strftime("%Y%m%dT%H%M%S")
        dtend = get_datetime(getattr(meeting_doc, fields["end_field"])).strftime("%Y%m%dT%H%M%S")

        attendees = [meeting_doc.email_id]
        cc = [entry.cc for entry in getattr(meeting_doc, "email_cc_list", []) if entry.cc]

        if Doctype == "Meeting":
            for row in meeting_doc.meeting_party_representative:
                attendees.append(row.email_id)

            base_url = get_url()

            # Get the HTML content from the correct field (replace 'email_content' with the actual field name)
            html_content = getattr(meeting_doc, fields["content_field"])

            # Use BeautifulSoup to update <img src> attributes
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html_content, "html.parser")
            for img in soup.find_all("img"):
                if img.get("src") and img["src"].startswith("/files/"):
                    img["src"] = base_url + img["src"]

            # Replace the content field with updated HTML
            setattr(meeting_doc, fields["content_field"], str(soup))

        subject = "Scheduled Meeting on %s" % get_datetime(getattr(meeting_doc, fields["start_field"])).strftime("%A %d-%b-%Y")

        attendee_str = "".join([
            f"ATTENDEE;CUTYPE=INDIVIDUAL;ROLE=REQ-PARTICIPANT;PARTSTAT=NEEDS-ACTION;RSVP=TRUE{CRLF}"
            f" ;CN={att};X-NUM-GUESTS=0:mailto:{att}{CRLF}"
            for att in attendees
        ])

        ical = (
            "BEGIN:VCALENDAR" + CRLF
            + "PRODID:-//Google Inc//Google Calendar 70.9054//EN" + CRLF
            + "VERSION:2.0" + CRLF
            + "CALSCALE:GREGORIAN" + CRLF
            + "METHOD:REQUEST" + CRLF
            + "BEGIN:VEVENT" + CRLF
            + f"DTSTART:{dtstart}" + CRLF
            + f"DTEND:{dtend}" + CRLF
            + f"DTSTAMP:{dtstamp}" + CRLF
            + f"ORGANIZER;CN={default_sender}:mailto:{default_sender}" + CRLF
            + "UID:FIXMEUID" + dtstamp + CRLF
            + attendee_str
            + f"CREATED:{dtstamp}" + CRLF
            + "LAST-MODIFIED:" + dtstamp + CRLF
            + "LOCATION:" + CRLF
            + "SEQUENCE:0" + CRLF
            + "STATUS:CONFIRMED" + CRLF
            + f"SUMMARY:{subject}" + CRLF
            + "TRANSP:OPAQUE" + CRLF
            + "END:VEVENT" + CRLF
            + "END:VCALENDAR" + CRLF
        )

        msg = MIMEMultipart("alternative")
        msg["Reply-To"] = default_sender
        msg["Date"] = formatdate(localtime=True)
        msg["Subject"] = subject
        msg["From"] = default_sender
        msg["To"] = ",".join(attendees)
        msg["Cc"] = ",".join(cc)
        msg.add_header("Content-class", "urn:content-classes:calendarmessage")

        email_body = MIMEText(getattr(meeting_doc, fields["content_field"]), "html")
        msg.attach(email_body)

        ical_atch = MIMEBase("text", "calendar", **{"method": "REQUEST", "name": "invite.ics"})
        ical_atch.set_payload(ical)
        encoders.encode_base64(ical_atch)
        ical_atch.add_header("Content-class", "urn:content-classes:calendarmessage")
        ical_atch.add_header("Content-Disposition", 'attachment; filename="invite.ics"')
        msg.attach(ical_atch)

        password = get_decrypted_password(email_account_doc.doctype, email_account_doc.name, "password")
        smtpserver = SMTPServer(
            server=email_account_doc.smtp_server,
            login=email_account_doc.email_id,
            password=password,
            port=email_account_doc.smtp_port,
            use_ssl=email_account_doc.use_ssl_for_outgoing,
            use_tls=email_account_doc.use_tls,
        )

        smtpserver.session.sendmail(default_sender, [meeting_doc.email_id] + cc, msg.as_string())

        # Create Communication record
        comm = frappe.new_doc("Communication")
        comm.subject = subject
        comm.communication_medium = "Email"
        comm.sender = default_sender
        comm.recipients = meeting_doc.email_id
        comm.cc = ",".join(cc)
        comm.content = getattr(meeting_doc, fields["content_field"])
        comm.communication_type = "Communication"
        comm.status = "Linked"
        comm.sent_or_received = "Sent"
        comm.sender_full_name = get_user_fullname(frappe.session.user)
        comm.reference_doctype = meeting_doc.doctype
        comm.reference_name = meeting_doc.name
        comm.reference_owner = frappe.session.user
        comm.user = frappe.session.user
        comm.email_account = default_sender_name
        comm.save(ignore_permissions=True)

        frappe.db.commit()
        return {"status": "success", "message": "Mail Sent Successfully"}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Mail Send Error")
        return {"status": "error", "message": str(e)}



@frappe.whitelist()
def get_address_message(meeting_address):
    # Fetch the address details using the get_address_display function
    address_message = get_address_display(meeting_address)

    if not address_message:
        # If no address found, return a default message
        address_message = "No address details available."

    return address_message



@frappe.whitelist()
def count_meetings_by_status(status, isTeam=None):
    def get_employee_filter():
        employee_id = logged_in_user_details(user_id=frappe.session.user).get("employee")
        if isTeam == "Team":
            team_employees = get_nested_team_members(employee_id)
            team_employees = [emp for emp in team_employees if emp != employee_id]  # exclude self
            return ["in", team_employees]
        return ["=", employee_id]

    def get_count_response(doctype, filters, route_options=None, route_name=None):
        count = frappe.db.count(doctype, filters)
        return {
            "value": count,
            "route_options": route_options or filters,
            "route": [route_name or doctype.lower().replace(" ", "-")],
        }

    employee_filter = get_employee_filter()
    employee_id = logged_in_user_details(user_id=frappe.session.user).get("employee")

    # Fixed workflow status mappings
    meeting_workflow_map = {
        "Meeting End": "Meeting",
        "Start Meeting": "Meeting",
        "Approval Pending": "Meeting",
        "Approved": "Meeting",
        "Rejected": "Meeting",
        "Rescheduled": "Meeting",
        "Cancel Meeting": "Meeting Schedule",
    }

    if status in meeting_workflow_map:
        doctype = meeting_workflow_map[status]
        workflow_status = "Meeting Rescheduled" if status == "Rescheduled" else status
        filters = {"workflow_state": workflow_status, "employee": employee_filter}
        return get_count_response(doctype, filters)

    if status in ["Open", "Close"]:
        filters = {"meeting_status": status, "employee": employee_filter}
        return get_count_response("Meeting", filters)

    if status == "This Week":
        today = getdate(nowdate())
        start_date = today - timedelta(days=today.weekday())
        end_date = start_date + timedelta(days=6)
        filters = {
            "employee": employee_filter,
            "workflow_state": "Scheduled",
            "scheduled_from": ["between", [start_date, end_date]],
        }
        return get_count_response("Meeting Schedule", filters)

    elif status in ["Today", "Tomorrow"]:
        base_date = getdate(nowdate())
        if status == "Tomorrow":
            base_date = add_days(base_date, 1)
        start_date = datetime.combine(base_date, datetime.min.time())
        end_date = start_date + timedelta(days=1)
        filters = {
            "employee": employee_filter,
            "workflow_state": "Scheduled",
            "scheduled_from": ["between", [start_date, end_date]],
        }
        return get_count_response("Meeting Schedule", filters)

    elif status == "Upcoming Week":
        today = getdate(nowdate())
        start_date = today + timedelta(days=(7 - today.weekday()))
        end_date = start_date + timedelta(days=6)
        filters = {
            "employee": employee_filter,
            "workflow_state": "Scheduled",
            "scheduled_from": ["between", [start_date, end_date]],
        }
        return get_count_response("Meeting Schedule", filters)

    elif status == "This Month":
        start_date = get_first_day(nowdate())
        end_date = get_last_day(nowdate())
        filters = {
            "employee": employee_filter,
            "workflow_state": "Scheduled",
            "scheduled_from": ["between", [start_date, end_date]],
        }
        return get_count_response("Meeting Schedule", filters)

    else:
        frappe.throw(
            "Invalid status. Supported: 'Open', 'Close', 'Meeting End', 'Start Meeting', "
            "'Approval Pending', 'Approved', 'Rejected', 'Rescheduled', 'Cancel Meeting', "
            "'This Week', 'Today', 'Tomorrow', 'Upcoming Week', 'This Month'."
        )


@frappe.whitelist()
def user_with_content_writer_role():
    """
    Fetch users who have the 'Content Writer' role assigned.
    """
    users = frappe.get_all(
        "User", filters={"enabled": 1}, fields=["name", "full_name", "email"]
    )

    users_with_task_approval_role = []
    for user in users:
        roles = frappe.get_roles(user["name"])
        if "Content Writer" in roles:
            users_with_task_approval_role.append(
                {
                    "user_id": user["name"],
                    "full_name": user["full_name"],
                }
            )

    return users_with_task_approval_role


@frappe.whitelist(allow_guest=True)
def create_meeting_participant(participate_name, mobile_no, email_id, company_name):
    """Create a new Meeting Participant record."""
    if frappe.db.exists("Meeting Participant", {"email_id": email_id}):
        return {
            "status": "error",
            "message": "Participant with this email already exists",
        }

    doc = frappe.get_doc(
        {
            "doctype": "Meeting Participant",
            "participate_name": participate_name,
            "mobile_no": mobile_no,
            "email_id": email_id,
            "company_name": company_name,
        }
    )
    doc.insert(ignore_permissions=True)
    return {"status": "success", "message": "Participant created", "name": doc.name}


@frappe.whitelist(allow_guest=True)
def update_meeting_participant(
    participant_id,
    participate_name=None,
    mobile_no=None,
    email_id=None,
    company_name=None,
):
    """Update an existing Meeting Participant based on the participant ID (name field)."""

    if not frappe.db.exists("Meeting Participant", participant_id):
        return {"status": "error", "message": "Participant not found"}

    doc = frappe.get_doc("Meeting Participant", participant_id)

    if participate_name:
        doc.participate_name = participate_name
    if mobile_no:
        doc.mobile_no = mobile_no
    if email_id:
        doc.email_id = email_id
    if company_name:
        doc.company_name = company_name

    doc.save(ignore_permissions=True)
    return {"status": "success", "message": "Participant updated", "name": doc.name}


@frappe.whitelist(allow_guest=True)
def get_meeting_participant(participant_id=None, limit=None):
    """Retrieve Meeting Participant details along with address and contacts."""
    filters = {}
    if participant_id:
        filters["name"] = participant_id

    participants = frappe.get_all(
        "Meeting Participant",
        filters=filters,
        fields=["name", "participate_name", "mobile_no", "email_id", "company_name"],
        limit_page_length=limit,
        order_by="creation DESC",
    )

    for participant in participants:
        address, contacts = get_address_and_contacts(participant["name"])
        participant["address"] = address
        participant["contacts"] = contacts

    return {"status": "success", "participants": participants}


def get_address_and_contacts(participant_id):
    """Fetch address and contact details linked to the Meeting Participant."""

    address = frappe.get_all(
        "Address",
        {"link_doctype": "Meeting Participant", "link_name": participant_id},
        [
            "name",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "country",
            "pincode",
        ],
    )

    contacts = frappe.get_all(
        "Contact",
        filters={"link_doctype": "Meeting Participant", "link_name": participant_id},
        fields=["name", "full_name", "email_id", "mobile_no", "company_name"],
    )

    return address if address else {}, contacts if contacts else []


def get_nested_team_members(manager_id):
    team_members = set()

    def fetch_subordinates(emp_id):
        subordinates = frappe.get_all(
            "Employee",
            filters={"reports_to": emp_id, "status": "Active"},
            pluck="name"
        )
        for sub_emp in subordinates:
            if sub_emp not in team_members:
                team_members.add(sub_emp)
                fetch_subordinates(sub_emp)  # Recursive

    fetch_subordinates(manager_id)
    return list(team_members)