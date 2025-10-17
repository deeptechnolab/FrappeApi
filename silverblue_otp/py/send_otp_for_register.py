import frappe
from frappe import _
import random
from silverblue_otp.py.sms_setting import sms_settings
from werkzeug.security import generate_password_hash
from frappe.utils import now
from datetime import datetime, timedelta
from frappe.utils.password import update_password
from frappe.email.queue import flush
from frappe.core.doctype.activity_log.activity_log import add_authentication_log
from frappe.auth import LoginManager
from frappe.utils import get_datetime


import random, re, json
import frappe
import requests
from frappe import _


@frappe.whitelist(allow_guest=True)
def send_msg(mobile_no, time, msg):
    global otp1
    otp1 = "".join(random.choices("123456789", k=4))  # Generate a random 4-digit OTP

    sms_settings(otp1, mobile_no, msg)  # Send SMS using this method

    contact = frappe.db.get_value(
        "Contact", {"mobile_no": mobile_no}, ["name", "user"], as_dict=True
    )

    otp_check = frappe.db.sql(
        "SELECT name FROM `tabLogin with OTP` WHERE mobile_no = %s", mobile_no
    )
    n1 = ""
    for a in otp_check:
        for b in a:
            n1 = b

    if n1:
        resend = frappe.get_doc("Login with OTP", {"mobile_no": mobile_no})
        resend.otp = otp1
        resend.time = now()
        if contact:
            resend.user_email_address = contact.user
            resend.full_name = contact.name
        resend.save()
        frappe.db.commit()
    else:
        doc1 = frappe.new_doc("Login with OTP")
        doc1.mobile_no = mobile_no
        doc1.otp = otp1
        if contact:
            doc1.user_email_address = contact.user
            doc1.full_name = contact.name
        doc1.time = now()
        doc1.save()
        frappe.db.commit()
    return mobile_no, otp1


@frappe.whitelist(allow_guest=True)
def send_otp(phone_no, time=None, msg=None):
    # Check if mobile number exists in the Contact doctype
    contact = frappe.db.sql(
        "SELECT name FROM `tabContact` WHERE mobile_no = %s", phone_no
    )

    if contact:
        u_mo = phone_no
        send_msg(u_mo, time, msg)
        return u_mo
    else:
        return "Block"


@frappe.whitelist(allow_guest=True)
def resend_otp(u_mo, time, msg):
    send_msg(u_mo, time, msg)
    return u_mo


@frappe.whitelist(allow_guest=True)
def login_with_otp(checkotp, u_mo):
    resend = frappe.get_doc("Login with OTP", {"mobile_no": u_mo})

    check_otp = str(resend.otp)
    check_time = resend.time

    date_format = "%Y-%m-%d %H:%M:%S.%f"

    if isinstance(check_time, datetime):
        ck_time = check_time
    else:
        ck_time = datetime.strptime(check_time, date_format)

    end_date = datetime.now()
    start_date = end_date - timedelta(minutes=10)

    if start_date < ck_time:
        if check_otp == checkotp:
            user_email = frappe.db.sql(
                """
                SELECT user 
                FROM `tabContact` 
                WHERE mobile_no = %s
            """,
                u_mo,
            )

            if user_email:
                user = user_email[0][0]
                login_user(user)

                user_role = frappe.get_doc("User", user)
                role = user_role.role_profile_name
                return role
            else:
                return "Email not found for the provided mobile number."
        else:
            return "Please enter correct OTP"
    else:
        frappe.throw("The opt which you have entered id expired")
        return "Error"


