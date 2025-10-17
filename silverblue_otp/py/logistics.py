import frappe, folium, uuid, random, re, json
from datetime import datetime
from frappe.utils import now_datetime, nowdate
from silverblue_otp.utils.commonAPIs import logged_in_user_details
from silverblue_otp.py.send_otp_for_register import verify_advance_payment
from silverblue_otp.py.sms_setting import sms_settings
from sbw_logistics.public.py.deliveryNote import process_advance_entry
from silverblue_otp.awsBucket.configurations import s3, bucket_name, aws_region
from sbw_logistics.public.py.numberCards import get_creation_date_filter
from sbw_logistics.public.py.numberCards import (
    totalOrder,
    totalCompletedOrder,
    totalPendingOrder,
    totalRejectedOrder,
    totalPartialOrder,
)

from retailer_app.api.notification import order_trip
from silverblue_otp.py.reteiler_notification import order_trip


# Order Delivery list
@frappe.whitelist(allow_guest=True)
def orderDeliveryList(
    type="Self",
    teamMember=None,
    period=None,
    start_date=None,
    end_date=None,
    status=None,
):
    final_result = []
    employeeId = logged_in_user_details(frappe.session.user)["employee"]
    filters = {"docstatus": 1}

    if status and status != "All":
        filters["status"] = status

    if type == "Self":
        filters["employee"] = employeeId
        deliveryTripRecords = frappe.get_list(
            "Order Delivery Trip", filters=filters, fields=["*"]
        )
    else:
        if teamMember is None:
            filters["employee"] = ["!=", employeeId]
        else:
            filters["employee"] = teamMember

        deliveryTripRecords = frappe.get_list(
            "Order Delivery Trip", filters=filters, fields=["*"]
        )

    started_trip_name = next(
        (trip.name for trip in deliveryTripRecords if trip.status == "Started"), None
    )

    for trip in deliveryTripRecords:
        trip_doc = frappe.get_doc("Order Delivery Trip", trip.name)
        delivery_orders = trip_doc.get("delivery_order")

        if delivery_orders:
            for record in delivery_orders:
                destination = (
                    re.split(r"<", record.get("customer_address"), maxsplit=1)[
                        0
                    ].strip()
                    + " ...."
                )
        else:
            destination = ""

        if started_trip_name:
            start_delivery_flag = 1 if trip_doc.name == started_trip_name else 0
        else:
            start_delivery_flag = 1 if trip_doc.status == "Upcoming" else 0

        final_result.append(
            {
                "id": trip_doc.name,
                "DriverName": trip_doc.driver_name,
                "DriverId": trip_doc.driver,
                "Warehouse": trip_doc.warehouse,
                "DepartureTime": trip_doc.departure_time,
                "Vehicle": trip_doc.vehicle,
                "Orders": len(delivery_orders),
                "Destination": destination,
                "Status": trip_doc.status,
                "start_delivery": start_delivery_flag,
            }
        )

    return final_result


