import requests
import json
import frappe
from google.oauth2 import service_account
import google.auth.transport.requests

app_name = "silverblue_otp"
service_account_file = frappe.get_app_path(
    app_name,
    "public",
    "firebase",
    "manikchand-4e5b9-3df7754ddbd2.json",
)
credentials = service_account.Credentials.from_service_account_file(
    service_account_file, scopes=["https://www.googleapis.com/auth/firebase.messaging"]
)


# Generate Token
def get_access_token():
    request = google.auth.transport.requests.Request()
    credentials.refresh(request)
    return credentials.token


# Send Notification
def send_fcm_notification(device_token, title, body,data):
    fcm_url = "https://fcm.googleapis.com/v1/projects/silver-blue-cc345/messages:send"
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
        return "Notification sent successfully"
    else:
        return "Notification failed to send"

# if __name__ == "__main__":
#     # Replace with actual token, title, body, and data
#     device_token = "csCwn6BRSDmfQufa0slsRn:APA91bHD3ra9StgEsWP_AROE4qif2Z-NFym-IV2XhPLvgiYJrPsh07C264exOSDOwu7aTInj2bEIGbrJKnDnceTGw_drCqTnQrITWgxru-gjZP6r0-Su3wg"
#     title = "Hello"
#     body = "This is a test message"
#     data = {"key1": "value1", "key2": "value2"}
    
#     send_fcm_notification(device_token, title, body, data)