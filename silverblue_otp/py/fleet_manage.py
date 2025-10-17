import frappe, json
from silverblue_otp.py.imageUpload import upload_file_to_bucket
from frappe.utils import today
import frappe, os
from botocore.exceptions import NoCredentialsError, ClientError
from silverblue_otp.awsBucket.configurations import s3, bucket_name, aws_region



@frappe.whitelist(allow_guest=True)
def service_item_list():
    return frappe.get_list("Vehicle Service Item")


# @frappe.whitelist()
# def vehical_details(vehical_number):
#     return frappe.get_list("Vehicle", filters={"name": vehical_number})[0]

# @frappe.whitelist()
# def vehical_details(vehical_number):
#     return frappe.get_doc("Vehicle", vehical_number)

@frappe.whitelist(allow_guest=True)
def vehical_details(employee_id):
    vehical_name = frappe.get_value("Vehicle", {"employee": employee_id}, "name")

    if not vehical_name:
        frappe.throw("Vehicle not found")

    vehical_doc = frappe.get_doc("Vehicle", vehical_name).as_dict()

    attachments = frappe.get_all(
        "File",
        filters={"attached_to_doctype": "Vehicle", "attached_to_name": vehical_name},
        fields=["file_url", "file_name"],
    )
    vehical_doc["attachments"] = attachments

    document_records = frappe.db.sql(
        """
        SELECT 
            dr.name,
            dr.documents_name,
            dr.documet_number
        FROM `tabDocument Record` dr
        JOIN `tabDynamic Link` dl ON dl.parent = dr.name
        WHERE dl.link_doctype = 'Vehicle' AND dl.link_name = %s
        """,
        vehical_name,
        as_dict=True,
    )

    # For each document record, fetch its attachments (photos)
    for record in document_records:
        photos = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "Document Record",
                "attached_to_name": record["name"],
            },
            fields=["file_url", "file_name"]
        )
        record["photos"] = photos  # Add photos key

    # Add document records with photos to vehicle doc
    vehical_doc["document_records"] = document_records

    return vehical_doc



@frappe.whitelist(allow_guest=True)
def driver_details(name=None, limit=None, employee_id=None , status=None):
    filters = {}
    if name:
        filters["name"] = name
    if employee_id:
        filters["employee"] = employee_id
    if status:
        filters["status"] = status

    driver_list = []

    driver_list = frappe.get_all(
        "Driver",
        filters=filters,
        fields=["*"],
        limit_page_length=int(limit) if limit else None
    )


    for driver in driver_list:

        # Attachments for driver
        attachments = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "Driver",
                "attached_to_name": driver.name
            },
            fields=["file_url", "file_name"]
        )
        driver["attachments"] = attachments

        # Document records for driver
        document_records = frappe.db.sql(
            """
            SELECT 
                dr.name,
                dr.documents_name,
                dr.documet_number
            FROM `tabDocument Record` dr
            JOIN `tabDynamic Link` dl ON dl.parent = dr.name
            WHERE dl.link_doctype = 'Driver' AND dl.link_name = %s
            """,
            driver.name,
            as_dict=True,
        )

        # Add photos for each document
        for record in document_records:
            photos = frappe.get_all(
                "File",
                filters={
                    "attached_to_doctype": "Document Record",
                    "attached_to_name": record["name"]
                },
                fields=["file_url", "file_name"]
            )
            record["photos"] = photos

        driver["document_records"] = document_records

          # ➕ Shift details
        shift_details = None

        if driver.get("employee"):
            # First try getting Shift Assignment (active)
            assignment = frappe.get_all(
                "Shift Assignment",
                filters={
                    "employee": driver.employee,
                    "status": "Active"
                },
                fields=["shift_type"],
                order_by="start_date desc",  # most recent
                limit=1
            )

            shift_type_name = None
            if assignment:
                shift_type_name = assignment[0]["shift_type"]
            else:
                # Fallback to default shift on Employee
                emp_shift = frappe.db.get_value("Employee", driver.employee, "default_shift")
                if emp_shift:
                    shift_type_name = emp_shift

            if shift_type_name:
                shift = frappe.get_value("Shift Type", shift_type_name, ["start_time", "end_time"], as_dict=True)
                if shift:
                    shift_details = {
                        "shift_type": shift_type_name,
                        "start_time": str(shift.start_time),
                        "end_time": str(shift.end_time)
                    }

        driver["shift_details"] = shift_details

        #assigned Vehicle
        if driver.get("employee"):
            vehicle = frappe.get_all(
                "Vehicle",
                filters={"employee": driver.employee, "custom_status": "Occupied"},
                fields=["name", "license_plate", "model", "make"],
                limit=1
            )
            if vehicle:
                driver["assigned_vehicle"] = vehicle[0]
            else:
                driver["assigned_vehicle"] = None

    return driver_list