# Order Delivery
@frappe.whitelist(allow_guest=True)
def getOrderDelivery(Id=None):
    final_data = []
    employeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    

    deliveryTripRecords = frappe.get_list(
        "Order Delivery Trip",
        filters={"employee": employeeId, "name": Id},
        fields=["*"],
    )

    started_trip_name = next((trip.name for trip in deliveryTripRecords if trip.status == "Started"), None)

    if deliveryTripRecords:
        consolidated_data = {
            "id": None,
            "DriverName": None,
            "DriverId": None,
            "DepartureTime": None,
            "Warehouse": None,
            "start_delivery": 1,
            "WarehouseLat": None,
            "WarehouseLng": None,
            "Vehicle": None,
            "VehicleCapacity": 0,
            "AmountToCollect": None,
            "DeliveryNotes": [],
        }

        for data in deliveryTripRecords:
            tripDetailedRecord = frappe.get_doc("Order Delivery Trip", data.get("name"))

              # Determine start_delivery flag
            if started_trip_name:
                start_delivery_flag = 1 if data.name == started_trip_name else 0
            else:
                start_delivery_flag = 1 if data.status == "Upcoming" else 0

            if not consolidated_data["id"]:
                warehouse = tripDetailedRecord.get("warehouse")
                consolidated_data.update(
                    {
                        "id": tripDetailedRecord.get("name"),
                        "DriverName": tripDetailedRecord.get("driver_name"),
                        "DriverId": tripDetailedRecord.get("driver"),
                        "DepartureTime": tripDetailedRecord.get("departure_time"),
                        "Warehouse": warehouse,
                        "start_delivery":start_delivery_flag,
                        "WarehouseLat": float(
                            frappe.db.get_value(
                                "Warehouse", warehouse, "custom_latitude"
                            )
                            or 0.0
                        ),
                        "WarehouseLng": float(
                            frappe.db.get_value(
                                "Warehouse", warehouse, "custom_longitude"
                            )
                            or 0.0
                        ),
                        "Vehicle": tripDetailedRecord.get("vehicle"),
                        "VehicleCapacity": sum(
                            items.get("item_weight", 0)
                            for items in tripDetailedRecord.get("delivery_order", [])
                        ),
                        "AmountToCollect": tripDetailedRecord.get(
                            "total_billable_amount", 0
                        )
                        - tripDetailedRecord.get("total_advance_amount", 0),
                    }
                )

            # Now build each delivery_note_data
            for i, TripData in enumerate(tripDetailedRecord.get("delivery_order", [])):
                deliveryNoteRecord = frappe.get_doc(
                    "Delivery Note", TripData.get("reference_delivery_note")
                )
                salesorderRecord = frappe.get_doc(
                    "Sales Order", TripData.get("sales_order")
                )
                advance_amount = TripData.get("total_advance_amount") or 0

                address_doc = frappe.get_doc(
                    "Address", deliveryNoteRecord.get("shipping_address_name")
                )

                contact = frappe.get_list(
                    "Contact",
                    filters={
                        "link_doctype": "Customer",
                        "link_name": TripData.get("customer"),
                    },
                    fields=["mobile_no"],
                )
                mobile_no = contact[0]["mobile_no"] if contact else None

                delivery_note_data = {
                    "Customer": frappe.db.get_value(
                        "Customer", TripData.get("customer"), "customer_name"
                    )
                    or None,
                    "salesOrder": TripData.get("sales_order"),
                    "CustomerId": TripData.get("customer"),
                    "Stage": TripData.get("stage"),
                    "DeliveryID": deliveryNoteRecord.get("name"),
                    "custom_delivery_cancel_reason": deliveryNoteRecord.get(
                        "custom_delivery_cancel_reason"
                    ),
                    "deliveryDate": (
                        salesorderRecord.get("delivery_date")
                        # if deliveryNoteRecord.get("custom_delivery_cancel_reason") == "Delivery Date Change"
                        # else None
                    ),
                    "custom_reason": deliveryNoteRecord.get("custom_reason"),
                    "CustomerAddressLine1": address_doc.get("address_line1"),
                    "CustomerAddressLine2": address_doc.get("address_line2"),
                    "CustomerCity": address_doc.get("city"),
                    "CustomerState": address_doc.get("state"),
                    "CustomerPincode": address_doc.get("pincode"),
                    "CustomerPhone": mobile_no,
                    "CustomerEmail": address_doc.get("email_id"),
                    "CustomerLat": TripData.get("lat"),
                    "CustomerLng": TripData.get("lng"),
                    "ItemCapacity": TripData.get("item_weight"),
                    "AdvanceAmount": advance_amount,
                    "dueAmount": TripData.get("grand_total") - advance_amount,
                    "amountCollected": fetchAdvanceAmount(
                        deliveryNoteRecord.get("name")
                    )
                    or 0,
                    "totalQty": TripData.get("total_quantity"),
                    "grandTotal": TripData.get("grand_total"),
                    "qtyDelivered": (
                        deliveryNoteRecord.get("total_qty", 0)
                        if TripData.get("stage") in {"Delivered", "Partially Delivered"}
                        else None
                    ),
                    "Items": [
                        {
                            "item_code": item.get("item_code"),
                            "item_name": item.get("item_name"),
                            "is_free_item": item.get("is_free_item"),
                            "actual_qty": next(
                                (so_item.get("qty") for so_item in salesorderRecord.get("items", [])
                                if so_item.get("item_code") == item.get("item_code")
                                and so_item.get("is_free_item") == item.get("is_free_item")),
                                0,
                            ),
                            "delivered_qty": next(
                                (so_item.get("delivered_qty") for so_item in salesorderRecord.get("items", [])
                                if so_item.get("item_code") == item.get("item_code")
                                and so_item.get("is_free_item") == item.get("is_free_item")),
                                0,
                            ),
                            "pending_qty": (
                                next(
                                    (so_item.get("qty") - so_item.get("delivered_qty")
                                    for so_item in salesorderRecord.get("items", [])
                                    if so_item.get("item_code") == item.get("item_code")
                                    and so_item.get("is_free_item") == item.get("is_free_item")),
                                    0,
                                )
                            ),
                            "rate": next(
                                (so_item.get("rate") for so_item in salesorderRecord.get("items", [])
                                if so_item.get("item_code") == item.get("item_code")
                                and so_item.get("is_free_item") == item.get("is_free_item")),
                                0,
                            ),
                            "amount": item.get("amount"),
                        }
                        for item in deliveryNoteRecord.get("items", [])
                    ],

                    "start_delivery": None,
                }

                consolidated_data["DeliveryNotes"].append(delivery_note_data)
        for notes in consolidated_data["DeliveryNotes"]:
            if notes.get("Stage") in ("In transit", "Out for delivery"):
                notes["start_delivery"] = 1
                break
        final_data.append(consolidated_data)
        return final_data

    return []


