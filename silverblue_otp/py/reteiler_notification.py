import frappe
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
# from silverblue_otp.py.sendNotification import send_fcm_notification
import requests
import json
import frappe
from google.oauth2 import service_account
import google.auth.transport.requests
from silverblue_otp.overrides.notification import CustomNotification
from frappe.utils import formatdate

def send_customer_notification(doc, method):
    customer_fcm_token = frappe.db.get_value("Customer", {"name": doc.customer}, "custom_customer_fcm_token")
    if not customer_fcm_token:
        frappe.log_error(f"No FCM token found for Customer {doc.customer}", "Customer Notification")
        return

    final_data = {
        "type": "Sales Order",
        "document_type": doc.doctype,
        "name": doc.name
    }

    if doc.doctype and doc.name:
        title = "Sales Order Created"
        body = f"Your order has been Confirmed successfully {doc.name} ."

        send_fcm_notification(customer_fcm_token, title, body, final_data)
        frappe.log_error(f"Customer Notification Sent to {doc.customer}", "Customer Notification")
    else:
        frappe.log_error(f"Missing document_type or document_name in Notification Log for customer {doc.customer}", "Customer Notification")



app_name = "retailer_app"
service_account_file = frappe.get_app_path(
    app_name,
    "public",
    "firebase",
    "manikchandpartner-c29244c6748c.json",
)

credentials = service_account.Credentials.from_service_account_file(
    service_account_file, scopes=["https://www.googleapis.com/auth/firebase.messaging"]
)


def get_access_token():
    request = google.auth.transport.requests.Request()
    credentials.refresh(request)
    return credentials.token


def send_fcm_notification(device_token, title, body,data):
    fcm_url = "https://fcm.googleapis.com/v1/projects/manikchandpartner/messages:send"
    message = {
        "message": {
            "token": device_token,
            "notification": {"title": title, "body": body},
            "data": data
        }
    }
    headers = {
        "Authorization": "Bearer " + get_access_token(),
        "Content-Type": "application/json",
    }
    response = requests.post(fcm_url, data=json.dumps(message), headers=headers)
    if response.status_code == 200:
        print("success")
        return "Notification sent successfully"
    else:
        return "Notification failed to send"


from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification
import frappe

from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

def send_customer_notification(doc, method):
    customer = doc.customer

    # Get the linked User for the Customer (must be a User email or name)
    customer_user = frappe.db.get_value("Customer", customer, "name")
    if not customer_user:
        frappe.log_error("No linked User for customer", "Customer Notification")
        return

    customer_fcm_token = frappe.db.get_value("Customer", customer, "custom_customer_fcm_token")
    if not customer_fcm_token:
        frappe.log_error(f"No FCM token found for Customer {customer}", "Customer Notification")
        return

    title = "Sales Order Created"
    body = f"Your order has been Confirmed successfully {doc.name} ."

    data = {
        "document_type": doc.doctype,
        "document_name": doc.name,
        "type": "Sales Order"
    }

    # Send FCM notification
    send_fcm_notification(customer_fcm_token, title, body, data)

    # ✅ Proper call for your enqueue_create_notification
    notification_doc = {
        "type": "Alert",
        "document_type": doc.doctype,
        "document_name": doc.name,
        "subject": title,
        "email_content": body,
        "custom_customer_id":customer_user
    }

    enqueue_create_notification("customer@silverbluewater.com", notification_doc)



@frappe.whitelist()
def get_user_notifications(customer_name, limit=None):
    if limit is not None:
        limit = int(limit)
    
    return frappe.get_all(
        "Notification Log",
        filters={"custom_customer_id": customer_name},
        fields=["*"],
        order_by="creation desc",
        limit_page_length=limit  # Pass None to fetch all
    )

    
def send_order_notification(doc, method=None):
    if doc.docstatus  != 1:
        return
    # doc is the submitted Order Delivery Trip
    notified_orders = set()
    if doc.doctype == "Order Delivery Trip":
        for row in doc.delivery_order:
            sales_order = row.sales_order
            if sales_order and sales_order not in notified_orders:
                send_delivery_notifications(sales_order)
                notified_orders.add(sales_order)




def order_trip(deliveryTripId):
    doc=frappe.get_doc("Order Delivery Trip",deliveryTripId)
    for row in doc.delivery_order:
        sales_order = row.sales_order
        if sales_order and sales_order :
            send_delivery_notifications(sales_order)