@frappe.whitelist(allow_guest=True)
def send_sms_otp(full_name, mobile_no):
    try:
        data = frappe.db.sql(
            "select username from `tabUser` where username=%s",
            (mobile_no,),
            as_dict=True,
        )

        otp1 = "".join(random.choices("0123456789", k=4))  # random string generated
        msg = 163981

        if len(data) == 0:
            check_data = frappe.db.sql(
                "select name from `tabLogin with OTP` where name=%s",
                (mobile_no,),
                as_dict=True,
            )

            if len(check_data) == 0:
                frappe.log_error("Creating new Login with OTP record", "Debug Info")
                doc = frappe.new_doc("Login with OTP")
                doc.full_name = full_name
                doc.mobile_no = mobile_no
                doc.otp = otp1
                doc.time = now()
                doc.save(ignore_permissions=True)  # Use ignore_permissions if necessary
                frappe.db.commit()
                sms_settings(otp1, mobile_no, msg)  # Send SMS
            else:
                frappe.log_error(
                    "Updating existing Login with OTP record", "Debug Info"
                )
                doc = frappe.get_doc("Login with OTP", mobile_no)
                doc.full_name = full_name
                doc.mobile_no = mobile_no
                doc.otp = otp1
                doc.time = now()
                doc.save(ignore_permissions=True)
                frappe.db.commit()
                sms_settings(otp1, mobile_no, msg)  # Send SMS

            frappe.local.response["http_status_code"] = 200
            return {"message": "Otp Sent successfully", "status": 200}
        else:
            frappe.local.response["http_status_code"] = 203
            return {
                "message": "You are already registered, Please login to proceed.",
                "status": 203,
            }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "OTP Sending Error")
        frappe.local.response["http_status_code"] = 500
        return {"message": f"An error occurred: {str(e)}", "status": 500}


@frappe.whitelist(allow_guest=True)
def check_otp(mobile_otp, mobile_no):
    from datetime import datetime, timedelta
    from frappe.utils import now
    import frappe
    import traceback

    try:
        # Fetch OTP data for the provided mobile number
        get_data = frappe.get_doc("Login with OTP", mobile_no)
        otp_time = datetime.strptime(get_data.time, "%Y-%m-%d %H:%M:%S.%f")
        current_time = datetime.strptime(now(), "%Y-%m-%d %H:%M:%S.%f")

        # Check if the OTP is within the 180 seconds (3 minutes) validity window
        if current_time - otp_time <= timedelta(seconds=180):
            if get_data.otp == mobile_otp:
                try:
                    # Check if user already exists
                    if not frappe.db.exists("User", {"username": mobile_no}):
                        # Create a new user
                        new_user = frappe.new_doc("User")
                        new_user.email = f"{mobile_no}@no.email"
                        new_user.username = mobile_no
                        new_user.first_name = get_data.full_name
                        new_user.mobile_no = mobile_no
                        new_user.phone = mobile_no
                        new_user.send_welcome_email = 0
                        new_user.new_password = f"Migoo@{mobile_no}"
                        new_user.save(ignore_permissions=True)

                        # Commit the changes
                        frappe.db.commit()

                        # Log the user in
                        # login_user(new_user.name)

                        return {"status": 200, "message": "Success"}
                    else:
                        return {"status": 203, "message": "User already exists"}
                except Exception as user_creation_error:
                    print(traceback.format_exc())  # Print the full stack trace
                    return {
                        "status": 500,
                        "message": f"Error creating user: {user_creation_error}",
                    }
            else:
                return {"status": 203, "message": "Please enter correct OTP"}
        else:
            return {"status": 203, "message": "Your OTP is expired"}
    except Exception as e:
        print(traceback.format_exc())  # Print the full stack trace
        return {
            "status": 500,
            "message": f"An error occurred during OTP verification: {e}",
        }


# checking user
@frappe.whitelist(allow_guest=True)
def login_user(user):
    number = frappe.db.get_value("Contact", {"user": user}, "mobile_no")
    frappe.local.login_manager.user = user
    frappe.local.login_manager.post_login()
    frappe.db.commit()

    user_name = frappe.db.get_value("User", user, "first_name")
    subject = f"{user_name} logged in"

    if number:
        add_authentication_log(subject, user)

    login_token = frappe.generate_hash(length=32)
    frappe.cache().set_value(
        f"login_token:{login_token}", frappe.local.session.sid, expires_in_sec=120
    )

    login_via_token(login_token, number, user)


@frappe.whitelist(allow_guest=True)
def login_via_token(login_token: str, number, user):
    sid = frappe.cache().get_value(f"login_token:{login_token}", expires=True)
    if not sid:
        frappe.respond_as_web_page(
            _("Invalid Request"), _("Invalid Login Token"), http_status_code=417
        )
        return

    frappe.local.form_dict.sid = sid
    frappe.local.login_manager = LoginManager()
    return True


import frappe
from frappe.utils import now_datetime, get_url
from frappe.utils.data import sha256_hash
from frappe import auth
from frappe.core.doctype.user.user import get_perm_info