# Delivery Note Amount
def fetchAdvanceAmount(source_name):
    advance_amount_record = frappe.get_list(
        "Cash Collection",
        filters={
            "reference_doctype": "Delivery Note",
            "reference_docname": source_name,
            "docstatus": 1,
        },
        fields=["amount"],
    )
    total_advance_amount = sum(
        [advance_amount.amount for advance_amount in advance_amount_record]
    )
    return total_advance_amount


# Start Delivery
@frappe.whitelist(allow_guest=True)
def startDelivery(
    action=None,
    deliveryTripId=None,
    deliveryNoteId=None,
    customerNumber=None,
    customerID=None,
    custom_delivery_cancel_reason=None,
    custom_reason=None,
    change_delivery_date=None,
    sales_order=None,
):
    randomOTP = random.randint(100000, 999999)
    # Validate customerNumber
    if not customerNumber:
        return {"success": False, "message": "Customer number is required."}

    digits = re.sub(r"\D", "", customerNumber)
    customerNumber = digits[-10:]

    if action == "Start":
        try:
            deliveryTripRecord = frappe.get_doc("Order Delivery Trip", deliveryTripId)
            for data in deliveryTripRecord.get("delivery_order"):
                if data.reference_delivery_note == deliveryNoteId:
                    data.stage = "Out for delivery"
            deliveryTripRecord.status = "Started"
            deliveryTripRecord.save()
            frappe.db.commit()
            order_trip(deliveryTripId)
            return {"message": "Delivery started successfully."}
        except Exception as e:
            return {"message": str(e)}
    elif action == "Accept":
        mobile_no = frappe.db.sql(
            """
            SELECT c.mobile_no
            FROM `tabContact` c
            JOIN `tabDynamic Link` dl ON dl.parent = c.name
            WHERE dl.link_doctype = %s AND dl.link_name = %s
            LIMIT 1
        """,
            ("Customer", customerID),
            as_dict=True,
        )

        if mobile_no:
            mobile_no = mobile_no[0].get("mobile_no")
        else:
            mobile_no = None
        try:
            newOTPVerification = frappe.new_doc("Login with OTP")
            newOTPVerification.reference_doctype = "Customer"
            newOTPVerification.reference_docname = customerID
            newOTPVerification.mobile_no = mobile_no
            newOTPVerification.otp = randomOTP
            newOTPVerification.time = frappe.utils.now_datetime()
            newOTPVerification.insert()
            frappe.db.commit()
            sms_settings(
                randomOTP,
                customerNumber,
                msg=178701,
            )
            # order_trip(deliveryTripId)
            return {"success": True, "message": "OTP sent successfully."}
        except Exception as e:
            return {"success": False, "message": str(e)}
    elif action == "Reject":
        try:
            dn = frappe.get_doc("Delivery Note", deliveryNoteId)

            dn.custom_delivery_cancel_reason = custom_delivery_cancel_reason
            dn.custom_reason = custom_reason

            dn.save()
            frappe.db.commit()

            if dn.docstatus == 0:
                dn.submit()

            if dn.docstatus == 1:
                dn.cancel()

                deliveryTripRecord = frappe.get_doc(
                    "Order Delivery Trip", deliveryTripId
                )
                for data in deliveryTripRecord.get("delivery_order"):
                    if data.reference_delivery_note == deliveryNoteId:
                        data.stage = "Rejected"
                deliveryTripRecord.save()
                frappe.db.commit()
                order_trip(deliveryTripId)

            if change_delivery_date and sales_order:
                so = frappe.get_doc("Sales Order", sales_order)
                so.delivery_date = change_delivery_date

                for item in so.items:
                    item.delivery_date = change_delivery_date

                so.save()
                frappe.db.commit()

            return {
                "success": True,
                "message": "Delivery rejected successfully.",
            }
        except Exception as e:
            return {"success": False, "message": str(e)}