@frappe.whitelist(allow_guest=True)
def vehical_log(vehical_number, employee_id, custom_type=None):
    filters = {"license_plate": vehical_number, "employee": employee_id}
    print("\n\n\n\n\n", employee_id)

    if custom_type:
        filters["custom_type"] = custom_type

    logs = frappe.get_list("Vehicle Log", filters=filters, fields=["name"])

    result = []
    for log in logs:
        doc = frappe.get_doc("Vehicle Log", log.name)
        result.append(
            {
                "name": doc.name,
                "date": doc.date,
                "employee": doc.employee,
                "odometer": doc.odometer,
                "fuel_qty": doc.fuel_qty,
                "last_odometer": doc.last_odometer,
                "price": doc.price,
                "supplier": doc.supplier,
                "custom_type": doc.custom_type,
                "driver_name": frappe.db.get_value(
                    "Employee", employee_id, "employee_name"
                ),
                "service_detail": [
                    {
                        "service_item": d.service_item,
                        "type": d.type,
                        "expense_amount": d.expense_amount,
                    }
                    for d in doc.service_detail
                ],
            }
        )
    return result



@frappe.whitelist()
def create_vehicle_log(
    license_plate=None,
    custom_type=None,
    employee=None,
    model=None,
    make=None,
    odometer=None,
    last_odometer=None,
    fuel_qty=None,
    price=None,
    supplier=None,
    service_detail=None,
):
    import json

    if isinstance(service_detail, str):
        try:
            service_detail = json.loads(service_detail)
        except json.JSONDecodeError as e:
            service_detail = []

    if isinstance(service_detail, dict):
        # Convert single object to list
        service_detail = [service_detail]

    if not isinstance(service_detail, list):
        service_detail = []

    doc = frappe.new_doc("Vehicle Log")
    doc.update(
        {
            "license_plate": license_plate,
            "custom_type": custom_type,
            "employee": employee,
            "model": model,
            "make": make,
            "date": today(),
            "odometer": odometer,
            "last_odometer": last_odometer,
            "fuel_qty": fuel_qty,
            "price": price,
            "supplier": supplier,
        }
    )

    for item in service_detail:
        doc.append(
            "service_detail",
            {
                "service_item": item.get("service_item"),
                "type": item.get("type"),
                "frequency": item.get("frequency"),
                "expense_amount": item.get("expense_amount"),
            },
        )

    # 🔷 Insert document
    doc.ignore_permissions = True
    doc.insert()
    doc.submit()
    frappe.db.commit()

    vehicle_log_id = doc.name

    # 🔷 Handle file upload if present
    uploaded_file = frappe.request.files.get("file")
    if uploaded_file:
        upload_response = upload_file_to_bucket()
        file_url = upload_response.get("file_url")

        file_doc = frappe.get_doc(
            {
                "doctype": "File",
                "file_url": file_url,
                "attached_to_doctype": "Vehicle Log",
                "attached_to_name": vehicle_log_id,
                "is_private": 0,
            }
        )
        file_doc.insert(ignore_permissions=True)

    # 🔷 Prepare saved service_detail data for response
    saved_service_details = []
    for d in doc.service_detail:
        saved_service_details.append(
            {
                "service_item": d.service_item,
                "type": d.type,
                "frequency": d.frequency,
                "expense_amount": d.expense_amount,
            }
        )

    return {
        "message": "Vehicle Log created successfully",
        "status": "Success",
        "vehicle_log_id": vehicle_log_id,
        "service_detail": saved_service_details,
    }