@frappe.whitelist(allow_guest=True)
def login(usr, pwd, fcm_token=None):
    """Login and generate dynamic API key and secret with caching."""
    try:
        
        login_manager = frappe.auth.LoginManager()
        login_manager.authenticate(user=usr, pwd=pwd)
        login_manager.post_login()
    
        cache_key = f"user_session:{usr}"
        cached_data = frappe.cache().get_value(cache_key)

        user = frappe.get_doc("User", frappe.session.user)
        user.user_fcm_token = fcm_token
        user.save()
        frappe.db.commit()

        # if cached_data:
        #     frappe.response["message"] = cached_data
        #     return

        # Ensure API keys exist
        if not user.api_key or not user.get_password("api_secret"):
            api_keys = generate_user_api_keys(user.name)
        else:
            api_keys = {
                "api_key": user.api_key,
                "api_secret": user.get_password("api_secret"),
            }

        employee = frappe.get_all(
            "Employee", filters={"user_id": user.name}, fields=["name","custom_instances"]
        )
        employee_id = employee[0].name if employee else None
        sales_person = (
            frappe.db.get_value("Sales Person", {"employee": employee_id}, "name")
            if employee_id
            else None
        )
        instance_data = None
        if employee and employee[0].custom_instances:
            try:
                instance_doc = frappe.get_doc("Instances", employee[0].custom_instances)
                instance_data = instance_doc.instance
            except frappe.DoesNotExistError:
                instance_data = None
        else:
            instance_data = None
        response_data = {
            "success_key": 1,
            "message": "Authentication successful",
            "user":frappe.session.user,
            "sid": frappe.session.sid,
            "api_key": api_keys["api_key"],
            "api_secret": api_keys["api_secret"],
            "username": user.username,
            "email": user.email,
            "employee_id": employee_id,
            "instance": instance_data,
            "sales_person": sales_person,
            "roles": frappe.get_roles(user.name),
        }
        print("\n\n\n\n\n\n\n",frappe.session.user)
        frappe.cache().set_value(cache_key, response_data)
        frappe.response["message"] = response_data

    except frappe.exceptions.AuthenticationError:
        frappe.clear_messages()
        frappe.local.response["message"] = {
            "success_key": 0,
            "message": "Login failed. Please check your email and password",
        }


@frappe.whitelist(allow_guest=True)
def role_permission(email):
    try:
        user = frappe.get_doc("User", email)
        roles = frappe.get_roles(user.name)
        mobile_roles = []

        for role in roles:
            role_doc = frappe.get_doc("Role", role)
            if role_doc.mobile_user:
                mobile_roles.append(role)

        role_permissions = {}
        for role in mobile_roles:
            formatted_role = role.replace(" ", "_")
            role_permissions[formatted_role] = get_perm_info(role=role)

        permission_values = []
        for key, value in role_permissions.items():
            permission_values.extend(value)

        doc_list = []
        for permissions in permission_values:
            doc_list.append(permissions.parent)
        permission = []
        for permissions in permission_values:
            parent_name = permissions.parent.replace(" ", "_").lower()

            if permissions.read:
                permission.append(f"{parent_name}_read")
            if permissions.write:
                permission.append(f"{parent_name}_write")
            if permissions.delete:
                permission.append(f"{parent_name}_delete")
            if permissions.create:
                permission.append(f"{parent_name}_create")
            if permissions.submit:
                permission.append(f"{parent_name}_submit")
        frappe.response["message"] = {
            "success_key": 1,
            "doc_list": doc_list,
            # "permission": permission_values,
            "roles": mobile_roles,
            "permissions": permission,
        }
    except frappe.exceptions.AuthenticationError:
        frappe.clear_messages()
        frappe.local.response["message"] = {
            "success_key": 0,
            "message": "ERROR",
        }

@frappe.whitelist( methods=["GET"])
@frappe.read_only()
def list(customer_id=None):
    return "test"
    # try:
    #     query_args = query_builder(None, None, 0, None, None)
    #     product_data = get_product_filter_data(query_args)
    #     product_list = tune_data(product_data, 0) or []
    #     print("\n\n\n\n\n",frappe.session)
    #     always_remove_fields = ["item_name", "variant_of", "route", "has_variants", "ranking", "web_long_description", "short_description", "website_warehouse"]  
    #     guest_remove_fields = ["formatted_mrp", "formatted_price", "price_list_rate", "web_price", "discount_percentage", "discount_label", "uom_conversion"]
    #     for product in product_list:
    #         for field in always_remove_fields:
    #             product.pop(field, None)
    #         if not customer_id:
    #             for field in guest_remove_fields:
    #                 product.pop(field, None)

    #     response = {
    #         "success": True,
    #         "data": {
    #             "product_list": product_list
    #         }
    #     }

    #     frappe.local.response["http_status_code"] = 200
    #     return response

    # except Exception as e:
    #     frappe.log_error(frappe.get_traceback(), "Products API Error")
    #     frappe.local.response["http_status_code"] = 500
    #     return {
    #         "success": False,
    #         "message": _("Internal Server Error"),
    #         "error": str(e)
    #     }