# OTP Verification
@frappe.whitelist(allow_guest=True)
def verify_otp(
    otp,
    customerID,
    deliveryTripId,
    deliveryNoteId,
    delivery_type=None,
    items=None,
    amount=None,
    mode_of_payment=None,
):
    if items:
        items = json.loads(items)

    date = now_datetime()
    is_verified = verify_advance_payment(
        otp=otp, doctype="Customer", customerName=customerID, date=date
    )

    if is_verified.get("status") == False:
        return {"message": "Invalid or expired OTP", "status": False}

    if amount and float(amount) > 0:
        delivery_note = frappe.get_doc("Delivery Note", deliveryNoteId)
        process_advance_entry(
            doctype="Delivery Note",
            name=deliveryNoteId,
            grand_total=delivery_note.grand_total,
            customer=customerID,
            mode_of_payment=mode_of_payment,
            advance_amount=amount,
            customer_name=delivery_note.customer_name,
            otp_verified=True,
        )
    frappe.enqueue(
        "silverblue_otp.py.logistics.update_delivery_status",
        queue="default",
        timeout=300,
        delivery_type=delivery_type,
        deliveryTripId=deliveryTripId,
        deliveryNoteId=deliveryNoteId,
        items=items,
        customerID=customerID,
    )

    return {
        "message": "OTP Verified. Processing delivery update in background.",
        "status": True,
    }


# Enquque for Order Delivery Trip
def update_delivery_status(
    delivery_type, deliveryTripId, deliveryNoteId, items=None, customerID=None
):
    frappe.log_error(
        title="Updating delivery status",
        message=f"Trip ID: {deliveryTripId}, Note ID: {deliveryNoteId}, "
                f"Type: {delivery_type}, Items: {items}, CustomerID: {customerID}"
    )
    deliveryTripRecord = frappe.get_doc("Order Delivery Trip", deliveryTripId)

    if delivery_type == "Full":
        for data in deliveryTripRecord.get("delivery_order"):
            if data.reference_delivery_note == deliveryNoteId:
                data.stage = "Delivered"
                delivery_note = frappe.get_doc("Delivery Note", deliveryNoteId)
                if delivery_note.docstatus == 0:
                    delivery_note.submit()

    elif delivery_type == "Partial":
        for data in deliveryTripRecord.get("delivery_order"):
            if data.reference_delivery_note == deliveryNoteId:
                data.stage = "Partially Delivered"

        deliveryRecord = frappe.get_doc("Delivery Note", deliveryNoteId)

        if items:
            items_dict = {list(i.keys())[0]: int(list(i.values())[0]) for i in items}
            for deliveryNoteItem in deliveryRecord.get("items"):
                item_code = deliveryNoteItem.get("item_code")
                if item_code in items_dict:
                    deliveryNoteItem.qty = items_dict[item_code]

            deliveryRecord.save()

    # Check if all stages are completed (not In transit or Out for delivery)
    if all(order.stage not in ["In transit", "Out for delivery"]
           for order in deliveryTripRecord.get("delivery_order")):
        deliveryTripRecord.status = "Completed"

    deliveryTripRecord.save()
    frappe.db.commit()
    order_trip(deliveryTripId)
    



def create_sales_invoice_from_delivery_note(delivery_note_id):
    delivery_note = frappe.get_doc("Delivery Note", delivery_note_id)

    sales_invoice = frappe.new_doc("Sales Invoice")
    sales_invoice.customer = delivery_note.customer
    sales_invoice.due_date = nowdate()
    sales_invoice.is_pos = 0
    sales_invoice.update_stock = 0

    for item in delivery_note.items:
        sales_invoice.append(
            "items",
            {
                "item_code": item.item_code,
                "qty": item.qty,
                "rate": item.rate,
                "amount": item.amount,
                "delivery_note": delivery_note.name,
                "sales_order": item.against_sales_order,
            },
        )

    sales_invoice.insert()
    sales_invoice.submit()

    frappe.db.sql(
        """
        UPDATE `tabDelivery Note`
        SET per_billed = 100
        WHERE name = %s
        """,
        (delivery_note_id,),
    )
    frappe.db.commit()

    return sales_invoice.name


