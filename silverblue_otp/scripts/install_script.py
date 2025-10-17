import subprocess
import os
import frappe
from frappe.permissions import add_permission
def install_folium():
    try:
        pip_path = os.path.join("Test-Bench", "env", "bin", "pip")

        if not os.path.exists(pip_path):
            raise Exception(f"Pip path does not exist: {pip_path}")

        subprocess.check_call([pip_path, "install", "folium"])
        print("Folium installed successfully in the Bench environment.")
    except Exception as e:
        print(f"An error occurred while installing Folium: {e}")



def create_delivery_user_role():
    role_name = "Delivery User"
    print(role_name)

    if not frappe.db.exists("Role", role_name):
        frappe.get_doc({
            "doctype": "Role",
            "role_name": role_name,
            "desk_access": 0
        }).insert(ignore_permissions=True)

    permissions_map = {
        "Delivery Trip": {
            "read": 1, "write": 1, "create": 1, "delete": 1, "submit": 1,"email":1,
            "print": 1, "report": 1, "export": 1, "share": 1,"cancel":1,"amend":1
        },
        "Delivery Note": {
            "read": 1, "write": 1, "create": 1, "submit": 1,"Export":1,
            "print": 1, "report": 1, "export": 1, "share": 1,"Amend":1
        },
        "Order Delivery Trip": {
            "read": 1, "write": 1, "create": 1, "submit": 1, "amend": 1,"email":1,"export":1
        },
        "Login with OTP": {
            "read": 1, "write": 1, "create": 1,"select":1
        },
        "Cash Collection": {
            "read": 1, "write": 1, "create": 1,"select":1,"submit":1
        },
        "Customer": {
            "read": 1,"select":1,"export":1
        },
        "Territory": {
            "read": 1,"export":1
        },
         "Address": {
            "read": 1,"export":1,"select":1
        },
          "Driver": {
            "read": 1,"print":1,"report":1
        }
        ,
          "Vehicle": {
            "read": 1,"print":1,"report":1
        },
          "Serial and Batch Bundle": {
            "read": 1,"print":1,"report":1,"write":1,"create":1,"delete":1,
            "export":1,"email":1,"cancel":1,"share":1,"submit":1,
        }
    }

    for doctype, perms in permissions_map.items():
        add_role_permission(doctype, role_name, perms)

    frappe.db.commit()


def add_role_permission(doctype, role, perms, permlevel=0):
    if not frappe.db.exists("Custom DocPerm", {
        "parent": doctype,
        "role": role,
        "permlevel": permlevel
    }):
        doc = frappe.get_doc({
            "doctype": "Custom DocPerm",
            "parent": doctype,
            "role": role,
            "permlevel": permlevel,
            **perms
        })
        doc.insert(ignore_permissions=True)