def generate_user_api_keys(user):
    try:
        user_details = frappe.get_doc("User", user)

        # Step 1: Remove existing API key and secret
        user_details.api_key = None
        user_details.api_secret = None
        user_details.save()
        frappe.db.commit()

        # Step 2: Generate new API key and secret
        api_secret = frappe.generate_hash(length=15)
        api_key = frappe.generate_hash(length=15)

        user_details.api_key = api_key
        user_details.api_secret = api_secret
        user_details.save()
        frappe.db.commit()

        # Debugging statement
        frappe.logger().info(f"Generated API Key: {api_key}, API Secret: {api_secret}")

        return {"api_key": api_key, "api_secret": api_secret}
    except Exception as e:
        frappe.logger().error(f"Error in API key generation: {str(e)}")
        return {"error": str(e)}


@frappe.whitelist()
def send_otp_for_password_reset(m_no, full_name):
    """Send OTP to the user's mobile number for password reset."""
    # Generate a 4-digit OTP
    otp = "".join(random.choices("0123456789", k=4))

    # Check if the OTP record already exists for the given mobile number
    check_data = frappe.db.get_value("Login with OTP", {"mobile_no": m_no}, "name")
    msg = 163981
    if not check_data:
        # Log info about creating a new OTP record
        frappe.log_error("Creating new Login with OTP record", "Debug Info")

        # Create a new OTP record if it doesn't exist
        doc = frappe.new_doc("Login with OTP")
        doc.full_name = full_name
        doc.mobile_no = m_no
        doc.otp = otp
        doc.time = now()
        doc.save(ignore_permissions=True)

        # Send SMS
        sms_settings(otp, m_no, msg)
    else:
        # Log info about updating an existing OTP record
        frappe.log_error("Updating existing Login with OTP record", "Debug Info")
        # Update the existing OTP record
        doc = frappe.get_doc("Login with OTP", check_data)
        doc.full_name = full_name
        doc.mobile_no = m_no
        doc.otp = otp
        doc.time = now()
        doc.save(ignore_permissions=True)

        # Send SMS
        sms_settings(otp, m_no, msg)

    frappe.db.commit()
    frappe.local.response["http_status_code"] = 200
    return {"message": "OTP sent successfully", "status": 200}


# @frappe.whitelist(allow_guest=True)
# def reset_password(mobile_no, otp, send_email=False, password_expired=False):
#     try:
#         # Fetch the username associated with the provided mobile number
#         username = frappe.db.get_value("User", {"mobile_no": mobile_no}, "name")

#         # Check if a user with the given mobile number exists
#         if not username:
#             frappe.throw("User with this mobile number does not exist.")

#         # Fetch the user document using the username
#         user = frappe.get_doc("User", username)

#         # Verify the OTP entered by the user
#         if not verify_otp(mobile_no, otp):
#             frappe.throw("Invalid OTP. Please try again.")  # Stop the process if OTP is incorrect.

#         # Check if there is an existing reset key and if it's valid
#         if user.reset_password_key:
#             frappe.throw("The reset password link has either been used before or is invalid.")

#         # OTP verified, proceed with password reset
#         key = frappe.generate_hash()
#         hashed_key = sha256_hash(key)

#         # Save the hashed reset password key to the user document
#         user.db_set("reset_password_key", hashed_key, commit=True)
#         user.db_set("last_reset_password_key_generated_on", now_datetime(), commit=True)

#         # Reload the user document to confirm the changes
#         user.reload()

#         url = "/update-password?key=" + key
#         if password_expired:
#             url = "/update-password?key=" + key + "&password_expired=true"

#         link = get_url(url)

#         return {"message": "Password reset link generated successfully.", "link": link, "status": 200}

#     except frappe.DoesNotExistError:
#         frappe.throw("User not found. Please check the mobile number.")