# generating a map based on warehouse & customer lats
@frappe.whitelist()
def generateMap(warehouseLat, warehouseLong, customerLat, customerLong):
    try:
        warehouseLat = float(warehouseLat)
        warehouseLong = float(warehouseLong)
        customerLat = float(customerLat)
        customerLong = float(customerLong)
        if not (-90 <= warehouseLat <= 90) or not (-180 <= warehouseLong <= 180):
            raise ValueError("Invalid warehouse coordinates")
        if not (-90 <= customerLat <= 90) or not (-180 <= customerLong <= 180):
            raise ValueError("Invalid customer coordinates")
        my_map4 = folium.Map(location=[warehouseLat, warehouseLong], zoom_start=12)
        folium.Marker([customerLat, customerLong], popup="Customer Location").add_to(
            my_map4
        )
        folium.Marker([warehouseLat, warehouseLong], popup="Warehouse Location").add_to(
            my_map4
        )
        folium.PolyLine(
            locations=[(customerLat, customerLong), (warehouseLat, warehouseLong)],
            line_opacity=0.5,
        ).add_to(my_map4)
        map_html = my_map4._repr_html_()
        filename = f"deliveryMaps/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}.html"
        s3.put_object(
            Bucket=bucket_name,
            Key=filename,
            Body=map_html.encode("utf-8"),
            ContentType="text/html",
        )
        file_url = f"https://{bucket_name}.s3.{aws_region}.amazonaws.com/{filename}"
        return {"status": "success", "map_url": file_url}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# Company List API
@frappe.whitelist(allow_guest=True)
def get_company_list():
    try:
        # All companies query
        """
        companies = frappe.get_all(
            "Company", fields=["company_name", "abbr", "country"]
        )'
        """

        # lopgged in user comapny only
        user = frappe.session.user

        # Ensure user is not "Guest"
        if user == "Guest":
            return {"status": "error", "message": "User is not logged in"}

        # Fetch company from Employee Doctype
        employee = frappe.db.get_value(
            "Employee", {"user_id": user}, ["name", "company"], as_dict=True
        )

        if not employee:
            return {
                "status": "error",
                "message": "No Employee record found for this user",
            }

        company = employee.get("company")
        if not company:
            return {"status": "error", "message": "Company not found for the Employee"}

        return {"status": "success", "data": company}
    except Exception as e:
        return {"status": "error", "message": str(e)}


# Warehouse List API
@frappe.whitelist(allow_guest=True)
def get_warehouse_list():
    try:
        user = frappe.session.user

        # Ensure user is not "Guest"
        # if user == "Guest":
        #     return {"status": "error", "message": "User is not logged in"}

        # Fetch company from Employee Doctype
        employee = frappe.db.get_value(
            "Employee", {"user_id": user}, ["name", "company"], as_dict=True
        )

        if not employee:
            return {
                "status": "error",
                "message": "No Employee record found for this user",
            }

        company = employee.get("company")
        if not company:
            return {"status": "error", "message": "Company not found for the Employee"}

        warehouses = frappe.get_all(
            "Warehouse",
            filters={"company": company, "warehouse_type": ["!=", "Transit"]},
            fields=["name", "warehouse_name", "company"],
            order_by="name ASC",
        )
        return {"status": "success", "data": warehouses}

    except Exception as e:
        return {"status": "error", "message": str(e)}


# Driver List API
@frappe.whitelist()
def get_driver_list():
    try:
        user = frappe.session.user

        # Ensure user is not "Guest"
        if user == "Guest":
            return {"status": "error", "message": "User is not logged in"}

        # Fetch company of the logged-in user from Employee Doctype
        company = frappe.db.get_value("Employee", {"user_id": user}, "company")

        if not company:
            return {
                "status": "error",
                "message": "Company not found for the logged-in user",
            }

        # Fetch drivers who belong to the same company
        # drivers = frappe.db.sql("""
        #     SELECT d.name, d.full_name, d.employee
        #     FROM `tabDriver` d
        #     JOIN `tabEmployee` e ON d.employee = e.name
        #     WHERE e.company = %s
        #     ORDER BY d.name ASC
        # """, (company), as_dict=True)

        drivers = frappe.get_all(
            "Driver",
            filters={
                "employee": [
                    "in",
                    frappe.get_all(
                        "Employee", filters={"company": company}, pluck="name"
                    ),
                ]
            },
            fields=["name", "full_name", "employee"],
            order_by="name ASC",
        )

        return {"status": "success", "data": drivers}

    except Exception as e:
        frappe.logger().error(f"Error fetching driver list: {str(e)}")
        return {"status": "error", "message": str(e)}