@frappe.whitelist()
def vehical_list(isTeam="Self", limit=None):
    user = frappe.session.user

    if "Fleet Manager" not in frappe.get_roles(user):
        frappe.throw("You do not have permission to view this data.")

    employee = frappe.db.get_value("Employee", {"user_id": user}, ["name", "employee_name"], as_dict=True)

    if not employee:
        frappe.throw("No linked Employee record found for your user.")

    filters = {"custom_status":"Available"}

    if isTeam == "Self":
        filters["employee"] = employee.name

        vehicles = frappe.get_all("Vehicle",
            filters=filters,
            fields=[
                "name", "employee", "last_odometer", "custom_last_service_date",
                "carbon_check_date", "start_date", "end_date",
                "insurance_company", "policy_no"
            ],
            limit_page_length=int(limit) if limit else None
        )

        for v in vehicles:
            v["employee_name"] = employee.employee_name

    elif isTeam == "Team":
        reportees = frappe.get_all("Employee",
            filters={"reports_to": employee.name},
            fields=["name", "employee_name"]
        )

        if not reportees:
            return []

        employee_map = {e["name"]: e["employee_name"] for e in reportees}
        reportee_names = list(employee_map.keys())

        filters["employee"] = ["in", reportee_names]

        vehicles = frappe.get_all("Vehicle",
            filters=filters,
            fields=[
                "name", "employee", "last_odometer", "custom_last_service_date",
                "carbon_check_date", "start_date", "end_date",
                "insurance_company", "policy_no"
            ],
            limit_page_length=int(limit) if limit else None
        )

        for v in vehicles:
            v["employee_name"] = employee_map.get(v["employee"], "")

    else:
        frappe.throw("Invalid value for isTeam. Use 'Self' or 'Team'.")

    return vehicles