#     except Exception as e:
#         frappe.log_error(f"Error resetting password: {str(e)}", "Reset Password Error")
#         frappe.throw("An error occurred while resetting the password. Please try again later.")


@frappe.whitelist(allow_guest=True)
def verify_otp(mobile_no, entered_otp):

    stored_otp = frappe.cache().get_value(f"otp_{mobile_no}")

    if not stored_otp:
        otp_doc = frappe.get_doc("Login with OTP", {"name": mobile_no})
        stored_otp = otp_doc.otp if otp_doc else None

    return entered_otp == stored_otp


@frappe.whitelist(allow_guest=True)
def reset_password(mobile_no, otp, send_email=False, password_expired=False):
    try:
        # Fetch the username associated with the provided mobile number
        username = frappe.db.get_value("User", {"mobile_no": mobile_no}, "name")

        # Check if a user with the given mobile number exists
        if not username:
            frappe.throw("User with this mobile number does not exist.")

        # Fetch the user document using the username
        user = frappe.get_doc("User", username)

        # Verify the OTP entered by the user
        if not verify_otp(mobile_no, otp):
            frappe.throw(
                "Invalid OTP. Please try again."
            )  # Stop the process if OTP is incorrect.

        # Check if there is an existing reset key and clear it (to avoid old key issues)
        if user.reset_password_key:
            user.db_set("reset_password_key", None, commit=True)

        # OTP verified, proceed with password reset by generating a new reset key
        key = frappe.generate_hash()
        hashed_key = sha256_hash(key)

        # Save the hashed reset password key to the user document
        user.db_set("reset_password_key", hashed_key, commit=True)
        user.db_set("last_reset_password_key_generated_on", now_datetime(), commit=True)

        # Reload the user document to confirm the changes
        user.reload()

        return {
            "message": "OTP verified. Use this key to reset your password.",
            "reset_key": key,
            "status": 200,
        }

    except frappe.DoesNotExistError:
        frappe.throw("User not found. Please check the mobile number.")

    except Exception as e:
        frappe.log_error(f"Error resetting password: {str(e)}", "Reset Password Error")
        frappe.throw(
            "An error occurred while resetting the password. Please try again later."
        )


@frappe.whitelist(allow_guest=True)
def update_password_with_key(reset_key, new_password):
    try:
        # Search for the user with the reset_key
        user = frappe.get_all(
            "User", filters={"reset_password_key": sha256_hash(reset_key)}, limit=1
        )

        if not user:
            frappe.throw("Invalid reset key.")

        # Fetch the user document
        user_doc = frappe.get_doc("User", user[0].name)

        # Update the password
        user_doc.db_set("new_password", new_password)
        user_doc.db_set(
            "reset_password_key", None
        )  # Clear the reset key after updating password
        frappe.db.commit()
        return {"message": "Password updated successfully.", "status": 200}

    except Exception as e:
        frappe.log_error(f"Error updating password: {str(e)}", "Update Password Error")
        frappe.throw(
            "An error occurred while updating the password. Please try again later."
        )


@frappe.whitelist()
def send_otp_via_email(receiverEmail, doctype, CustomerName, AdvanceAmount):
    random4Digit = random.randint(100000, 999999)
    frappe.sendmail(
        recipients=receiverEmail,
        subject=frappe._("OTP Verification"),
        template="otp_format",
        args=dict(
            customer_name=CustomerName,
            advance_amount=AdvanceAmount,
            otpNumber=random4Digit,
        ),
        header=("OTP Verification"),
        now=True,
    )
    loginRecord = frappe.new_doc("Login with OTP")
    loginRecord.reference_doctype = doctype
    loginRecord.reference_docname = CustomerName
    loginRecord.otp = random4Digit
    loginRecord.time = frappe.utils.now_datetime()
    loginRecord.insert()
    frappe.db.commit()


import re


