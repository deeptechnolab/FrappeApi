import frappe
from silverblue_otp.utils.commonAPIs import logged_in_user_details


# Creating Team Request
@frappe.whitelist(allow_guest=True)
def postTR(reqType, content):
    if not reqType or not content:
        return {"status": "error", "message": "Missing required fields"}
    frappe.enqueue(
        "silverblue_otp.py.teamRequest.CreateTeamRequest",
        reqType=reqType,
        content=content,
    )
    return {"status": "success", "message": "Team Request Created Sucessfully!"}


def CreateTeamRequest(reqType, content):
    try:
        # Create a new Team Request document
        team_request = frappe.get_doc(
            {
                "doctype": "Team Request",
                "request_type": reqType,
                "description": content,
                "employee": logged_in_user_details(frappe.session.user).get("employee")
                or None,
            }
        )
        team_request.insert()
        frappe.db.commit()
    except Exception as e:
        frappe.log_error(f"Error creating Team Request: {str(e)}")
        raise


# Getting Team Request
@frappe.whitelist(allow_guest=True)
def getTR(user_id):
    if not user_id:
        return {"status": "error", "message": "Missing required fields"}
    employeeId = logged_in_user_details(user_id).get("employee") or None
    if not employeeId:
        return {"status": "error", "message": "Employee ID not found"}
    final_data = frappe.get_list(
        "Team Request", filters={"employee": employeeId}, fields=["employee", "request_type", "description","creation"]
    )
    if not final_data:
        return {"status": "error", "message": "No Team Requests found"}
    for data in final_data:
        data["creation"] = data["creation"].strftime("%d-%m-%Y")
    return {"status": "success", "data": final_data}
