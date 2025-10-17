import frappe, folium, uuid, os, mimetypes, calendar, re
from frappe.utils import getdate, nowdate
from datetime import timedelta  # Import timedelta here
from frappe.utils import getdate
from frappe import _
from datetime import datetime
from frappe.utils import get_first_day, get_last_day, today, add_days
from botocore.exceptions import NoCredentialsError
from silverblue_otp.awsBucket.configurations import s3, bucket_name, aws_region
from silverblue_otp.utils.commonAPIs import logged_in_user_details


def authenticate_user(api_key, api_secret):
    user = frappe.get_doc("User", {"api_key": api_key})
    if user and user.api_secret == api_secret:
        return True
    return False


@frappe.whitelist(allow_guest=True)
def get_leave_applications(
    user_email, status="all", from_date=None, to_date=None, leave_type=None, type="Self"
):
    employee = frappe.get_value("Employee", {"user_id": user_email}, "name")
    filters = {"employee": employee}
    if status != "all":
        filters["status"] = status
    if from_date:
        filters["from_date"] = [">=", from_date]
    if to_date:
        filters["to_date"] = ["<=", to_date]
    if leave_type:
        filters["leave_type"] = leave_type
    if type == "Self":
        leave_applications = frappe.get_list(
            "Leave Application",
            filters=filters,
            fields=[
                "name",
                "employee",
                "employee_name",
                "status",
                "from_date",
                "to_date",
                "leave_type",
                "total_leave_days",
                "description",
                "half_day",
                "custom_first_half",
                "custom_second_half",
            ],
        )
        return leave_applications
    elif type == "Team":
        employee_doc = frappe.get_list(
            "Employee", filters={"leave_approver": user_email}, fields=["name"]
        )
        employee_ids = [emp["name"] for emp in employee_doc]
        if employee_ids:
            filters["employee"] = ["in", employee_ids]
        leave_applications = frappe.get_list(
            "Leave Application",
            filters=filters,
            fields=[
                "name",
                "employee",
                "employee_name",
                "status",
                "from_date",
                "to_date",
                "leave_type",
                "total_leave_days",
                "description",
                "half_day",
                "custom_first_half",
                "custom_second_half",
            ],
        )
        return leave_applications


@frappe.whitelist(allow_guest=True)
def get_month_leave(user_email, status="all", leave_type=None):
    employee = frappe.get_value("Employee", {"user_id": user_email}, "name")

    if employee:
        filters = {"employee": employee}

        current_date = today()

        from_date = get_first_day(current_date)
        to_date = get_last_day(current_date)

        filters["from_date"] = [">=", from_date]
        filters["to_date"] = ["<=", to_date]

        if status != "all":
            filters["status"] = status
        if leave_type:
            filters["leave_type"] = leave_type

        leave_applications = frappe.get_all(
            "Leave Application",
            filters=filters,
            fields=[
                "name",
                "employee",
                "status",
                "from_date",
                "to_date",
                "leave_type",
                "custom_first_half",
                "custom_second_half",
            ],
        )
        return leave_applications
    else:
        return {"message": "No employee record found for the logged-in user."}


@frappe.whitelist(allow_guest=True)
def get_leave_types():
    leave_types = frappe.get_all(
        "Leave Type",
        fields=["name", "leave_type_name"],  # Adjust fields as needed
    )

    return [
        {"value": leave_type.name, "label": leave_type.leave_type_name}
        for leave_type in leave_types
    ]


@frappe.whitelist(allow_guest=True)
def get_leave_approver(employee):
    employee_doc = frappe.get_doc("Employee", employee)

    leave_approver = employee_doc.leave_approver

    if leave_approver:
        return {"approver": leave_approver}
    else:
        return {"error": _("Leave approver not found")}


@frappe.whitelist(allow_guest=True)
def create_leave_application(
    user_id,
    leave_type,
    from_date,
    to_date,
    status="Open",
    half_day=0,
    custom_first_half=0,
    custom_second_half=0,
    description=None,
):
    try:
        from datetime import datetime

        from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
        to_date = datetime.strptime(to_date, "%Y-%m-%d").date()

        employee = frappe.get_value("Employee", {"user_id": user_id}, "name")

        if not employee:
            return {
                "status": "error",
                "message": "Employee not found for the given user ID.",
            }

        employee_doc = frappe.get_doc("Employee", employee)
        leave_approver = employee_doc.leave_approver

        leave_application = frappe.get_doc(
            {
                "doctype": "Leave Application",
                "employee": employee,
                "leave_type": leave_type,
                "from_date": from_date,
                "to_date": to_date,
                "status": status,
                "leave_approver": leave_approver,
                "half_day": half_day,
                "custom_first_half": custom_first_half,
                "custom_second_half": custom_second_half,
                "description": description,
            }
        )

        leave_application.insert()
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Leave application created successfully.",
            "name": leave_application.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Leave Application Error")
        return {
            "status": "error",
            "message": "Failed to create leave application. Please check the input data and try again.",
            "error": str(e),
        }


@frappe.whitelist(allow_guest=True)
def submit_leave_application(application_name):
    user_id = frappe.session.user
    leave_application = frappe.get_doc("Leave Application", application_name)
    if leave_application.leave_approver == user_id:
        leave_application.submit()

        frappe.msgprint(_("Leave application submitted successfully."), alert=True)

        return {
            "message": "Leave application submitted successfully.",
            "name": leave_application.name,
        }
    else:
        frappe.throw(_("You are not the leave approver for this application."))