@frappe.whitelist()
def send_otp_via_sms(doctype, AdvanceAmount, CustomerName=None, employee=None):
    random4Digit = random.randint(100000, 999999)

    if employee:
        employee_email = frappe.db.get_value("Employee", employee, "user_id")
    mobile_no = None

    if employee:
        contact_name = frappe.db.get_value("Contact", {"user": employee_email}, "name")
        if contact_name:
            mobile_no = frappe.db.get_value(
                "Contact Phone",
                {
                    "parent": contact_name,
                    "parentfield": "phone_nos",
                    "is_primary_mobile_no": 1,
                },
                "phone",
            )
    elif CustomerName:
        contact_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": doctype,
                "link_name": CustomerName,
                "parenttype": "Contact",
            },
            "parent",
        )
        if contact_name:
            mobile_no = frappe.db.get_value(
                "Contact Phone",
                {
                    "parent": contact_name,
                    "parentfield": "phone_nos",
                    "is_primary_mobile_no": 1,
                },
                "phone",
            )

    if not mobile_no:
        frappe.throw("Mobile number not found for the given Employee or Customer.")
    if mobile_no:
        mobile_no = re.sub(r"^\+?91[-\s]?", "", mobile_no)

    msg = f"Dear {CustomerName}, your advance amount is {AdvanceAmount}. Your OTP is: {random4Digit}"
    sms_settings(random4Digit, mobile_no, msg)

    otp_record_name = frappe.db.get_value(
        "Login with OTP", {"mobile_no": mobile_no}, "name"
    )

    if otp_record_name:
        loginRecord = frappe.get_doc("Login with OTP", otp_record_name)
        loginRecord.otp = random4Digit
        loginRecord.full_name = CustomerName or employee
        loginRecord.time = frappe.utils.now_datetime()
        loginRecord.save()
        frappe.db.commit()
    else:
        loginRecord = frappe.new_doc("Login with OTP")
        loginRecord.mobile_no = mobile_no
        loginRecord.full_name = CustomerName or employee
        loginRecord.otp = random4Digit
        loginRecord.time = frappe.utils.now_datetime()
        loginRecord.insert()
        frappe.db.commit()

    return mobile_no, random4Digit


import re

import re
from datetime import datetime, timedelta
import frappe
from frappe.utils import get_datetime


@frappe.whitelist(allow_guest=True)
def verify_advance_payment(otp, customerName, date=None, doctype=None):
    # Handle date: if not provided, use current datetime
    try:
        date = get_datetime(date) if date else datetime.now()
    except Exception as e:
        return {"message": f"Invalid date provided: {str(e)}", "status": False}

    # Define the time window ±90 seconds
    time_window_start = date - timedelta(seconds=90)
    time_window_end = date + timedelta(seconds=90)

    # Fetch mobile number
    mobile_no_result = frappe.db.sql(
        """
        SELECT c.mobile_no
        FROM `tabDynamic Link` dl
        JOIN `tabContact` c ON dl.parent = c.name
        WHERE dl.link_name = %s 
        AND dl.parenttype = 'Contact'
    """,
        (customerName,),
    )

    if not mobile_no_result:
        return {"message": "Mobile number not found", "status": False}

    # Clean mobile number (remove +91 or 91 prefix)
    mobile_no = mobile_no_result[0][0]
    number = re.sub(r"^\+?91[-]?", "", mobile_no)

    # Look up OTP in the valid time range
    raw_results = frappe.get_all(
        "Login with OTP",
        filters={"otp": int(otp)},
        fields=["mobile_no", "name", "creation"],
        order_by="creation desc",
    )

    # Normalize and match manually
    matched_result = next(
        (r for r in raw_results if re.sub(r"^\+?91[-]?", "", r.mobile_no) == number),
        None,
    )

    if matched_result:
        return {"message": "OTP Verified", "status": True}
    else:
        return {"message": "OTP Not Verified", "status": False}


@frappe.whitelist(allow_guest=True)
def logout():
    user_email = frappe.session.user

    frappe.local.login_manager.logout()
    frappe.db.set_value("User", user_email, "user_fcm_token", None)

    employee_data = frappe.db.get_value(
        "Employee", {"user_id": user_email}, ["name", "status"], as_dict=True
    )

    # Disable Sales Person
    sp_name = frappe.db.get_value("Sales Person", {"employee": employee_data.name})

    if sp_name:
        # Not Working Route
        route = frappe.db.get_value(
            "Route Allocation",
            {"sales_person": sp_name, "status": "Working"},
            "name",
        )
        if route:
            frappe.db.set_value("Route Allocation", route, "status", "Not Working")

    if employee_data and employee_data.status != "Active":
        original_user = frappe.session.user
        frappe.set_user("Administrator")

        try:
            # Disable User
            user = frappe.get_doc("User", user_email)
            if user.enabled:
                user.enabled = 0
                user.save(ignore_permissions=True)

            # Disable Sales Person
            sp_name = frappe.db.get_value(
                "Sales Person", {"employee": employee_data.name}
            )
            if sp_name:
                sp_doc = frappe.get_doc("Sales Person", sp_name)
                if sp_doc.enabled:
                    sp_doc.enabled = 0
                    sp_doc.save(ignore_permissions=True)

            driver = frappe.db.get_value(
                "Driver",
                {"employee": employee_data.name},
                ["name", "status"],
                as_dict=True,
            )
            if driver:
                driver_doc = frappe.get_doc("Driver", driver)

                driver_status = (
                    "Left"
                    if employee_data.status == "Inactive"
                    else employee_data.status
                )
                driver_doc.status = driver_status
                driver_doc.save(ignore_permissions=True)
                frappe.db.commit()

        finally:
            frappe.set_user(original_user)

    return {"message": "Logged out successfully."}