# Driver Adress List API
@frappe.whitelist(allow_guest=True)
def get_driver_address_list():
    try:
        # Fetch all address without filtering by company
        address = frappe.get_all(
            "Address", fields=["name", "country", "state"], order_by="name ASC"
        )
        return {"status": "success", "data": address}

    except Exception as e:
        return {"status": "error", "message": str(e)}


# Vehicle List API
@frappe.whitelist(allow_guest=True)
def get_vehicle_list():
    try:
        user = frappe.session.user

        # Ensure user is not "Guest"
        if user == "Guest":
            return {"status": "error", "message": "User is not logged in"}

        # Fetch company of the logged-in user from Employee Doctype
        company = frappe.db.get_value("Employee", {"user_id": user}, "company")

        if not company:
            return {
                "status": "error",
                "message": "Company not found for the logged-in user",
            }

        # Fetch all vehicles without filtering by company
        vehicles = frappe.get_all(
            "Vehicle",
            fields=["name", "license_plate", "model", "custom_vehicle_capacity"],
            filters={"custom_company": company},
            order_by="name ASC",
        )
        return {"status": "success", "data": vehicles}

    except Exception as e:
        return {"status": "error", "message": str(e)}


# Sales Order List API
@frappe.whitelist(allow_guest=True)
def get_sales_order_list():
    try:
        # Parse request data
        filters = frappe._dict(json.loads(frappe.request.data))

        # Construct dynamic filters (ignore empty values)
        sales_order_filters = {}
        if filters.get("name"):
            sales_order_filters["name"] = ["like", f"%{filters.name}%"]
        if filters.get("transaction_date"):
            sales_order_filters["transaction_date"] = filters.transaction_date
        if filters.get("company"):
            sales_order_filters["company"] = filters.company
        if filters.get("set_warehouse"):
            sales_order_filters["set_warehouse"] = filters.set_warehouse

        # Fetch Sales Orders based on filters
        sales_orders = frappe.get_all(
            "Sales Order",
            filters=sales_order_filters,
            fields=[
                "name",
                "transaction_date",
                "company",
                "set_warehouse",
            ],  # Fetch only required fields
            order_by="name ASC",
        )

        return {"status": "success", "data": sales_orders}

    except Exception as e:
        return {"status": "error", "message": str(e)}


# New Order Delivery Trip API
import frappe
import json
import requests