@frappe.whitelist(allow_guest=True)
def update_leave_application(
    application_name,
    leave_type=None,
    from_date=None,
    to_date=None,
    status=None,
    half_day=None,
    custom_first_half=None,
    custom_second_half=None,
    description=None,
):
    try:
        leave_application = frappe.get_doc("Leave Application", application_name)

        if not leave_application:
            return {"status": "error", "message": "Leave application not found."}

        leave_allocation = frappe.get_all(
            "Leave Allocation",
            filters={
                "employee": leave_application.employee,
                # "leave_type": leave_application.leave_type,
            },
            fields=["from_date", "to_date"],
        )

        if not leave_allocation:
            return {
                "status": "error",
                "message": "Leave allocation not found. Please check and try again.",
            }

        allocation = leave_allocation[0]
        allocation_from_date = allocation.from_date
        allocation_to_date = allocation.to_date

        if from_date:
            from_date = getdate(from_date)
        if to_date:
            to_date = getdate(to_date)

        if from_date and to_date:
            if not (allocation_from_date <= from_date <= allocation_to_date) or not (
                allocation_from_date <= to_date <= allocation_to_date
            ):
                frappe.throw(
                    "Application period cannot be outside the leave allocation period."
                )

        if leave_type:
            leave_application.leave_type = leave_type
        if description:
            leave_application.description = description
        if from_date:
            leave_application.from_date = from_date
        if to_date:
            leave_application.to_date = to_date
        if status:
            leave_application.status = status
        if half_day is not None:
            leave_application.half_day = half_day
        if custom_first_half is not None:
            leave_application.custom_first_half = custom_first_half
        if custom_second_half is not None:
            leave_application.custom_second_half = custom_second_half

        leave_application.save()
        frappe.db.commit()

        return {
            "status": "success",
            "message": "Leave application updated successfully.",
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Leave Application Update Error")
        return {
            "status": "error",
            "message": "Failed to update the leave application. Please try again.",
            "error": str(e),
        }


@frappe.whitelist(allow_guest=True)
def approve_leave_application(application_name, employee_id, approved="Approved"):
    leave_application = frappe.get_doc("Leave Application", application_name)

    if not leave_application:
        return {"message": "Leave application not found."}

    employee_doc = frappe.get_doc("Employee", employee_id)
    if not employee_doc:
        return {"message": "Employee not found."}

    leave_approver_from_application = leave_application.get("leave_approver")
    if frappe.session.user != leave_approver_from_application:
        return {"message": "You are not authorized to approve this leave application."}

    if approved == "Approved":
        leave_application.status = "Approved"
        leave_application.submit()
    elif approved == "Rejected":
        leave_application.status = "Rejected"
        leave_application.submit()
    elif approved == "Cancelled":
        leave_application.status = "Cancelled"
        leave_application.save()
    else:
        return {"message": "Invalid status provided."}

    return {"message": f"Leave application {leave_application.status} successfully."}


@frappe.whitelist(allow_guest=True)
def get_employee_details(user_email):
    country = frappe.db.get_single_value("System Settings", "country")
    employee = frappe.get_all(
        "Employee",
        filters={"user_id": user_email},
        fields=[
            "name",
            "status",
            "employee_name",
            "department",
            "gender",
            "date_of_birth",
            "date_of_joining",
            "blood_group",
            "company",
            "grade",
            "branch",
            "reports_to",
            "employment_type",
            "personal_email",
            "cell_number",
            "company_email",
            "designation",
            "custom_parent_email",
            "default_shift",
        ],
    )
 
    if not employee:
        return {"message": "No employee record found for the provided email."}
 
    employee = employee[0]
    employee_name = employee.get("name")
    territory_list = []
    vehical_info= {}
    loggedInSalesPerson = None


    driver = frappe.get_value("Driver", {"employee": employee_name}, "name")
 
    # Get current logged in sales person
    if frappe.db.get_value("Sales Person", {"employee": employee_name}, "name"):
        loggedInSalesPerson = frappe.call(
            "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
            sales_person_id=frappe.session.user,
        ).get("sales_person")
 
    # ----------------- Check today's working route territories -----------------
    from datetime import date
 
    if loggedInSalesPerson:
        today = date.today().isoformat()
 
        # 1. Get today's route allocations for salesperson
        today_routes = frappe.db.get_all(
            "Route Allocation",
            filters={
                "sales_person": loggedInSalesPerson,
                "date": today,
            },
            fields=["area", "status"]
        )
 
        # 2. Map area → status
        area_status_map = {r["area"]: r["status"] for r in today_routes}
 
        # 3. Get all assigned territories to salesperson (could be broader)
        assigned_territories = frappe.db.get_all(
            "Territory",
            filters={
                "territory_manager": loggedInSalesPerson,
                "custom_territory_type": "Area",
                "custom_country": country,
            },
            fields=["name", "territory_name"]
        )
 
        # 4. Merge with route status (or 'None' if not allocated today)
        territory_list = []
        for t in assigned_territories:
            t["route_status"] = area_status_map.get(t["name"], "")
            territory_list.append(t)
 
        # # 5. If still empty, show all area territories
        # if not territory_list:
        #     area_territories = frappe.db.get_all(
        #         "Territory", filters={"custom_territory_type": "Area", "custom_country": country}, fields=["name","territory_name"]
        #     )
        #     territory_list = [{"name": t["name"], "territory_name": t["territory_name"], "route_status": "None"} for t in area_territories]
 
 
    checkinRecords = frappe.db.get_list(
        "Employee Checkin",
        filters={"employee": employee_name, "creation": ["Timespan", "today"]},
        fields=["name", "log_type", "time"],
        order_by="creation desc",
    )
 
    isCheckedIn = checkinRecords[0]["log_type"] == "IN" if checkinRecords else False
    isAcknowledged = bool(checkinRecords)
    showPunchIn = False if len(checkinRecords) >= 4 else True
 
    checkInData = {}
    if checkinRecords:
        latest_checkin = checkinRecords[0]
        checkInData = {
            "log_type": latest_checkin["log_type"],
            "time": latest_checkin["time"].strftime("%H:%M:%S"),
            "attachments": frappe.db.get_value(
                "File",
                {
                    "attached_to_doctype": "Employee Checkin",
                    "attached_to_name": latest_checkin["name"],
                },
                "file_url",
            ),
        }
 
    photo = frappe.db.get_value("File", {"attached_to_name": employee_name}, "file_url")
    report_to_status = (
        "true"
        if frappe.get_all(
            "Employee", filters={"reports_to": employee_name}, fields=["name"]
        )
        else "false"
    )
    shift_type = frappe.db.get_value(
        "Shift Type", employee.default_shift, ["start_time", "end_time"], as_dict=True
    )
    vehical_name = frappe.get_value("Vehicle", {"employee": employee_name}, "name")
    
    if vehical_name:
        vehical_info= frappe.get_doc("Vehicle", vehical_name)



    return {
        "company_info": {
            "name": employee_name,
            "employee_name": employee.get("employee_name", "N/A"),
            "gender": employee.get("gender", "N/A"),
            "date_of_birth": employee.get("date_of_birth", "N/A"),
            "date_of_joining": employee.get("date_of_joining", "N/A"),
        },
        "employee_info": {
            "status": employee.get("status", "N/A"),
            "company": employee.get("company", "N/A"),
            "department": employee.get("department", "N/A"),
            "branch": employee.get("branch", "N/A"),
            "grade": employee.get("grade", "N/A"),
            "reports_to": employee.get("reports_to", "N/A"),
            "employment_type": employee.get("employment_type", "N/A"),
            "designation": employee.get("designation", "N/A"),
            "territory": territory_list,
            "driver": driver if driver else "N/A",
        },
        "contact_info": {
            "personal_email": employee.get("personal_email", "N/A"),
            "cell_number": employee.get("cell_number", "N/A"),
            "company_email": employee.get("company_email", "N/A"),
            "parent_email": employee.get("custom_parent_email", "N/A"),
            "parent_name": frappe.db.get_value("User", employee.get("custom_parent_email"), "full_name"),
        },
        "photo_url": (
            frappe.utils.get_url(photo)
            if photo
            else frappe.utils.get_url("/assets/frappe/images/ui/no_image.jpg")
        ),
        "shift_type": shift_type,
        "report_to_status": report_to_status,
        "is_checked_in": isCheckedIn,
        "check_in_data": checkInData,
        "isAcknowledged": isAcknowledged,
        "showPunchIn": showPunchIn,
        "vehical_info":{
            "name": vehical_name,
            "vehicle_number": vehical_info.get("vehicle_number", "N/A"),
            "make": vehical_info.get("make", "N/A"),
            "model":vehical_info.get("model","N/A"),
            "custom_vehicle_type":vehical_info.get("custom_vehicle_type","N/A"),
            "custom_brand_name":vehical_info.get("custom_brand_name","N/A"),
            "custom_vehicle_capacity":vehical_info.get("custom_vehicle_capacity","N/A"),
            "last_odometer":vehical_info.get("last_odometer","N/A"),
            "chassis_no":vehical_info.get("chassis_no","N/A"),
            "fuel_type":vehical_info.get("fuel_type","N/A"),
            "fuel_uom":vehical_info.get("uom","N/A"),
            "wheels":vehical_info.get("wheels","N/A"),    
            "vehical_colour":vehical_info.get("color","N/A"),
            "carbon_check_date":vehical_info.get("carbon_check_date","N/A"),
            "insurance_company":vehical_info.get("insurance_company","N/A"),
            "policy_no":vehical_info.get("policy_no","N/A"),
            "start_date":vehical_info.get("start_date","N/A"),
            "end_date":vehical_info.get("end_date","N/A"),
            "vehical_location":vehical_info.get("location","N/A")
 
        }
    }


@frappe.whitelist(allow_guest=True)
def upload_profile_photo(employee_name):
    if not frappe.session.user or frappe.session.user == "Guest":
        raise frappe.PermissionError(
            "You need to be logged in to upload a profile photo."
        )

    if not frappe.has_permission("Employee", doc=employee_name):
        raise frappe.PermissionError(
            "You do not have permission to update this employee record."
        )

    files = frappe.request.files
    if "file" not in files:
        frappe.throw(_("No file uploaded."))

    file = files["file"]
    content = file.stream.read()
    filename = file.filename
    filetype = mimetypes.guess_type(filename)[0]

    allowed_filetypes = ["image/jpeg", "image/png"]
    if filetype not in allowed_filetypes:
        frappe.throw(_("Only JPG and PNG files are allowed."))

    uploaded_file = frappe.get_doc(
        {
            "doctype": "File",
            "file_name": filename,
            "attached_to_doctype": "Employee",
            "attached_to_name": employee_name,
            "content": content,
            "is_private": 0,
        }
    ).save()

    frappe.db.set_value("Employee", employee_name, "image", uploaded_file.file_url)
    frappe.db.commit()

    full_url = frappe.utils.get_url(uploaded_file.file_url)

    return {
        "message": "Profile photo updated successfully.",
        "file_url": full_url,
    }


@frappe.whitelist(allow_guest=True)
def remove_profile_photo(employee_name):
    if not frappe.session.user or frappe.session.user == "Guest":
        raise frappe.PermissionError(
            "You need to be logged in to remove a profile photo."
        )

    if not frappe.has_permission("Employee", doc=employee_name):
        raise frappe.PermissionError(
            "You do not have permission to update this employee record."
        )

    photo_url = frappe.db.get_value("Employee", employee_name, "image")
    if not photo_url:
        return {"message": "No profile photo found to remove."}

    file = frappe.get_doc("File", {"file_url": photo_url})
    file.delete()

    frappe.db.set_value("Employee", employee_name, "image", None)
    frappe.db.commit()

    return {"message": "Profile photo removed successfully."}


@frappe.whitelist(allow_guest=True)
def get_attendance(employee_id=None, start_date=None, end_date=None):
    month_filters = {}
    if employee_id:
        month_filters["employee"] = employee_id
    if start_date and end_date:
        month_filters["attendance_date"] = ["between", [start_date, end_date]]

    fields = ["name", "status", "check_in", "attendance_date", "in_time", "out_time"]

    month_attendance_records = frappe.get_list(
        "Attendance", filters=month_filters, fields=fields
    )

    # return month_attendance_records
    if month_attendance_records:
        return {
            "current_month_attendance": month_attendance_records,
            "message": "Attendance records for the current month retrieved successfully.",
        }
    else:
        return {
            "current_month_attendance": [],
            "message": "No attendance records found for the current month.",
        }


@frappe.whitelist(allow_guest=True)
def get_attendance_count(employee_id):
    today = datetime.today()
    current_month = today.month
    current_year = today.year

    total_days_in_month = calendar.monthrange(current_year, current_month)[1]

    start_date = f"{current_year}-{current_month:02d}-01"
    end_date = f"{current_year}-{current_month:02d}-{total_days_in_month}"

    filters = [
        ["employee", "=", employee_id],
        ["attendance_date", "between", [start_date, end_date]],
    ]

    attendance_records = frappe.get_all(
        "Attendance", filters=filters, fields=["status"]
    )

    total_present = 0
    total_absent = 0

    for record in attendance_records:
        if record.get("status") == "Present":
            total_present += 1
        elif record.get("status") == "Absent":
            total_absent += 1

    return {
        "total_days_in_month": total_days_in_month,
        "total_present": total_present,
        "total_absent": total_absent,
    }


# ----------------------------------------------------------------------------------------------------------------------------------expence claimed
# @frappe.whitelist(allow_guest=True)
# def get_expense_claims(employee_id=None):


#     filters = [["employee", "=", employee_id]]

#     expense_claims = frappe.get_list(
#         "Expense Claim",
#         filters=filters,
#         fields=["name", "employee", "total_claimed_amount", "posting_date", "status"],
#         order_by="posting_date desc"  # Order by date, descending
#     )

#     if expense_claims:
#         return expense_claims
#     else:
#         return {"message": "No expense claims found for this employee."}


@frappe.whitelist(allow_guest=True)
def get_cost_centers():
    # Fetch all cost centers
    cost_centers = frappe.get_all(
        "Cost Center",  # Replace with the actual name of your cost center doctype if different
        fields=[
            "name as value",
            "cost_center_name as label",
        ],  # Customize these fields as needed
    )

    if not cost_centers:
        return {"message": _("No cost centers found.")}

    return cost_centers


@frappe.whitelist(allow_guest=True)
def get_projects_and_users(employee_id):
    project_details = []
    users = frappe.get_all(
        "Project User",
        filters={"user": employee_id},
        fields=["user as value", "name"],
    )

    user_names = {user["value"] for user in users}

    projects = frappe.get_all("Project", fields=["name"])

    for project in projects:
        project_users = frappe.get_all(
            "Project User", filters={"parent": project["name"]}, fields=["user"]
        )

        project_user_names = {user["user"] for user in project_users}

        if user_names.intersection(project_user_names):
            project_details.append(
                {"project": project["name"], "users": list(project_user_names)}
            )

    if not project_details:
        return {"message": _("No projects found for this employee.")}

    return project_details


# Expense Claim Type
@frappe.whitelist(allow_guest=True)
def get_expense_claim_types():
    expense_types = frappe.get_all("Expense Claim Type", fields=["name"])
    return [et.get("name") for et in expense_types]


# Expense Claim for CR
@frappe.whitelist(allow_guest=True)
def expense_claim_api(
    action,
    employee_id=None,
    claim_type=None,
    data=None,
):

    if action == "create":
        return create_expense_claim(data)

    elif action == "read":
        return read_expense_claim(employee_id, claim_type)

    elif action == "update":
        if data:
            return update_expense_claim_with_child(data)
        else:
            return {"error": "No data provided for update."}

    else:
        return {
            "error": "Invalid action. Supported actions are: 'create', 'read', 'update'."
        }


def create_expense_claim(data):
    if not data:
        return {"error": "No data provided to create the expense claim."}

    try:
        if not all(
            key in data for key in ("employee", "total_claimed_amount", "expenses")
        ):
            return {"error": "Missing required fields in data."}

        employee_doc = frappe.get_doc("Employee", data.get("employee"))
        expense_approver_id = employee_doc.expense_approver

        if not expense_approver_id:
            return {
                "error": f"Expense approver not found for employee {data.get('employee')}"
            }

        new_claim = frappe.get_doc(
            {
                "doctype": "Expense Claim",
                "employee": data.get("employee"),
                "posting_date": frappe.utils.nowdate(),
                "total_claimed_amount": data.get("total_claimed_amount"),
                "expense_approver": expense_approver_id,
                "expenses": [
                    {
                        "expense_type": expense.get("expense_type", "Other"),
                        "amount": expense.get("amount", 0),
                        "description": expense.get("description", ""),
                        "expense_type": expense.get("expense_type", ""),
                    }
                    for expense in data.get("expenses", [])
                ],
            }
        )

        new_claim.insert()
        frappe.db.commit()
        return {
            "success": f"Expense Claim {new_claim.name} created successfully.",
            "claim": new_claim.as_dict(),
        }
    except Exception as e:
        return {"error": str(e)}


def read_expense_claim(
    employee_id=None, claim_type=None, status=None, from_date=None, to_date=None
):
    filters = []
    if status:
        filters.append(["status", "=", status])
    if from_date:
        filters.append(["posting_date", ">=", from_date])
    if to_date:
        filters.append(["posting_date", "<=", to_date])
    if claim_type == "Self":
        try:
            filters.append(["employee", "=", employee_id])
            expense_claims = frappe.get_list(
                "Expense Claim",
                filters=filters,
                fields=[
                    "name",
                    "employee",
                    "total_claimed_amount",
                    "posting_date",
                    "status",
                    "employee_name",
                    "expense_approver",
                    "approval_status",
                ],
            )
            if not expense_claims:
                return {"message": "No expense claims found."}

            for claim in expense_claims:
                expenses = frappe.get_all(
                    "Expense Claim Detail",
                    filters={"parent": claim["name"]},
                    fields=["expense_type", "amount", "description"],
                )
                claim["expenses"] = expenses

            return expense_claims
        except Exception as e:
            return {"error": str(e)}

    elif claim_type == "Team":
        filters.append(["employee", "!=", employee_id])
        expense_claims = frappe.get_list(
            "Expense Claim",
            filters=filters,
            fields=[
                "name",
                "employee",
                "total_claimed_amount",
                "posting_date",
                "status",
                "employee_name",
                "expense_approver",
                "approval_status",
            ],
        )
        if not expense_claims:
            return {"message": "No expense claims found."}
        for claim in expense_claims:
            expenses = frappe.get_all(
                "Expense Claim Detail",
                filters={"parent": claim["name"]},
                fields=["expense_type", "amount", "description"],
            )
            claim["expenses"] = expenses
        return expense_claims
    return {"error": "Invalid claim_type. Supported types: 'Self', 'Team'."}


def update_expense_claim_with_child(data):
    if not data:
        return {"status": "error", "message": "No data provided for update."}

    try:
        claim = frappe.get_doc("Expense Claim", data.get("recordName"))

        if "expenses" in data:
            for expense_data in data["expenses"]:
                for expense in claim.expenses:
                    if expense.name == expense_data.get("name"):
                        for field, value in expense_data.items():
                            if hasattr(expense, field):
                                setattr(expense, field, value)
                        break
                else:
                    return {
                        "status": "error",
                        "message": f"Expense with name {expense_data.get('name')} not found.",
                    }

        claim.save(ignore_permissions=True)
        frappe.db.commit()

        return {"status": "success", "message": "Expense claim updated successfully."}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Expense Claim Update Error")
        return {
            "status": "error",
            "message": "Failed to update the expense claim. Please try again.",
            "error": str(e),
        }


@frappe.whitelist(allow_guest=True)
def approve_expense_application(application_name, employee_id, approved=True):
    try:
        expence_doc = frappe.get_doc("Expense Claim", application_name)
        if not expence_doc:
            return {"status": "error", "message": "Expense Claim not found."}

        employee_doc = frappe.get_doc("Employee", employee_id)
        if not employee_doc:
            return {"status": "error", "message": "Employee not found."}

        expence_approver_from_employee = employee_doc.expense_approver
        expence_approver_from_application = expence_doc.expense_approver

        if expence_approver_from_employee != expence_approver_from_application:
            return {
                "status": "error",
                "message": "Only Expense approver Approved Or Rejected the expense claim.",
            }

        user = frappe.session.user
        if user != expence_approver_from_application:
            return {
                "status": "error",
                "message": "You are not authorized to approve this expense claim.",
            }

        if approved:
            expence_doc.approval_status = "Approved"
        else:
            expence_doc.approval_status = "Rejected"

        expence_doc.submit()

        return {
            "status": "success",
            "message": f"Expense claim has been successfully {'approved' if approved else 'rejected'}.",
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Expense Claim Approval Error")
        return {
            "status": "error",
            "message": "Failed to process the expense claim approval/rejection. Please try again.",
            "error": str(e),
        }


# expence claimed summary


@frappe.whitelist(allow_guest=True)  # Set to False if you want to restrict access
def get_expense_claim_summary(employee_id=None):
    # Calculate the approved amount
    approved_amount = (
        frappe.db.sql(
            """
            SELECT SUM(total_sanctioned_amount) 
            FROM `tabExpense Claim`
            WHERE employee = %s AND approval_status = 'Approved'
            """,
            (employee_id,),
        )[0][0]
        or 0
    )

    # Calculate the total expense amount
    total_expense_amount = (
        frappe.db.sql(
            """
            SELECT SUM(total_claimed_amount) 
            FROM `tabExpense Claim`
            WHERE employee = %s
            """,
            (employee_id,),
        )[0][0]
        or 0
    )

    # Calculate the pending amount
    pending_amount = (
        frappe.db.sql(
            """
            SELECT SUM(total_claimed_amount) 
            FROM `tabExpense Claim`
            WHERE employee = %s AND approval_status = 'Draft'
            """,
            (employee_id,),
        )[0][0]
        or 0
    )

    # Calculate the rejected amount
    rejected_amount = (
        frappe.db.sql(
            """
            SELECT SUM(total_claimed_amount) 
            FROM `tabExpense Claim`
            WHERE employee = %s AND approval_status = 'Rejected'
            """,
            (employee_id,),
        )[0][0]
        or 0
    )

    # Add the difference between `total_claimed_amount` and `total_sanctioned_amount` for approved claims to rejected amount
    additional_rejected_amount = (
        frappe.db.sql(
            """
        SELECT SUM(total_claimed_amount - total_sanctioned_amount) 
        FROM `tabExpense Claim`
        WHERE employee = %s AND approval_status = 'Approved' AND total_claimed_amount > total_sanctioned_amount
        """,
            (employee_id,),
        )[0][0]
        or 0
    )

    # Add the additional rejected amount to the rejected_amount
    rejected_amount += additional_rejected_amount

    return {
        "total_expense_amount": total_expense_amount,
        "approved_amount": approved_amount,
        "pending_amount": pending_amount,
        "rejected_amount": rejected_amount,
    }


@frappe.whitelist(allow_guest=True)
def get_upcoming_holidays(employeeId=None):
    final_result = []
    today = getdate(nowdate())
    start_of_month = today.replace(day=1)

    if today.month == 12:
        end_of_month = today.replace(year=today.year + 1, month=1, day=1) - timedelta(
            days=1
        )
    else:
        end_of_month = today.replace(month=today.month + 1, day=1) - timedelta(days=1)
    employeeRecord = frappe.get_doc("Employee", employeeId)
    employeeHolidayList = employeeRecord.get("holiday_list")
    holidays = frappe.get_doc("Holiday List", employeeHolidayList)
    for dates in holidays.get("holidays"):
        if (
            dates.get("holiday_date") >= start_of_month
            and dates.get("holiday_date") <= end_of_month
            and dates.get("weekly_off") == 0
        ):
            final_result.append(
                {
                    "date": dates.get("holiday_date"),
                    "occasion": dates.get("description"),
                }
            )
    return final_result


# \-------------------------------------------------------------------------------------------------------------------------------------------------------------Employee Advance\


@frappe.whitelist(allow_guest=False)
def get_employee_advance_balance(
    employee_ids=None, from_date=None, to_date=None, status=None
):
    user = frappe.session.user
    approver_employees = []

    if not frappe.has_permission("Employee", "read"):
        frappe.throw(_("You do not have permission to access this data"))
    print("E, you have", employee_ids)
    approver_employees = frappe.get_all(
        "Employee Advance", filters={"employee": employee_ids}, fields=["name"]
    )

    filters = {}
    # if employee_id:
    #     if employee_id not in employee_ids:
    #         frappe.throw(_("You do not have permission to view this employee's advances"))
    #     filters["employee"] = employee_id
    # else:
    # If no specific employee_id is provided, fetch all for the approver
    filters["employee"] = ["in", employee_ids]

    if from_date:
        filters["posting_date"] = [">=", from_date]
    if to_date:
        filters["posting_date"] = ["<=", to_date]
    if status:
        filters["status"] = status

    # Fetch total advance data
    total_advance = frappe.get_all(
        "Employee Advance",
        filters=filters,
        fields=[
            "advance_amount",
            "posting_date",
            "company",
            "purpose",
            "currency",
            "status",
            "name",
        ],
    )

    return {
        "total_advance": total_advance,
    }


@frappe.whitelist(allow_guest=True)
def create_employee_advance(
    employee,
    advance_amount,
    posting_date,
    repay_unclaimed_amount_from_salary=False,
    currency=None,
    mode_of_payment=None,
    exchange_rate=1,
    purpose=None,
):
    try:
        posting_date = datetime.strptime(posting_date, "%d-%m-%Y").strftime("%Y-%m-%d")

        if exchange_rate == 0:
            raise frappe.ValidationError("Exchange Rate cannot be zero.")

        employee_advance = frappe.get_doc(
            {
                "doctype": "Employee Advance",
                "employee": employee,
                "advance_amount": advance_amount,
                "posting_date": posting_date,
                "repay_unclaimed_amount_from_salary": int(
                    repay_unclaimed_amount_from_salary
                ),
                "currency": currency or frappe.defaults.get_global_default("currency"),
                "exchange_rate": exchange_rate,
                "purpose": purpose or "Advance for expenses",
                "mode_of_payment": mode_of_payment,
            }
        )

        employee_advance.insert()

        return {
            "message": "Employee Advance created successfully",
            "employee_advance": employee_advance.name,
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Employee Advance API Error")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def submit_employee_advance(employee_advance_name):
    try:
        employee_advance = frappe.get_doc("Employee Advance", employee_advance_name)
        employee_advance.docstatus = 1
        employee_advance.submitted_on = frappe.utils.now()
        employee_advance.save()
        frappe.db.commit()
        return {
            "message": {
                "message": "Employee Advance submitted successfully",
                "employee_advance": employee_advance.name,
            }
        }
    except frappe.DoesNotExistError:
        return {"error": f"Employee Advance '{employee_advance_name}' not found."}
    except frappe.ValidationError as e:
        return {"error": str(e)}
    except Exception as e:
        frappe.log_error(
            frappe.get_traceback(), "Employee Advance Submission API Error"
        )
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_currencies():
    currencies = frappe.get_all("Currency", fields=["name", "currency_name"])

    return [
        {"value": currency.name, "label": currency.currency_name}
        for currency in currencies
    ]


@frappe.whitelist(allow_guest=True)
def get_modes_of_payment():
    modes_of_payment = frappe.get_all(
        "Mode of Payment", fields=["name", "mode_of_payment"]
    )

    return [
        {"value": mode.name, "label": mode.mode_of_payment} for mode in modes_of_payment
    ]


# for checkin checkout
@frappe.whitelist()
def get_hr_settings() -> dict:
    settings = frappe.db.get_singles_dict("HR Settings", cast=True)
    return frappe._dict(
        allow_employee_checkin_from_mobile_app=settings.allow_employee_checkin_from_mobile_app,
        allow_geolocation_tracking=settings.allow_geolocation_tracking,
    )


@frappe.whitelist(allow_guest=True)
def MapRender(user, latitude=None, longitude=None):
    employeeBranch = frappe.db.get_value("Employee", {"name": user}, "branch")
    if not employeeBranch:
        return {"message": _("Employee not found or branch is not defined.")}

    branchRecordCoords = frappe.db.get_value(
        "Branch",
        {"name": employeeBranch},
        ["custom_latitudes_and_longitudes"],
        as_dict=True,
    ).get("custom_latitudes_and_longitudes")

    if not branchRecordCoords:
        return {"message": _("Branch coordinates not found.")}

    coordinates_str = branchRecordCoords.split("],[")
    coordinates_str = ",".join(coordinates_str)
    matches = re.findall(r"(\d+\.\d+,\d+\.\d+)", coordinates_str)
    coordinates = [tuple(map(float, match.split(","))) for match in matches]

    if not latitude or not longitude:
        return {"message": _("Latitude or Longitude is missing.")}

    try:
        # Generate Map
        map_obj = folium.Map(location=[latitude, longitude], zoom_start=15)
        folium.Polygon(
            coordinates,
            color="red",
            weight=4,
            fill=True,
            fill_color="blue",
            fill_opacity=0.5,
        ).add_to(map_obj)
        folium.Marker([latitude, longitude]).add_to(map_obj)

        if coordinates:
            map_obj.fit_bounds(coordinates)

        # Save map to a string instead of using io.BytesIO()
        map_html = map_obj._repr_html_()

        # Generate unique filename
        filename = f"maps/checkin_map_{user}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.html"

        # Upload to S3
        s3.put_object(
            Bucket=bucket_name,
            Key=filename,
            Body=map_html.encode("utf-8"),  # Convert string to bytes
            ContentType="text/html",
        )

        # Generate S3 URL
        file_url = f"https://{bucket_name}.s3.{aws_region}.amazonaws.com/{filename}"

        return {"status": "success", "map_url": file_url}

    except NoCredentialsError:
        return {"status": "error", "message": "AWS credentials not found."}
    except Exception as e:
        return {"status": "error", "message": str(e)}


import frappe


@frappe.whitelist(allow_guest=True)
def check_in(
    user,
    acknowledgement_status=None,
    acknowledgement=None,
    latitude=None,
    longitude=None,
):
    if not latitude or not longitude:
        return {"message": _("Latitude or Longitude is missing.")}
    try:
        attendance = frappe.get_doc(
            {
                "doctype": "Employee Checkin",
                "employee": user,
                "check_in": frappe.utils.now(),
                "latitude": float(latitude),
                "longitude": float(longitude),
                "log_type": "IN",
                "custom_acknowledgement_status": acknowledgement_status,
                "custom_acknowledgement": acknowledgement,
            }
        )
        attendance.insert()
        frappe.db.commit()
        return {"name": attendance.get("name"), "message": "Check In Successful"}
    except Exception as e:
        return {"message": _("Failed to enqueue Check-in"), "error": str(e)}


# def create_employee_checkin(user, acknowledgement_status, acknowledgement, latitude, longitude):
#     try:
#         attendance = frappe.get_doc(
#             {
#                 "doctype": "Employee Checkin",
#                 "employee": user,
#                 "check_in": frappe.utils.now(),
#                 "latitude": float(latitude),
#                 "longitude": float(longitude),
#                 "log_type": "IN",
#                 "custom_acknowledgement_status": acknowledgement_status,
#                 "custom_acknowledgement": acknowledgement,
#             }
#         )
#         attendance.insert()
#         frappe.db.commit()
#         frappe.logger().info(f"Check-in successful for {user} at {latitude}, {longitude}")

#     except Exception as e:
#         frappe.logger().error(f"Failed to check in {user}: {str(e)}")


@frappe.whitelist(allow_guest=True)
def check_in_data(employee_id):
    start_of_today = today()
    end_of_today = add_days(start_of_today, 1)
    check_in_records = frappe.get_all(
        "Employee Checkin",
        filters={
            "employee": employee_id,
            "log_type": "IN",
            "creation": [">=", start_of_today],
            "creation": ["<", end_of_today],
        },
        fields=["time", "name", "creation", "custom_acknowledgement_status"],
        order_by="creation desc",
    )

    if not check_in_records:
        frappe.logger().error(
            f"No check-in record found for employee: {employee_id} on {start_of_today}"
        )
        return {"message": _("No check-in records found for today.")}

    processed_records = []
    for record in check_in_records:
        if record.get("custom_acknowledgement_status") == "Acknowledge":
            record["acknowledge"] = True
        else:
            record["acknowledge"] = False
        processed_records.append(record)

    # Return all check-in records for today
    return check_in_records


@frappe.whitelist(allow_guest=True)
def check_out_data(employee_id):
    start_of_today = today()
    end_of_today = add_days(start_of_today, 1)
    check_in_records = frappe.get_all(
        "Employee Checkin",
        filters={
            "employee": employee_id,
            "log_type": "OUT",
            "creation": [">=", start_of_today],
            "creation": ["<", end_of_today],
        },
        fields=["time", "name", "creation"],
        order_by="creation desc",
    )

    if not check_in_records:
        frappe.logger().error(
            f"No check-in record found for employee: {employee_id} on {start_of_today}"
        )
        return {"message": _("No check-in records found for today.")}

    return check_in_records


@frappe.whitelist(allow_guest=True)
def check_out(user, latitude=None, longitude=None):
    frappe.logger().info(
        f"Check-out called with user: {user}, latitude: {latitude}, longitude: {longitude}"
    )

    if not latitude or not longitude:
        frappe.logger().error("Latitude or Longitude is missing.")
        return {"message": _("Latitude or Longitude is missing.")}

    check_in_records = frappe.get_all(
        "Employee Checkin",
        filters={"employee": user, "log_type": "IN"},
        order_by="creation desc",
        limit=1,
    )

    if not check_in_records:
        frappe.logger().error(f"No check-in record found for user: {user}")
        return {"message": _("No check-in record found.")}

    # geolocation = f"{latitude},{longitude}"

    check_out_record = frappe.get_doc(
        {
            "doctype": "Employee Checkin",
            "employee": user,
            "check_out": frappe.utils.now(),
            "latitude": float(latitude),
            "longitude": float(longitude),
            # "geolocation": geolocation,
            "log_type": "OUT",
            "related_check_in": check_in_records[0].name,
        }
    )

    try:
        check_out_record.insert()
        frappe.db.commit()
        frappe.logger().info(
            f"Check-out record created successfully: {check_out_record.name}"
        )
        return {
            "message": _("Check-out successful"),
            "name": check_out_record.name,
        }
    except Exception as e:
        frappe.logger().error(f"Error creating check-out record: {str(e)}")
        return {"message": _("Check-out failed. Please try again."), "error": str(e)}


# Salary Slip
@frappe.whitelist(allow_guest=False)
def get_salary_slips(employee, from_date=None, to_date=None):
    """
    Fetch salary slips for the given employee within the optional date range.
    """
    filters = {"employee": employee}

    if from_date:
        filters["start_date"] = [">=", from_date]
    if to_date:
        filters["end_date"] = ["<=", to_date]

    salary_slips = frappe.get_all(
        "Salary Slip",
        filters=filters,
        fields=["name", "start_date", "end_date", "net_pay", "status"],
    )

    if not salary_slips:
        return {"message": _("No salary slips found.")}

    return {"salary_slips": salary_slips}


@frappe.whitelist(allow_guest=False)
def get_Acknowledgement():
    try:
        acknowledgements = frappe.get_all(
            "Acknowledgement",
            filters={"acknowledgement_status": "Active"},
            fields=[
                "name",
                "acknowledgement_title",
                "acknowledgement_text",
                "acknowledgement_status",
                "button_text",
            ],
        )

        acknowledgement_data = []

        for ack in acknowledgements:
            # Fetch all attached files
            attached_files = frappe.get_all(
                "File",
                filters={
                    "attached_to_doctype": "Acknowledgement",
                    "attached_to_name": ack.name,
                },
                fields=["file_url", "file_name", "file_type"],
            )

            acknowledgement_data.append(
                {
                    "acknowledgement": ack,
                    "attachments": attached_files,
                }
            )

        return acknowledgement_data
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Error in get_Acknowledgement")
        return {"status": "error", "message": str(e)}


# Checked In Log Details
@frappe.whitelist(allow_guest=True)
def checkInLog(employeeId=None):
    final_data = []
    checkInData = frappe.get_list(
        "Employee Checkin",
        filters={
            "employee": employeeId,
            "creation": ["between", [today() + " 00:00:00", today() + " 23:59:59"]],
        },
        order_by="creation desc",
        fields=["employee", "employee_name", "log_type", "time", "name"],
    )
    for data in checkInData:
        attachments = frappe.get_list(
            "File",
            filters={
                "attached_to_doctype": "Employee Checkin",
                "attached_to_name": data.get("name"),
            },
            fields=["file_url"],
        )
        final_data.append(
            {
                "employee": data.get("employee"),
                "employee_name": data.get("employee_name"),
                "log_type": data.get("log_type"),
                "time": data.get("time").strftime("%H:%M:%S"),
                "attachments": attachments[0].get("file_url") if attachments else None,
            }
        )
    return final_data


@frappe.whitelist(allow_guest=True)
def create_attendance_request(
    employee,
    from_date,
    to_date,
    reason,
    custom_full_day = None,
    custom_from_time=None,
    custom_to_time=None,
    custom_office_work_reason=None,
    explanation=None,
    half_day=0,
    include_holidays=0,
    company=None,
):
    try:
        
        shift = get_employee_shift(employee)

        doc = frappe.get_doc(
            {
                "doctype": "Attendance Request",
                "employee": employee,
                "from_date": from_date,
                "to_date": to_date,
                "reason": reason,
                "custom_full_day":custom_full_day,
                "custom_office_work_reason": custom_office_work_reason,
                "custom_from_time": custom_from_time,
                "custom_to_time": custom_to_time,
                "explanation": explanation or "",
                "half_day": int(half_day),
                "include_holidays": int(include_holidays),
                "company": company,
                "shift": shift if shift else None,
            }
        )

        doc.insert(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": f"Attendance Request created: {doc.name}",
            "name": doc.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Attendance API Error")
        return {"status": "error", "message": str(e)}
    

@frappe.whitelist()
def get_employee_shift(employee):
    today = getdate()
    from_date = today
    to_date = today

    shift_assignment = frappe.get_all(
        "Shift Assignment",
        filters={
            "employee": employee,
            "status": "Active",
            "start_date": ["<=", to_date],
            "end_date": [">=", from_date],
        },
        fields=["shift_type"],
        limit=1,
    )

    if shift_assignment:
        return shift_assignment[0].shift_type

    default_shift = frappe.db.get_value("Employee", employee, "default_shift")
    if default_shift:
        return default_shift

    return None


@frappe.whitelist(allow_guest=False)
def get_attendance_requests(
    name=None, employee=None, from_date=None, to_date=None, limit=None, reason=None , custom_office_work_reason=None ,isTeam="Self",
):
    try:
        filters = {}

        if name:
            filters["name"] = name

        if employee:
            filters["employee"] = employee

        if custom_office_work_reason:
            filters["custom_office_work_reason"] = custom_office_work_reason

        employeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
        if isTeam == "Self":
            filters["employee"] = employeeId
        elif isTeam == "Team":
            filters["employee"] = ["!=", employeeId]

        if from_date and to_date:
            filters.update(
                {
                    "from_date": (">=", getdate(from_date)),
                    "to_date": ("<=", getdate(to_date)),
                }
            )
        if reason:
            filters["reason"] = reason

        attendance_requests = frappe.db.get_list(
            "Attendance Request", filters=filters, fields=["*"], limit=limit
        )

        for req in attendance_requests:
            if req.get("custom_leave_approver"):
                full_name = frappe.db.get_value(
                    "User", req["custom_leave_approver"], "full_name"
                )
                req["leave_approver_name"] = full_name

        team_count = frappe.db.count(
            "Attendance Request",
            filters={"employee": ["!=", employeeId]}
        )

        return {
            "status": "success",
            "count": len(attendance_requests),
            "data": attendance_requests,
            "team_count": team_count
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Attendance Request Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=False)
def update_attendance_request(
    name,
    employee=None,
    employee_name=None,
    department=None,
    company=None,
    from_date=None,
    to_date=None,
    half_day=None,
    include_holidays=None,
    custom_full_day=None,
    custom_from_time=None,
    custom_to_time=None,
    custom_office_work_reason=None,
    reason=None,
    explanation=None,
    workflow_state=None,
):
    try:
        doc = frappe.get_doc("Attendance Request", name)

        if employee:
            doc.employee = employee
        if employee_name:
            doc.employee_name = employee_name
        if department:
            doc.department = department
        if company:
            doc.company = company
        if workflow_state:
            doc.workflow_state = workflow_state
        if from_date:
            doc.from_date = getdate(from_date)
        if to_date:
            doc.to_date = getdate(to_date)
        if half_day:
            doc.half_day = half_day
        if include_holidays:
            doc.include_holidays = include_holidays
        if custom_from_time:
            doc.custom_from_time = custom_from_time
        if custom_to_time:
            doc.custom_to_time = custom_to_time
    
        if custom_office_work_reason:
            doc.custom_office_work_reason = custom_office_work_reason
      
        if reason:
            doc.reason = reason
        if explanation:
            doc.explanation = explanation
        if custom_full_day:
            doc.custom_full_day = custom_full_day    

        doc.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": f"Attendance Request {name} updated successfully",
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Attendance Request Error")
        return {"status": "error", "message": str(e)}