@frappe.whitelist(allow_guest=True)
def send_otp_via_whatsapp(
    doctype,
    AdvanceAmount,
    grand_total,
    CustomerName=None,
    employee=None,
    sales_person=None,
):
    random4Digit = random.randint(100000, 999999)
    # sales_person_name = None
    if employee:
        employee_name = frappe.db.get_value("Employee", employee, "employee_name")

    # Fetch mobile number
    mobile_no = None
    full_name = CustomerName or employee

    # if employee:
    #     pass
    # employee_email = frappe.db.get_value("Employee", employee, "user_id")
    # contact_name = frappe.db.get_value("Contact", {"user": employee_email}, "name")
    # if contact_name:
    #     mobile_no = frappe.db.get_value("Contact Phone", {
    #         "parent": contact_name,
    #         "parentfield": "phone_nos",
    #         "is_primary_mobile_no": 1
    #     }, "phone")
    if CustomerName:
        contact_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": doctype,
                "link_name": CustomerName,
                "parenttype": "Contact",
            },
            "parent",
        )
        if contact_name:
            mobile_no = frappe.db.get_value(
                "Contact Phone",
                {
                    "parent": contact_name,
                    "parentfield": "phone_nos",
                    "is_primary_mobile_no": 1,
                },
                "phone",
            )

    if not mobile_no:
        frappe.throw("Mobile number not found for the given Employee or Customer.")
    customer_name = frappe.db.get_value("Customer", CustomerName, "customer_name")
    mobile_no = re.sub(r"^\+?91[-\s]?", "", mobile_no)

    otp_record_name = frappe.db.get_value(
        "Login with OTP", {"mobile_no": mobile_no}, "name"
    )
    if otp_record_name:
        login_record = frappe.get_doc("Login with OTP", otp_record_name)
        login_record.otp = random4Digit
        login_record.full_name = full_name
        login_record.time = frappe.utils.now_datetime()
        login_record.save()
    else:
        login_record = frappe.new_doc("Login with OTP")
        login_record.mobile_no = mobile_no
        login_record.full_name = full_name
        login_record.otp = random4Digit
        login_record.time = frappe.utils.now_datetime()
        login_record.insert()

    frappe.db.commit()
    template_name = "cashcollection_"
    whatsapp_template = frappe.get_doc("WhatsApp Templates", template_name)
    if not whatsapp_template:
        frappe.msgprint(_("No WhatsApp Template Found!"))
        return
    whatsapp_template.message

    # Prepare WhatsApp message payload
    parameters = [
        {"name": "customer_name", "value": customer_name},
        {"name": "Sales_Person_Name", "value": employee_name or "Sales Person"},
        {"name": "Amount", "value": str(AdvanceAmount)},
        {"name": "Total_Amount", "value": grand_total},
        {"name": "OTP", "value": str(random4Digit)},
    ]

    payload = {
        "template_name": template_name,  # Your WhatsApp template name
        "broadcast_name": "OTP Message",
        "parameters": parameters,
    }

    # Send WhatsApp message
    # send_whatsapp_message(mobile_no, payload)
    response = send_whatsapp_message(mobile_no, payload)
    return {"mobile_no": mobile_no, "otp": random4Digit, "whatsapp_response": response}

    # print(send_whatsapp_message)
    # return mobile_no, random4Digit


