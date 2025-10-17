import frappe


@frappe.whitelist()
def taskcompletedtask(start_date=None, end_date=None):
    result = {}

    filters = {
        "custom_verifier_name": frappe.session.user,
        "status": "Completed",
        "is_group": 1,
    }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    completed_tasks_list = frappe.db.count(
        "Task",
        filters=filters,
    )

    result.update(
        {
            "route_options": filters,
        }
    )
    result.update({"route": "task"})
    result.update({"value": completed_tasks_list})
    return result


@frappe.whitelist()
def taskverifycompletedtask(start_date=None, end_date=None):
    result = {}
    filters = {
        "custom_verifier_name": frappe.session.user,
        "status": "Verify & Completed",
        "is_group": 1,
    }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    verify_completed_tasks_list = frappe.db.count(
        "Task",
        filters=filters,
    )
    result.update({"value": verify_completed_tasks_list})
    result.update({"route_options": filters})
    result.update({"route": "task"})
    return result


@frappe.whitelist()
def tasknotverifycompletedtask(start_date=None, end_date=None):
    result = {}
    filters = {
        "custom_verifier_name": frappe.session.user,
        "status": "Not Verify & Pending",
        "is_group": 1,
    }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    not_verify_completed_tasks_list = frappe.db.count(
        "Task",
        filters=filters,
    )
    result.update({"value": not_verify_completed_tasks_list})
    result.update({"route_options": filters})
    result.update({"route": "task"})
    return result



@frappe.whitelist()
def task_verify_completed_task_team(start_date=None, end_date=None):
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
                    "status": "Verify & Completed",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": "task"})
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
        "custom_verifier_name": ["in", nested_user_ids],
        "status": "Verify & Completed",
        "is_group": 1,
    }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    verify_completed_tasks_list = len(
        frappe.get_list(
            "Task",
            filters=filters,
        )
    )

    result.update(
        {
            # "logged_in_employee": employee["name"],
            # "nested_employees": nested_employees,
            "value": verify_completed_tasks_list,
        }
    )
    result.update({"route_options": filters})
    result.update({"route": "task"})
    return result


@frappe.whitelist()
def task_completed_task_team(start_date=None, end_date=None):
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
                    "status": "Completed",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": "task"})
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
            "custom_verifier_name": ["in", nested_user_ids],
            "status": "Completed",
            "is_group": 1,
        }

    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    task_completed_task_team = len(
        frappe.get_list(
            "Task",
        filters=filters,

        )
    )

    result.update(
        {
            # "logged_in_employee": employee["name"],
            # "nested_employees": nested_employees,
            "value": task_completed_task_team,
        }
    )
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": "task"})
    return result


@frappe.whitelist()
def task_not_verify_Pending_task_team(start_date=None, end_date=None):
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
                    "status": "Not Verify & Pending",
                    "is_group": 1,
                }
            }
        )
        result.update({"route": "task"})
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
                "custom_verifier_name": ["in", nested_user_ids],
                "status": "Not Verify & Pending",
                "is_group": 1,
            }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    not_verify_completed_tasks_list = len(
        frappe.get_list(
            "Task",
            filters=filters,

        )
    )

    result.update(
        {
            # "logged_in_employee": employee["name"],
            # "nested_employees": nested_employees,
            "value": not_verify_completed_tasks_list,
        }
    )
    result.update(
        {
            "route_options": filters
        }
    )
    result.update({"route": "task"})
    return result