@frappe.whitelist(allow_guest=True)
def create_order_delivery_trip():
    try:
        # Parse request body
        data = json.loads(frappe.request.data)
        # Initialize total_distance
        total_distance = 0.0
        total_billable_amount = 0.0
        total_advance_amount = 0.0

        user = frappe.session.user
        print("User :", user)

        # Check if "vehicle" is provided in the request
        vehicle = data.get("vehicle")
        if not vehicle:
            return {"status": "error", "message": "Vehicle is mandatory"}

        # Prepare the order trip document
        order_trip_data = {"doctype": "Order Delivery Trip", "vehicle": vehicle}

        # Add optional fields if they exist in the request
        optional_fields = [
            "company",
            "warehouse",
            "driver",
            "driver_name",
            "driver_address",
            "vehicle_capacity",
            "departure_time",
            "total_estimated_distance",
            "total_billable_amount",
            "total_advance_amount",
        ]

        for field in optional_fields:
            if field in data:  # Only add the field if provided
                order_trip_data[field] = data[field]

        # Handle child table - Delivery Order
        delivery_orders = data.get(
            "delivery_orders", []
        )  # Get list of child table records

        if delivery_orders:
            order_trip_data["delivery_order"] = []  # Initialize child table list

            for order in delivery_orders:
                delivery_order_name = order.get("name")
                if not delivery_order_name:
                    return {
                        "status": "error",
                        "message": "Delivery Order name is mandatory",
                    }

                sales_order_data = frappe.db.get_value(
                    "Sales Order",
                    {"name": delivery_order_name},
                    ["name", "customer", "address_display", "customer_address"],
                    as_dict=True,
                )

                if sales_order_data:
                    sales_order = sales_order_data.get("name")
                    customer = sales_order_data.get("customer")
                    address_display = sales_order_data.get("address_display")
                    shipping_address = sales_order_data.get("customer_address")

                    print("Sales Order:", sales_order)
                    print("Sales Order Customer:", customer)
                    print("Address Display:", address_display)
                    print("Shipping Address:", shipping_address)

                if not shipping_address:
                    return {
                        "status": "error",
                        "message": f"Address not found for Delivery Order {delivery_order_name}",
                    }

                # Fetch warehouse coordinates
                warehouse_name = data.get("warehouse")
                print("warehouse name :", warehouse_name)
                warehouse_coords = get_warehouse_coordinates(warehouse_name)
                print("ware cords: ", warehouse_coords)
                # Fetch customer address coordinates
                customer_coords = get_address_coordinates(shipping_address)
                print("cust coord :", customer_coords)

                customer_lat_long = get_address_lat_long(shipping_address)
                print("cust lat long ", customer_lat_long)
                # Calculate distance
                distance = fetchDistance(
                    origin=warehouse_coords, destination=customer_coords
                )
                print("distance :", distance)

                total_distance += distance
                total_advance_amount = 0

                grand_total = frappe.db.get_value(
                    "Sales Order", {"name": delivery_order_name}, "grand_total"
                )
                print("grand total amount :", grand_total)

                total_billable_amount += grand_total
                print("total billable amount :", total_billable_amount)

                # Append data to the child table
                order_trip_data["delivery_order"].append(
                    {
                        "doctype": "Delivery Order",
                        "name": delivery_order_name,
                        "sales_order": sales_order,
                        "customer": customer,
                        "stage": "In transit",
                        "destination_uom": "Meter",
                        "lng": customer_lat_long[1],
                        "lat": customer_lat_long[0],
                        "customer_address": address_display,
                        "address": shipping_address,
                        "distance": distance,
                    }
                )

        order_trip_data["total_estimated_distance"] = total_distance
        order_trip_data["total_advance_amount"] = total_advance_amount
        order_trip_data["total_billable_amount"] = total_billable_amount

        print("total adv amnt", order_trip_data["total_advance_amount"])
        print("total billable amnt", order_trip_data["total_billable_amount"])
        print("\n\n\n final order trip data :", order_trip_data)

        # Create a new Order Delivery Trip record
        order_trip = frappe.get_doc(order_trip_data)
        print("Order record:", order_trip)

        # ✅ Skip validation by setting the flag before inserting
        order_trip.flags.ignore_validate = True

        # Insert the new record into Frappe
        order_trip.insert(ignore_permissions=True)
        frappe.db.commit()  # Commit the transaction

        return {
            "status": "success",
            "message": "Order Delivery Trip created successfully",
            "data": order_trip.name,
            "order_trip_data": order_trip_data,
        }

    except Exception as e:
        frappe.db.rollback()  # Rollback in case of error
        return {"status": "error", "message": str(e)}


# Fetch warehouse coordinates
def get_warehouse_coordinates(warehouse_name):
    if not warehouse_name:
        return "0,0"  # Default if warehouse is not provided

    warehouse = frappe.db.get_value(
        "Warehouse",
        {"name": warehouse_name},
        ["custom_latitude", "custom_longitude"],
        as_dict=True,
    )
    return (
        f"{warehouse.get('custom_latitude', 0)},{warehouse.get('custom_longitude', 0)}"
    )


# Fetch address coordinates
def get_address_coordinates(address_name):
    if not address_name:
        return "0,0"  # Default if address is not provided

    address = frappe.db.get_value(
        "Address",
        {"name": address_name},
        ["custom_latitude", "custom_longitude"],
        as_dict=True,
    )
    return f"{address.get('custom_latitude', 0)},{address.get('custom_longitude', 0)}"


def get_warehouse_lat_long(warehouse_name):
    if not warehouse_name:
        return (0.0, 0.0)  # Return tuple of floats instead of a string

    warehouse = frappe.db.get_value(
        "Warehouse",
        {"name": warehouse_name},
        ["custom_latitude", "custom_longitude"],
        as_dict=True,
    )

    latitude = float(warehouse.get("custom_latitude", 0.0))
    longitude = float(warehouse.get("custom_longitude", 0.0))

    return (latitude, longitude)