@frappe.whitelist(allow_guest=True)
def vehicle_list(name=None, limit=None, status=None , location=None):
    try:
        filters = {}
        if name:
            filters["name"] = name
        if status:
            filters["custom_status"] = status
        if location:
            filters["location"] = location

        assignments = frappe.db.get_all("Vehicle",
            filters=filters,
            fields=["*"],
            limit_page_length=int(limit) if limit else None
        )
        
        return {
            "status": "success",
            "assignments": assignments      
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Vehicle Assignment Error")
        return {"status": "error", "message": str(e)}



@frappe.whitelist(allow_guest=True)
def location_list(name=None, limit=None):
    try:
        filters = {}
        if name:
            filters["name"] = name

        locations = frappe.get_all("Fleet Location",
            filters=filters,
            fields=["*"],
            limit_page_length=int(limit) if limit else None
        )

        return {
            "status": "success",
            "locations": locations
        }
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Fleet Location Error")
        return {"status": "error", "message": str(e)}



@frappe.whitelist(allow_guest=True)
def create_vehicle_assignment(
    location=None,
    vehicle=None,
    driver=None,
    start_on=None,
    start_odometer_value=None,
    end_on=None,
    end_odometer_value=None,
    total_distance=None,
    trip_duration=None,
    start_log_created=False,
    end_log_created=False
):
    try:
        new_assignment = frappe.new_doc("Vehicle Assignment")
        new_assignment.location = location
        new_assignment.vehicle = vehicle
        new_assignment.driver = driver
        new_assignment.start_on = start_on
        new_assignment.start_odometer_value = start_odometer_value
        new_assignment.end_on = end_on
        new_assignment.end_odometer_value = end_odometer_value
        new_assignment.total_distance = total_distance
        new_assignment.trip_duration = trip_duration
        new_assignment.start_log_created = start_log_created
        new_assignment.end_log_created = end_log_created

        new_assignment.save(ignore_permissions=True)
        

        vehicle_doc = frappe.get_doc("Vehicle", vehicle)
        vehicle_doc.custom_status = "Requested"
        vehicle_doc.save(ignore_permissions=True)

        frappe.db.commit()

        return {
            "status": "success",
            "message": "Vehicle Assignment has been successfully created",
            "vehicle_assignment_name": new_assignment.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Create Vehicle Assignment Error")
        return {"status": "error", "message": str(e)}



@frappe.whitelist()
def update_vehicle_assignment(
    name=None,
    location=None,
    vehicle=None,
    driver=None,
    start_on=None,
    start_odometer_value=None,
    end_on=None,
    end_odometer_value=None,
    total_distance=None,
    trip_duration=None,
    reason_for_rejection=None,
    workflow_state=None
):
    try:
        assignment = frappe.get_doc("Vehicle Assignment", name)
        assignment.location = location or assignment.location
        assignment.vehicle = vehicle or assignment.vehicle
        assignment.driver = driver or assignment.driver
        assignment.start_on = start_on or assignment.start_on
        assignment.start_odometer_value = start_odometer_value or assignment.start_odometer_value
        assignment.end_on = end_on or assignment.end_on
        assignment.end_odometer_value = end_odometer_value or assignment.end_odometer_value
        assignment.total_distance = total_distance or assignment.total_distance
        assignment.trip_duration = trip_duration or assignment.trip_duration
        assignment.reason_for_rejection = reason_for_rejection or assignment.reason_for_rejection
        assignment.workflow_state = workflow_state or assignment.workflow_state

        assignment.save(ignore_permissions=True)

        # ✅ Handle multiple files
        uploaded_files = frappe.request.files.getlist("file")
        for uploaded_file in uploaded_files:
            try:
                upload_response = upload_file_to_buckets(uploaded_file)
                file_url = upload_response.get("file_url")
                filename = upload_response.get("filename")

                # ✅ Attach file to Vehicle Assignment
                frappe.enqueue(
                    "silverblue_otp.py.imageoptimization.create_file_record",
                    file_name=filename,
                    file_url=file_url,
                    attached_to_doctype="Vehicle Assignment",
                    attached_to_name=assignment.name,
                    attached_to_field=None,
                )
            except Exception as file_error:
                return {
                    "status": "error",
                    "message": f"Failed to upload file: {str(file_error)}",
                }

        frappe.db.commit()

        return {
            "status": "success",
            "message": "Vehicle Assignment has been successfully updated",
            "vehicle_assignment_name": assignment.name,
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Vehicle Assignment Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def upload_file_to_buckets(uploaded_file=None):
    try:
        if not uploaded_file:
            uploaded_file = frappe.request.files.get("file")
        if not uploaded_file:
            return {"status": "error", "message": "No file uploaded"}

        filename = uploaded_file.filename
        file_data = uploaded_file.read()
        s3_key = f"{filename}"

        s3.put_object(
            Bucket=bucket_name,
            Key=s3_key,
            Body=file_data,
            ContentType=uploaded_file.content_type,
        )

        file_url = f"https://{bucket_name}.s3.{aws_region}.amazonaws.com/{s3_key}"
        return {"status": "success", "file_url": file_url, "filename": filename}

    except Exception as e:
        frappe.log_error(f"S3 Upload Error: {str(e)}")
        return {"status": "error", "message": str(e)}


@frappe.whitelist()
def get_vehicle_assignment(name=None, limit=None, status=None):
    try:
        filters = {}
        if name:
            filters["name"] = name
        if status:
            import json
            status_list = json.loads(status) if isinstance(status, str) else status
            filters["workflow_state"] = ["in", status_list]


        assignments = []

        assignments = frappe.get_all("Vehicle Assignment",
            filters=filters,
            fields=["*"],
            limit_page_length=int(limit) if limit else None
        )

        # Enrich assignments with vehicle custom_status
        for a in assignments:
            if a.get("vehicle"):
                a["last_odometer"] = frappe.db.get_value("Vehicle", a["vehicle"], "last_odometer")
                a["attachments"] = frappe.get_all(
                    "File",
                    filters={
                        "attached_to_doctype": "Vehicle Assignment",
                        "attached_to_name": a["name"],
                    },
                    fields=["file_name", "file_url"],
                )

        return {
            "status": "success",
            "assignments": assignments
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Vehicle Assignment Error")
        return {"status": "error", "message": str(e)}

