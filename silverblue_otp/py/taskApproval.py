import frappe


@frappe.whitelist(allow_guest=True)
def approval_pending_tasks_list(start_date=None, end_date=None):
    result = {}

    filters = {
            "custom_approval_name": frappe.session.user,
            "status": "Approval Pending",
            "is_group": 1,

        },
    

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

        
    approval_pending_tasks_list = frappe.db.count("Task", filters=filters)
    result.update({"value": approval_pending_tasks_list})
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    result.update({"user": frappe.session.user})
    return result


@frappe.whitelist(allow_guest=True)
def my_approval_pending_tasks_list(start_date=None, end_date=None):
    result = {}

    filters = {
            "custom_user_name": frappe.session.user,
            "status": "Approval Pending",
            "is_group": 1,
        }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_pending_tasks_list = frappe.db.count(
        "Task",
        filters=filters,
    )
    result.update({"value": approval_pending_tasks_list})
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    return result

@frappe.whitelist(allow_guest=True)
def approval_rejected_tasks_list(start_date=None, end_date=None):
    result = {}

    filters = {
         "custom_approval_name": frappe.session.user,
            "status": "Approval Rejected",
            "is_group": 1,
    }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_rejected_tasks_list = frappe.db.count(
        "Task",
        filters=filters,
    )
    result.update({"value": approval_rejected_tasks_list})
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    return result


@frappe.whitelist(allow_guest=True)
def approval_done_tasks_list(start_date=None, end_date=None):
    result = {}

    filters = {
          "custom_approval_name": frappe.session.user,
            "status": "Approval Done",
            "is_group": 1,
    }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
        
    approval_done_tasks_list = frappe.db.count(
        "Task",
        filters=filters,
    )
    result.update({"value": approval_done_tasks_list})
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    return result


@frappe.whitelist(allow_guest=True)
def approval_hold_tasks_list(start_date=None, end_date=None):
    result = {}

    filters = {
          "custom_approval_name": frappe.session.user,
            "status": "Approval Hold",
            "is_group": 1,
    }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
        
    approval_hold_tasks_list = frappe.db.count(
        "Task",
        filters=filters,
    )
    result.update({"value": approval_hold_tasks_list})
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    return result