def get_address_lat_long(address_name):
    if not address_name:
        return (0.0, 0.0)  # Return tuple of floats instead of a string

    address = frappe.db.get_value(
        "Address",
        {"name": address_name},
        ["custom_latitude", "custom_longitude"],
        as_dict=True,
    )

    latitude = float(address.get("custom_latitude", 0.0))
    longitude = float(address.get("custom_longitude", 0.0))

    return (latitude, longitude)


# Fetch distance between warehouse and customer
from padmavati_crm.controllers.olaCreds import olaCreds


def fetchDistance(origin, destination):
    API_URL = f"{olaCreds()['api_url']}/routing/v1/distanceMatrix"
    API_KEY = olaCreds()["api_key"]

    Params = {
        "origins": origin,
        "destinations": destination,
        "api_key": API_KEY,
    }

    apiResponse = requests.get(url=API_URL, params=Params).json()

    if apiResponse.get("status") == "BAD_REQUEST":
        return frappe.throw(f"{apiResponse.get('reason')}")
    responseData = apiResponse.get("rows")[0].get("elements")[0].get("distance")
    return responseData


# Order delivery trip delivery Note
@frappe.whitelist(allow_guest=True)
def deliveryNoteDets(
    category="Total",
    type="Self",
    teamMember=None,
    period=None,
    start_date=None,
    end_date=None,
):
    if category == "Completed":
        deliveryNotes = totalCompletedOrder(
            type=type,
            teamMember=teamMember,
            period=period,
            start_date=start_date,
            end_date=end_date,
        ).get("DeliveryNotes")
    elif category == "Pending":
        deliveryNotes = totalPendingOrder(
            type=type,
            teamMember=teamMember,
            period=period,
            start_date=start_date,
            end_date=end_date,
        ).get("DeliveryNotes")
    elif category == "Partial":
        deliveryNotes = totalPartialOrder(
            type=type,
            teamMember=teamMember,
            period=period,
            start_date=start_date,
            end_date=end_date,
        ).get("DeliveryNotes")
    elif category == "Rejected":
        deliveryNotes = totalRejectedOrder(
            type=type,
            teamMember=teamMember,
            period=period,
            start_date=start_date,
            end_date=end_date,
        ).get("DeliveryNotes")
    else:
        deliveryNotes = totalOrder(
            type=type,
            teamMember=teamMember,
            period=period,
            start_date=start_date,
            end_date=end_date,
        ).get("DeliveryNotes")
    result = []
    if deliveryNotes:
        for records in deliveryNotes:
            recordDetails = frappe.get_doc("Delivery Note", records)
            address_line1 = address_line2 = ""
            if recordDetails.get("shipping_address_name"):
                try:
                    address_doc = frappe.get_doc(
                        "Address", recordDetails.get("shipping_address_name")
                    )
                    address_line1 = address_doc.get("address_line1") or ""
                    address_line2 = address_doc.get("address_line2") or ""
                except frappe.DoesNotExistError:
                    pass
            delivery_data = {
                "id": recordDetails.get("name"),
                "stage": recordDetails.get("status"),
                "CustomerId": recordDetails.get("customer"),
                "Customer": recordDetails.get("customer_name"),
                "grandTotal": recordDetails.get("grand_total"),
                "Items": [],
                "freeItems": [],
                "deliveryDate": recordDetails.get("delivery_date"),
                "custom_reason": recordDetails.get("custom_reason") or None,
                "custom_delivery_cancel_reason": recordDetails.get(
                    "custom_delivery_cancel_reason"
                ),
                "totalQty": 0,
                "CustomerAddressLine1": address_line1,
                "CustomerAddressLine2": address_line2,
                "AdvanceAmount": fetchAdvanceAmount(recordDetails.get("name")) or 0,
            }
            for items in recordDetails.get("items"):
                item_data = {
                    "item_code": items.get("item_code"),
                    "item_name": items.get("item_name"),
                    "qty": items.get("qty"),
                    "rate": items.get("rate"),
                    "amount": items.get("amount"),
                }
                delivery_data["totalQty"] += items.get("qty", 0)
                if items.get("is_free_item"):
                    delivery_data["freeItems"].append(item_data)
                delivery_data["Items"].append(item_data)

            result.append(delivery_data)
    return result