def send_delivery_notifications(order_name):
    if not frappe.db.exists("Sales Order", order_name):
        frappe.throw("Sales Order not found")

    order = frappe.get_doc("Sales Order", order_name)

    # Get customer FCM token
    customer_fcm_token = frappe.db.get_value("Customer", order.customer, "custom_customer_fcm_token")
    if not customer_fcm_token:
        frappe.log_error(f"No FCM token found for Customer {order.customer}", "Delivery Status Notification")
        return

    delivery_orders = frappe.get_all(
        "Delivery Order",
        filters={
            "sales_order": order.name,
        },
        fields=["name", "stage", "reference_delivery_note"],
    )
    
    for do in delivery_orders:
        status = do.get("stage")
        delivery_note = do.get("reference_delivery_note")
        already_sent = frappe.db.exists(
            "Notification Log",
            {
                "document_type": order.doctype,
                "document_name": order.name,
                "subject": ["like", f"%{status}%"],  # match by status in subject
                "custom_customer_id": order.customer,
            }
        )
        if already_sent:
            continue  
        title = ""
        body = ""
        data = {
            "document_type": order.doctype,
            "document_name": order.name,
            "type": "Sales Order"
        }
        if not title and status == "Partially Delivered":
            title = "Order is Partially Delivered"
            body = "Your order is Partially Delivered."
        elif delivery_note:
            grand_total = frappe.db.get_value("Delivery Note", delivery_note, "rounded_total")
            cash_collection = frappe.get_all(
                "Cash Collection",
                filters={
                    "reference_docname": delivery_note,
                    "amount": ["=", grand_total],
                },
                fields=["name"],
            )
            if cash_collection:
                title = "Order Delivered"
                body = "Your order has been delivered successfully."

        if not title and status == "Out for delivery":
            title = "Order On The Way"
            body = "Your order is on the way!"
        if not title and status == "Delivered":
            title = "Order delivered"
            body = "Your order has been delivered successfully."        
        # ✅ In transit notification (only if no previous notification set)
        if not title and status == "In transit":
            title = "Driver Assigned"
            body = "A delivery driver has been assigned to your order."

        if title and body:
            send_fcm_notification(customer_fcm_token, title, body, data)

            notification_doc = {
                "type": "Alert",
                "document_type": order.doctype,
                "document_name": order.name,
                "subject": title,
                "email_content": body,
                "custom_customer_id": order.customer
            }

            enqueue_create_notification("customer@silverbluewater.com", notification_doc)
            return  # Send only one notification per call


def send_delivery_note_notification(doc, method):
    """
    Send FCM notification to customer when Delivery Note is submitted and cancel/change reason is set.
    """
    if doc.docstatus != 1:   # only run on submit
        return

    reason = (doc.custom_delivery_cancel_reason or "").strip()
    if not reason:
        return

    order_doc = frappe.get_doc("Delivery Note", doc.name)
    sales_order_id = None
    for i in order_doc.items:
        if i.against_sales_order:
            sales_order_id = i.against_sales_order
            break

    customer_fcm_token = frappe.db.get_value("Customer", order_doc.customer, "custom_customer_fcm_token")
    if not customer_fcm_token:
        frappe.log_error(f"No FCM token found for Customer {order_doc.customer}", "Delivery Note Notification")
        return

    title = ""
    body = ""

    if reason == "Delivery Date Change":
        title = "Delivery Date Changed"
        body = "Your delivery date has been changed."

    elif reason == "Not Accepting Order":
        title = "Order Rejected - From Customer"
        body = "Your order has been rejected as you are not accepting the order."

    elif reason == "Other":
        detailed_reason = doc.custom_reason or "No reason provided."
        title = "Order Rejected"
        body = f"Your order has been rejected. Reason: {detailed_reason}"

    if title and body:
        data = {
            "document_type": "Sales Order",
            "document_name": sales_order_id or order_doc.name,
            "type": "Delivery Note",
        }

        # Send push notification
        send_fcm_notification(customer_fcm_token, title, body, data)

        # Store as Notification Log (optional)
        notification_doc = {
            "type": "Alert",
            "document_type": "Sales Order",
            "document_name": sales_order_id or "",
            "subject": title,
            "email_content": body,
            "custom_customer_id": order_doc.customer
        }
        enqueue_create_notification("customer@silverbluewater.com", notification_doc)