def send_whatsapp_message(phone_number, message_payload):
    """Send a WhatsApp message using the WATI API with the given payload."""
    try:
        whatsapp_settings = frappe.get_doc("WhatsApp Settings")
        access_token = whatsapp_settings.access_token
        api_endpoint = whatsapp_settings.api_endpoint
        version = whatsapp_settings.version
        name_type = whatsapp_settings.name_type

        api_url = f"{api_endpoint}/{name_type}/{version}/sendTemplateMessage?whatsappNumber={phone_number}"

        payload = json.dumps(message_payload)

        headers = {
            "Content-Type": "application/json-patch+json",
            "Authorization": f"{access_token}",
        }

        response = requests.post(api_url, data=payload, headers=headers)

        if response.status_code == 200:
            message = {
                "success": "WhatsApp message sent successfully to {0}".format(
                    phone_number
                ),
                "status": True,
            }
            return message
        else:
            frappe.msgprint(
                _("Failed to send WhatsApp message. Response: {0}").format(
                    response.text
                )
            )
            frappe.log_error(
                _("WATI API Error: {0}").format(response.text), "WhatsApp Send Error"
            )
            message = {
                "error": "Failed to send WhatsApp message. Response: {0}".format(
                    response.text
                ),
                "status": False,
            }
            return message

    except Exception as e:
        frappe.log_error(
            _("Failed to send WhatsApp message: {0}").format(str(e)),
            "WhatsApp Send Error",
        )
        frappe.msgprint(
            _("Failed to send WhatsApp message. Please check the logs for details.")
        )
        return False


import frappe


@frappe.whitelist(allow_guest=True)
def register_user(
    email, first_name, middle_name, last_name, mobile_no, birth_date, gender
):
    if frappe.db.exists("User", email):
        frappe.throw(_("User with this email already exists."))

    user = frappe.get_doc(
        {
            "doctype": "User",
            "email": email,
            "first_name": first_name,
            "middle_name": middle_name,
            "last_name": last_name,
            "gender": gender,
            "mobile_no": mobile_no,
            "birth_date": birth_date,
            "send_welcome_email": 0,
        }
    )

    user.insert(ignore_permissions=True)
    frappe.db.commit()
    return {
        "status": "success",
        "message": "User registered successfully.",
        "user_name": user.name,
    }


from frappe.utils.password import update_password


@frappe.whitelist(allow_guest=True)
def set_password(user_name, password):
    try:
        user = frappe.get_doc("User", user_name)
        update_password(user_name, password)  # This will securely update the password
        return {"status": "success", "message": "Password updated successfully."}
    except frappe.DoesNotExistError:
        return {"status": "error", "message": f"User '{user_name}' not found."}


import random
import frappe
from frappe.utils import now


@frappe.whitelist(allow_guest=True)
def request_password_reset(email):
    user = frappe.db.get_value(
        "User", {"email": email}, ["name", "email"], as_dict=True
    )
    if not user:
        frappe.throw(_("User with this email does not exist."))

    otp = random.randint(100000, 999999)

    existing_otp_doc = frappe.db.get_value(
        "Login with OTP", {"user_email_address": email}, "name"
    )

    if existing_otp_doc:
        doc = frappe.get_doc("Login with OTP", existing_otp_doc)
        doc.otp = otp
        # doc.time = now()
        doc.save(ignore_permissions=True)
    else:
        doc = frappe.get_doc(
            {
                "doctype": "Login with OTP",
                "user_email_address": email,
                "otp": otp,
                # "time": now()
            }
        )
        doc.insert(ignore_permissions=True)

    frappe.db.commit()

    frappe.sendmail(
        recipients=email,
        subject="Password Reset OTP",
        message=f"Your OTP for resetting the password is: {otp}",
    )

    return {"status": "success", "message": "OTP sent to your email."}


@frappe.whitelist(allow_guest=True)
def otp_verified(otp, email):
    otp_doc = frappe.db.get_value(
        "Login with OTP",
        {"user_email_address": email, "otp": otp},
        ["name", "time"],
        as_dict=True,
    )
    print("\n\n\n\n\n\n", otp_doc)
    if not otp_doc:
        frappe.throw(_("Invalid OTP."))
    # frappe.delete_doc("Login with OTP", otp_doc.name)
    return {"status": "success", "message": "Otp Verified"}


from frappe.utils.password import update_password


@frappe.whitelist(allow_guest=True)
def reset_password(email, new_password):

    user = frappe.get_doc("User", email)
    update_password(user.name, new_password)

    frappe.db.commit()

    return {"status": "success", "message": "Password reset successfully."}