@frappe.whitelist()
def approval_pending_tasks_list_team(start_date=None ,end_date=None):
    frappe.session.user = frappe.session.user
    result = {}
    if frappe.session.user == "Administrator":
        result.update(
            {
                "value": 0,
            }
        )
        result.update(
            {
                "route_options": {
                    "custom_approval_name": ["!=", frappe.session.user],
                    "status": "Approval Pending",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": ["task"]})
        return result

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    if not employee:
        result.update(
            {
                "value": 0,
            }
        )
        return result

    def get_nested_employees(employee_name):
        direct_reports = frappe.db.get_list(
            "Employee",
            filters={"reports_to": employee_name},
            fields=["user_id", "name"],
        )

        all_reports = []
        for emp in direct_reports:
            all_reports.append(emp)
            all_reports.extend(get_nested_employees(emp["name"]))
        return all_reports

    nested_employees = get_nested_employees(employee["name"])

    nested_user_ids = [emp["user_id"] for emp in nested_employees if emp["user_id"]]


    
    filters = {
        "custom_approval_name": ["in", nested_user_ids],
        "status": "Approval Pending",
        "is_group": 1,
    }


    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
        
    approval_pending_tasks_listTeam = len(
        frappe.get_list(
            "Task",
            filters=filters,

        )
    )

    result.update(
        {
            # "logged_in_employee": employee["name"],
            # "nested_employees": nested_employees,
            "value": approval_pending_tasks_listTeam,
        }
    )
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    return result


@frappe.whitelist()
def approval_rejected_tasks_list_team(start_date=None ,end_date=None):
    result = {}
    if frappe.session.user == "Administrator":
        result.update(
            {
                "value": 0,
            }
        )
        result.update(
            {
                "route_options": {
                    "custom_approval_name": ["!=", frappe.session.user],
                    "status": "Approval Rejected",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": ["task"]})
        return result

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    if not employee:
        result.update(
            {
                "value": 0,
            }
        )
        return result

    def get_nested_employees(employee_name):
        direct_reports = frappe.db.get_list(
            "Employee",
            filters={"reports_to": employee_name},
            fields=["user_id", "name"],
        )

        all_reports = []
        for emp in direct_reports:
            all_reports.append(emp)
            all_reports.extend(get_nested_employees(emp["name"]))
        return all_reports

    nested_employees = get_nested_employees(employee["name"])

    nested_user_ids = [emp["user_id"] for emp in nested_employees if emp["user_id"]]

    filters={
            "custom_approval_name": ["in", nested_user_ids],
            "status": "Approval Rejected",
            "is_group": 1,
        }
    

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_rejected_tasks_list_team = len(
        frappe.get_list(
            "Task",
            filters=filters,

        )
    )

    result.update(
        {
            # "logged_in_employee": employee["name"],
            # "nested_employees": nested_employees,
            "value": approval_rejected_tasks_list_team,
        }
    )
    result.update(
        {
            "route_options":filters
        }
    )
    result.update({"route": ["task"]})
    return result


@frappe.whitelist()
def approval_done_tasks_list_team(start_date=None ,end_date=None):
    result = {}

    if frappe.session.user == "Administrator":
        result.update(
            {
                "value": 0,
            }
        )
        result.update(
            {
                "route_options": {
                    "custom_approval_name": ["!=", frappe.session.user],
                    "status": "Approval Done",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": ["task"]})
        return result

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    if not employee:
        result.update(
            {
                "value": 0,
            }
        )
        return result

    def get_nested_employees(employee_name):
        direct_reports = frappe.db.get_list(
            "Employee",
            filters={"reports_to": employee_name},
            fields=["user_id", "name"],
        )

        all_reports = []
        for emp in direct_reports:
            all_reports.append(emp)
            all_reports.extend(get_nested_employees(emp["name"]))
        return all_reports

    nested_employees = get_nested_employees(employee["name"])

    nested_user_ids = [emp["user_id"] for emp in nested_employees if emp["user_id"]]


    filters={
            "custom_approval_name": ["in", nested_user_ids],
            "status": "Approval Done",
            "is_group": 1,
        }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_done_tasks_list_team = len(
        frappe.get_list(
            "Task",
             filters=filters,

        )
    )

    result.update(
        {
            # "logged_in_employee": employee["name"],
            # "nested_employees": nested_employees,
            "value": approval_done_tasks_list_team,
        }
    )
    result.update(
        {
            "route_options": filters,
        }
    )
    result.update({"route": ["task"]})
    return result



@frappe.whitelist()
def approval_hold_tasks_list_team(start_date=None ,end_date=None):
    result = {}

    if frappe.session.user == "Administrator":
        result.update(
            {
                "value": 0,
            }
        )
        result.update(
            {
                "route_options": {
                    "custom_approval_name": ["!=", frappe.session.user],
                    "status": "Approval Hold",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": ["task"]})
        return result

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    if not employee:
        result.update(
            {
                "value": 0,
            }
        )
        return result

    def get_nested_employees(employee_name):
        direct_reports = frappe.db.get_list(
            "Employee",
            filters={"reports_to": employee_name},
            fields=["user_id", "name"],
        )

        all_reports = []
        for emp in direct_reports:
            all_reports.append(emp)
            all_reports.extend(get_nested_employees(emp["name"]))
        return all_reports

    nested_employees = get_nested_employees(employee["name"])

    nested_user_ids = [emp["user_id"] for emp in nested_employees if emp["user_id"]]


    filters={
            "custom_approval_name": ["in", nested_user_ids],
            "status": "Approval Hold",
            "is_group": 1,
        }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_hold_tasks_list_team = len(
        frappe.get_list(
            "Task",
             filters=filters,

        )
    )

    result.update(
        {
            # "logged_in_employee": employee["name"],
            # "nested_employees": nested_employees,
            "value": approval_hold_tasks_list_team,
        }
    )
    result.update(
        {
            "route_options": filters,
        }
    )
    result.update({"route": ["task"]})
    return result


@frappe.whitelist(allow_guest=True)
def login_user_approval_pending_tasks_list(start_date=None, end_date=None):
    result = {}

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name"],
        as_dict=True,
    )

    if not employee:
        result.update({"value": 0})
        return result
    

    filters={
            "custom_employee": employee["name"],
            "status": "Approval Pending",
            "is_group": 1,
        }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_pending_tasks_list = frappe.db.count(
        "Task",
               filters=filters,

    )

    result.update({"value": approval_pending_tasks_list})
    result.update(
        {
            "route_options":filters
        }
    )
    result.update({"route": ["task"]})

    return result

@frappe.whitelist(allow_guest=True)
def login_user_approval_hold_tasks_list(start_date=None, end_date=None):
    result = {}

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name"],
        as_dict=True,
    )

    if not employee:
        result.update({"value": 0})
        return result
    

    filters={
            "custom_employee": employee["name"],
            "status": "Approval Hold",
            "is_group": 1,
        }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_pending_tasks_list = frappe.db.count(
        "Task",
               filters=filters,

    )

    result.update({"value": approval_pending_tasks_list})
    result.update(
        {
            "route_options":filters
        }
    )
    result.update({"route": ["task"]})

    return result



@frappe.whitelist()
def login_user_approval_pending_team_tasks_list(start_date=None, end_date=None):
    result = {}

    if frappe.session.user == "Administrator":
        result.update(
            {
                "value": 0,
            }
        )
        result.update(
            {
                "route_options": {
                    "custom_employee": ["!=", frappe.session.user],
                    "status": "Approval Pending",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": ["task"]})
        return result

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    if not employee:
        result.update(
            {
                "value": 0,
            }
        )
        return result

    def get_nested_employees(employee_name):
        direct_reports = frappe.db.get_list(
            "Employee",
            filters={"reports_to": employee_name},
            fields=["user_id", "name"],
        )

        all_reports = []
        for emp in direct_reports:
            all_reports.append(emp)
            all_reports.extend(get_nested_employees(emp["name"]))
        return all_reports

    nested_employees = get_nested_employees(employee["name"])

    nested_user_ids = [emp["name"] for emp in nested_employees if emp["name"]]

    filters={
            "custom_employee": ["in", nested_user_ids],
            "status": "Approval Pending",
            "is_group": 1,
        }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_pending_tasks_list_team = len(
        frappe.get_list(
            "Task",
            filters=filters,

        )
    )

    result.update(
        {
            "value": approval_pending_tasks_list_team,
        }
    )
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    return result


@frappe.whitelist()
def login_user_approval_hold_team_tasks_list(start_date=None, end_date=None):
    result = {}

    if frappe.session.user == "Administrator":
        result.update(
            {
                "value": 0,
            }
        )
        result.update(
            {
                "route_options": {
                    "custom_employee": ["!=", frappe.session.user],
                    "status": "Approval Hold",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": ["task"]})
        return result

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    if not employee:
        result.update(
            {
                "value": 0,
            }
        )
        return result

    def get_nested_employees(employee_name):
        direct_reports = frappe.db.get_list(
            "Employee",
            filters={"reports_to": employee_name},
            fields=["user_id", "name"],
        )

        all_reports = []
        for emp in direct_reports:
            all_reports.append(emp)
            all_reports.extend(get_nested_employees(emp["name"]))
        return all_reports

    nested_employees = get_nested_employees(employee["name"])

    nested_user_ids = [emp["name"] for emp in nested_employees if emp["name"]]

    filters={
            "custom_employee": ["in", nested_user_ids],
            "status": "Approval Hold",
            "is_group": 1,
        }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    approval_pending_tasks_list_team = len(
        frappe.get_list(
            "Task",
            filters=filters,

        )
    )

    result.update(
        {
            "value": approval_pending_tasks_list_team,
        }
    )
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": ["task"]})
    return result
