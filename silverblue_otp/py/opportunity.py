import frappe
from bs4 import BeautifulSoup
import frappe.utils
from frappe import request
from frappe.utils.file_manager import save_file
from silverblue_otp.py.imageUpload import lead_files
from collections import defaultdict
import datetime
from silverblue_otp.utils.commonAPIs import get_creation_date_filter
from silverblue_otp.py.imageUpload import upload_file_to_bucket


@frappe.whitelist(allow_guest=True)
def create_opportunity(
    Opportunity_From=None,
    Opportunity_Type=None,
    Sales_Stage=None,
    party_name=None,
    Source=None,
    Expected_Closing_Date=None,
    Status=None,
    Opportunity_Owner=None,
    Probability=None,
    Lead_Group=None,
    No_of_Employees=None,
    Industry=None,
    Annual_Revenue=None,
    Market_Segment=None,
    Website=None,
    City=None,
    State=None,
    Country=None,
    Territory=None,
    Contact_Person=None,
    Job_Title=None,
    Contact_Email=None,
    Contact_Mobile=None,
    Whatsapp_Number=None,
    Address_Line_1=None,
    Address_Line_2=None,
    Address_City=None,
    Address_State=None,
    Address_Pincode=None,
):
    try:
        # 1. Create Opportunity
        opportunity = frappe.get_doc(
            {
                "doctype": "Opportunity",
                "opportunity_from": Opportunity_From,
                "opportunity_type": Opportunity_Type,
                "sales_stage": Sales_Stage,
                "party_name": party_name,
                "source": Source,
                "expected_closing": Expected_Closing_Date,
                "status": Status,
                "opportunity_owner": Opportunity_Owner,
                "probability": Probability,
                "lead_group": Lead_Group,
                "organization_size": No_of_Employees,
                "industry": Industry,
                "annual_revenue": Annual_Revenue,
                "market_segment": Market_Segment,
                "website": Website,
                "city": City,
                "state": State,
                "country": Country,
                "territory": Territory,
            }
        )
        opportunity.insert()
        opportunity_name = opportunity.name

        # 2. Create Contact
        contact = frappe.get_doc(
            {
                "doctype": "Contact",
                "first_name": Contact_Person,
                "designation": Job_Title,
                "links": [
                    {"link_doctype": "Opportunity", "link_name": opportunity_name}
                ],
                "email_ids": [{"email_id": Contact_Email, "is_primary": 1}],
                "phone_nos": [
                    {"phone": Contact_Mobile, "is_primary_mobile_no": 1},
                    {"phone": Whatsapp_Number, "is_primary_phone": 1},
                ],
            }
        )
        contact.insert()

        # 3. Create Address
        address = frappe.get_doc(
            {
                "doctype": "Address",
                "address_title": Contact_Person,
                "address_line1": Address_Line_1,
                "address_line2": Address_Line_2,
                "city": Address_City,
                "state": Address_State,
                "pincode": Address_Pincode,
                "links": [
                    {"link_doctype": "Opportunity", "link_name": opportunity_name}
                ],
            }
        )
        address.insert()

        return f"Opportunity {opportunity_name} created successfully with linked Contact and Address."

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Opportunity Task Error")
        return f"An error occurred: {str(e)}"


@frappe.whitelist(allow_guest=True)
def update_opportunity(
    opportunity_id,
    Opportunity_From=None,
    Opportunity_Type=None,
    Sales_Stage=None,
    party_name=None,
    Source=None,
    Expected_Closing_Date=None,
    Status=None,
    Opportunity_Owner=None,
    Probability=None,
    Lead_Group=None,
    No_of_Employees=None,
    Industry=None,
    Annual_Revenue=None,
    Market_Segment=None,
    Website=None,
    City=None,
    State=None,
    Country=None,
    Territory=None,
):
    try:
        if not opportunity_id:
            return {"status": "error", "message": "Missing required opportunity Id"}

        # Load Opportunity
        opportunity = frappe.get_doc("Opportunity", opportunity_id)

        # Update fields only if values are provided
        if Opportunity_From is not None:
            opportunity.opportunity_from = Opportunity_From

        if Opportunity_Type is not None:
            opportunity.opportunity_type = Opportunity_Type

        if Sales_Stage is not None:
            opportunity.sales_stage = Sales_Stage

        if party_name is not None:
            opportunity.party_name = (
                party_name  # Assuming this is for 'party_name' party type
            )

        if Source is not None:
            opportunity.source = Source

        if Expected_Closing_Date is not None:
            opportunity.expected_closing = Expected_Closing_Date

        if Status is not None:
            opportunity.status = Status

        if Opportunity_Owner is not None:
            opportunity.opportunity_owner = Opportunity_Owner

        if Probability is not None:
            opportunity.probability = Probability

        if Lead_Group is not None:
            opportunity.lead_group = Lead_Group

        if No_of_Employees is not None:
            opportunity.number_of_employees = No_of_Employees

        if Industry is not None:
            opportunity.industry = Industry

        if Annual_Revenue is not None:
            opportunity.annual_revenue = Annual_Revenue

        if Market_Segment is not None:
            opportunity.market_segment = Market_Segment

        if Website is not None:
            opportunity.website = Website

        if City is not None:
            opportunity.city = City

        if State is not None:
            opportunity.state = State

        if Country is not None:
            opportunity.country = Country

        if Territory is not None:
            opportunity.territory = Territory

        opportunity.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": f"Opportunity {opportunity_id} updated successfully.",
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "update_opportunity_error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def get_opportunity(
    name=None, limit=None, company=None, contact_mobile=None, party_name=None
):
    try:
        filters = {}

        if name:
            filters["name"] = name
        if contact_mobile:
            filters["contact_mobile"] = ["like", f"%{contact_mobile}%"]
        if company:
            filters["company"] = ["like", f"%{company}%"]
        if party_name:
            filters["party_name"] = ["like", f"%{party_name}%"]

        opportunity_data = frappe.db.get_list(
            "Opportunity", filters=filters, fields=["*"], limit=limit
        )

        return {
            "status": "success",
            "count": len(opportunity_data),
            "data": opportunity_data,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Opportunity Request Error")
        return {"status": "error", "message": str(e)}
