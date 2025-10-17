import frappe
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from silverblue_otp.py.sendNotification import send_fcm_notification
 
# def sendNotification(doc, method):
#     user_fcm_token = frappe.db.get_value("User", {"name": doc.for_user}, "user_fcm_token")
#     notification_settings_shiftType = frappe.get_list("Notification Settings", filters={"name": doc.for_user}, fields=["*"])
#     userShift = frappe.db.get_value("Employee", {'user_id': doc.for_user}, "default_shift")
#     if not userShift:
#         frappe.log_error(f"No shift found for user {doc.for_user}", "Debug Hook")
#         return
#     if notification_settings_shiftType[0].get("custom_send_notification_based_on") == "Shift Type":
#         shiftStartTime = frappe.db.get_value("Shift Type", {'name': userShift}, "start_time")
#         shiftEndTime = frappe.db.get_value("Shift Type", {'name': userShift}, "end_time")
#     else:
#         shiftStartTime = notification_settings_shiftType[0].get("custom_from")
#         shiftEndTime = notification_settings_shiftType[0].get("custom_to")
#     if shiftStartTime is None or shiftEndTime is None:
#         frappe.log_error(f"Shift timing not found for shift {userShift}", "Debug Hook")
#         return
#     now = datetime.now()
#     current_time = timedelta(hours=now.hour, minutes=now.minute, seconds=now.second)
#     if shiftStartTime <= current_time <= shiftEndTime:
#         final_data = {}
#         if user_fcm_token and doc.document_type and doc.document_name:
#             subject = doc.subject  
#             email_content = BeautifulSoup(doc.email_content, "html.parser").get_text()
#             final_data["type"] = doc.custom_mobile_module
#             final_data["document_type"] = doc.document_type
#             final_data["name"] = doc.document_name     
#             send_fcm_notification(user_fcm_token, subject, email_content, final_data)
#             frappe.log_error(f"FCM Notification Sent to {doc.for_user}", "Debug Hook")
#     else:
#         frappe.log_error(f"Current time {current_time} is outside shift {shiftStartTime} - {shiftEndTime}", "Debug Hook")
def sendNotification(doc, method):
    user_fcm_token = frappe.db.get_value("User", {"name": doc.for_user}, "user_fcm_token")
    has_employee_role = frappe.db.exists(
        "Has Role",
        {"parent": doc.for_user, "role": "Employee"}
    )
    if has_employee_role:
        notification_settings_shiftType = frappe.get_list(
            "Notification Settings",
            filters={"name": doc.for_user},
            fields=["*"]
        )
        userShift = frappe.db.get_value("Employee", {'user_id': doc.for_user}, "default_shift")
        if not userShift:
            frappe.log_error(f"No shift found for user {doc.for_user}", "Debug Hook")
            return
        if notification_settings_shiftType and notification_settings_shiftType[0].get("custom_send_notification_based_on") == "Shift Type":
            shiftStartTime = frappe.db.get_value("Shift Type", {'name': userShift}, "start_time")
            shiftEndTime = frappe.db.get_value("Shift Type", {'name': userShift}, "end_time")
        else:
            shiftStartTime = notification_settings_shiftType[0].get("custom_from") if notification_settings_shiftType else None
            shiftEndTime = notification_settings_shiftType[0].get("custom_to") if notification_settings_shiftType else None

        if shiftStartTime is None or shiftEndTime is None:
            frappe.log_error(f"Shift timing not found for shift {userShift}", "Debug Hook")
            return
        now = datetime.now()
        current_time = timedelta(hours=now.hour, minutes=now.minute, seconds=now.second)
        if shiftStartTime <= current_time <= shiftEndTime:
            if user_fcm_token and doc.document_type and doc.document_name:
                subject = doc.subject  
                email_content = BeautifulSoup(doc.email_content, "html.parser").get_text()
                final_data = {
                    "type": doc.custom_mobile_module,
                    "document_type": doc.document_type,
                    "name": doc.document_name
                }
                send_fcm_notification(user_fcm_token, subject, email_content, final_data)
                frappe.log_error(f"FCM Notification Sent to {doc.for_user}", "Debug Hook")
        else:
            frappe.log_error(f"Current time {current_time} is outside shift {shiftStartTime} - {shiftEndTime}", "Debug Hook")

    else:
        pass

# Fetch record based on ID for notification
@frappe.whitelist(allow_guest=True)
def fetchNotiId(doctype, recordId):
    return frappe.get_list(doctype, filters={"name" : recordId}, fields=["*"])
 
# Fetch the notification logs
@frappe.whitelist(allow_guest=True)
def fetchUserWiseNoti(user_id, limit=10):
    return frappe.get_list("Notification Log", filters={"for_user" : user_id}, limit=limit, fields=["*"])

