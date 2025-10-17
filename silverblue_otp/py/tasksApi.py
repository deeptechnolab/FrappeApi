import frappe
import frappe.utils
import frappe.utils
from silverblue_otp.utils.commonAPIs import logged_in_user_details
import json



# Fetch All Tasks
# @frappe.whitelist(allow_guest=True)
# def fetch_all_tasks(employee_id= None, Category=None):
#     task_filters ={}
#     final_record = []
#     today = frappe.utils.today()
#     # sales_person_name = frappe.call(
#     #     "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
#     #     sales_person_id=salesPersonEmailId,
#     # )
#     # employee_names = frappe.get_list(
#     #     "Sales Person",
#     #     filters={"name": sales_person_name.get("sales_person")},
#     #     fields=["employee"],
#     # )
#     # task_filters = {"custom_employee": ["in", employee_names[0].get("employee")]}

#     if employee_id:
#         task_filters["custom_employee"] = employee_id

#     if Category == "Today":
#         task_filters["creation"] = [
#             "between",
#             [f"{today} 00:00:00", f"{today} 23:59:59"],
#         ]
#     tasks_list = frappe.get_list(
#         "Task",
#         filters=task_filters,
#         fields=["name", "status"],
#     )
#     completed_tasks_count = 0
#     overdue_tasks_count = 0
#     pending_tasks_count = 0
#     open_tasks_count = 0
#     for task in tasks_list:
#         if task["status"] == "Completed":
#             completed_tasks_count += 1
#         elif task["status"] == "Overdue":
#             overdue_tasks_count += 1
#         elif task["status"] == "Pending":
#             pending_tasks_count += 1
#         elif task["status"] == "Open":
#             open_tasks_count += 1
#     final_record.append(
#         {
#             "data": tasks_list,
#             "open_tasks": open_tasks_count,
#             "completed_tasks": completed_tasks_count,
#             "overdue_tasks": overdue_tasks_count,
#             "pending_tasks": pending_tasks_count,
#         }
#     )
#     updated_tasks_list = []

#     for data in final_record[0]["data"]:
#         task = frappe.get_doc("Task", data.get("name"))
#         data["exp_start_date"] = task.get("exp_start_date")
#         data["exp_end_date"] = task.get("exp_end_date")
#         data["expected_start_time"] = task.get("custom_start_time")
#         data["expected_end_time"] = task.get("custom_end_time")
#         data["actual_start_time"] = task.get("custom_actual_start_time")
#         data["actual_end_time"] = task.get("custom_actual_end_time")
#         data["subject"] = task.get("subject")
#         data["task_template"] = task.get("custom_task_assignment_template")
#         data["task_type"] = task.get("type")
#         data["task_priority"] = task.get("priority")
#         data["employee"] = task.get("custom_employee")
#         updated_tasks_list.append(data)
#     final_record[0]["data"] = updated_tasks_list
#     return final_record


# Web Page Assign Button Api For Special Task Type
@frappe.whitelist(allow_guest=True)
def assign_tasks(template_name):
    today_date = frappe.utils.nowdate()

    def create_task(task, employee, template, parent_task_id=None):
        
        start_date = task.assignment_date if task.assignment_date else today_date
        end_date = task.assignment_date if task.assignment_date else today_date

        task_doc = frappe.get_doc({
            'doctype': 'Task',
            'subject': task.subject,
            'priority': task.priority,
            'type': template.type,
            'assigned_to': employee.employee, 
            'exp_start_date': start_date,
            'exp_end_date': end_date,
            "custom_start_time":task.start_time,
            "custom_end_time":task.end_time,
            'custom_task_assignment_template': template.name,
            'custom_employee': employee.employee,
            'parent_task': parent_task_id,
            'is_sub_task': task.sub_task, 
            'is_group': 1 if not task.sub_task and not task.parent_subject else 0
        })
        task_doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return task_doc

    template = frappe.get_doc('Task Assignment Template', template_name)

    if not template.employee_list:
        frappe.throw('No employees found in the Employee List. Please add employees before assigning tasks.')

    parent_tasks = []
    child_tasks = []

    for task in template.tasks:
        if not task.parent_subject:
            parent_tasks.append(task)
        else:
            child_tasks.append(task)

    for employee in template.employee_list:
        parent_task_refs = []

        for task in parent_tasks:
            task_doc = create_task(task, employee, template)
            parent_task_refs.append({
                'task_name': task.subject,
                'task_id': task_doc.name
            })

        for child_task in child_tasks:
            parent_ref = next((ref for ref in parent_task_refs if ref['task_name'] == child_task.parent_subject), None)
            if parent_ref:
                create_task(child_task, employee, template, parent_ref['task_id'])


    template.db_set('status', 'Assigned')
    template.db_set('custom_assign_task', 1)
    frappe.db.commit()


    return {
        'message': 'All tasks have been successfully assigned to all employees.'
    }

@frappe.whitelist(allow_guest=True)
def task_forward(task_ids, employee_id, task_forward_reason=None):
    # if not task_ids or not employee_id or not task_forward_reason:
    #     frappe.throw("Invalid arguments provided.")

    try:
        task_ids = json.loads(task_ids)  # Converts the string into a Python list
    except json.JSONDecodeError:
        frappe.throw("Invalid format for task_ids. Please provide a valid list.")


    for task_id in task_ids:
        task = frappe.get_doc("Task", task_id)
        
        # Update the main task record
        task.custom_employee = employee_id
        task.custom_task_forward_reason = task_forward_reason
        task.custom_task_forward = 1
        task.save()
        
        # Update dependent tasks in "depends_on" child table
        if hasattr(task, "depends_on"):
            for dependent in task.depends_on:
                dependent_task = frappe.get_doc("Task", dependent.task)
                dependent_task.custom_employee = employee_id
                dependent_task.custom_task_forward_reason = task_forward_reason
                dependent_task.custom_task_forward = 1

                dependent_task.save()
        
    frappe.db.commit()
    return {
    "status": "Task forwarded successfully."
    }



# Update Tasks
@frappe.whitelist(allow_guest=True)
def update_tasks(
    TaskName=None,
    TaskStatus=None,
    employee=None,
    custom_task_forward_reason=None,
    custom_actual_start_time=None,
    custom_actual_end_time=None,
    custom_not_verify_reason=None,
    Approval_Reject_Reason=None,
    Approval_Approve_Reason=None,
    completed_by=None,
    completed_on=None,
    custom_verifier_name=None,
    custom_approval_name=None,
    custom_pending_reason=None,
    custom_approval_pending_reason=None,
    custom_pendingreason=None,
    exp_start_date = None,
    exp_end_date = None,
    custom_start_time = None,
    custom_end_time = None,
    custom_approval_pending_date =None,
    custom_hold_date = None,
    custom_approval_hold_reason = None,

):
    # Fetch the existing task record
    task_record = frappe.get_doc("Task", TaskName)
    
    # Initialize task forward flag
    task_forward = False
    
    # Check if the employee is updated
    if employee and task_record.custom_employee != employee:
        task_record.custom_employee = employee
        task_forward = True  # Set the flag to True if employee is updated
        task_record.custom_task_forward = True  # Update task_forward field in the Task doctype

    # Update other fields
    if TaskStatus:
        task_record.status = TaskStatus

    if custom_approval_pending_date:
        task_record.custom_approval_pending_date = custom_approval_pending_date
    
    if custom_hold_date:
        task_record.custom_hold_date = custom_hold_date

    if custom_approval_hold_reason:
        task_record.custom_approval_hold_reason = custom_approval_hold_reason


    if custom_pendingreason:
        task_record.custom_pendingreason = custom_pendingreason

    if custom_pending_reason:
        task_record.custom_pending_reason = custom_pending_reason

    if custom_approval_pending_reason:
        task_record.custom_approval_pending_reason = custom_approval_pending_reason

    if custom_verifier_name:
        task_record.custom_verifier_name = custom_verifier_name

    if custom_approval_name:
        task_record.custom_approval_name = custom_approval_name

    if Approval_Approve_Reason:
        task_record.custom_approval_approve_reason = Approval_Approve_Reason

    if custom_actual_start_time:
        task_record.custom_actual_start_time = custom_actual_start_time

    if custom_actual_end_time:
        task_record.custom_actual_end_time = custom_actual_end_time
    
    if exp_start_date:
        task_record.exp_start_date = exp_start_date

    if exp_end_date:
        task_record.exp_end_date = exp_end_date

    if custom_start_time:
        task_record.custom_start_time = custom_start_time
    
    if custom_end_time:
        task_record.custom_end_time = custom_end_time

    if completed_by:
        task_record.completed_by = completed_by

    if completed_on:
        task_record.completed_on = completed_on

    if Approval_Reject_Reason:
        task_record.custom_approval_reject_reason = Approval_Reject_Reason

    if custom_not_verify_reason:
        task_record.custom_not_verify_reason = custom_not_verify_reason

    if custom_task_forward_reason:
        task_record.custom_task_forward_reason = custom_task_forward_reason

    # Save and commit the task record
    task_record.save(ignore_permissions=True)

    if employee:
        if hasattr(task_record, "depends_on"):
            for dependent in task_record.depends_on:
                dependent_task = frappe.get_doc("Task", dependent.task)

                # Apply only task forward-related updates
                if employee:
                    dependent_task.custom_employee = employee
                    dependent_task.custom_task_forward = True  # Mark as forwarded
                
                if custom_task_forward_reason:
                    dependent_task.custom_task_forward_reason = custom_task_forward_reason

                # Save dependent task
                dependent_task.save(ignore_permissions=True)

    frappe.db.commit()
    # Return the task record and task forward flag
    return {
        "Record": task_record,
        "task_forward": task_forward,
        "status": "Task Updated Successfully",
    }

@frappe.whitelist(allow_guest=True)
def get_Task_data(status=None,verifier = None , approval = None):
    filters = {}

    if status:
        if isinstance(status, str):
            status = [s.strip() for s in status.split(",")]

        if isinstance(status, list):
            filters["status"] = ["in", status]
        else:
            filters["status"] = status 
          
    if verifier:
        filters["custom_verifier_name"] = verifier
    
    if approval:
        filters["custom_approval_name"] = approval


    task_data = frappe.get_list(
        "Task",
        filters=filters,
        fields=[
            "name",
            "subject",  
            "custom_employee",
            "custom_employee_name",
            "status",
            "custom_pending_reason",
            "custom_approval_pending_reason",
            "custom_designation",
            "custom_start_time",
            "custom_end_time",
            "exp_start_date",
            "exp_end_date",
            # "custom_verifier_name_",

        ],
    )
    return task_data


@frappe.whitelist(allow_guest=True)
def get_roles():
    user = frappe.session.user
    roles = frappe.get_roles(user)
    return {
        "user": user,
        "roles": roles
    }



@frappe.whitelist(allow_guest=True)
def get_template_data():
    templates = frappe.get_all(
        "Task Assignment Template", 
        fields=["name","template_name", "type", "task_validity","status", "start_date", "end_date", "department", "designation"]
    )
    template_data = []
    
    for template in templates:
        doc = frappe.get_doc("Task Assignment Template", template["name"])
        
        # Extract tasks data
        tasks_data = [
            {
                "subject": task.subject,
                "start_time": task.start_time,  
                "end_time": task.end_time,  
                "priority": task.priority,
                "assignment_date": task.assignment_date,
                "sub_task": task.sub_task,
                "parent_subject": task.parent_subject,
                "task_id": task.name,
            }
            for task in doc.tasks
        ]
        
        # Extract employee list data
        employee_list = [
            {
                "employee": employee.employee,
                "employee_name": employee.employee_name,
                # "employee_record_id": employee.name
            }
            for employee in doc.employee_list
        ]
        
        template_data.append({
            "template_id":doc.name,
            "template_name": doc.template_name,
            "type": doc.type,
            "task_validity": doc.task_validity,
            "start_date": doc.start_date,
            "end_date": doc.end_date,
            "department": doc.department,  
            "designation": doc.designation,
            "status":doc.status,
            "tasks": tasks_data,
            "employee_list": employee_list  
        })
    
    return template_data



@frappe.whitelist(allow_guest=True)
def create_task_assignment_template(data):
    try:
        new_template = frappe.new_doc("Task Assignment Template")
        new_template.template_name = data.get("template_name")
        new_template.type = data.get("type")
        new_template.task_validity = data.get("task_validity")
        new_template.start_date = data.get("start_date")
        new_template.end_date = data.get("end_date")
        new_template.department = data.get("department")
        new_template.designation = data.get("designation")
        new_template.status = data.get("status")

        
        tasks = data.get("tasks", [])
        for task in tasks:
            new_template.append("tasks", {
                "subject": task.get("subject"),
                "start_time": task.get("start_time"),
                "end_time": task.get("end_time"),
                "priority": task.get("priority"),
                "assignment_date": task.get("assignment_date"),
                "sub_task": task.get("sub_task"),
                "parent_subject": task.get("parent_subject")
            })

        employee_list = data.get("employee_list", [])
        for employee in employee_list:
            new_template.append("employee_list", {
                "employee": employee.get("employee"),
                "employee_name": employee.get("employee_name")
            })
        
        new_template.insert()
        frappe.db.commit()

        return {
            "status": "success", 
            "message": "Task Assignment Template created successfully", 
            "template_name": new_template.name
        }
    
    except Exception as e:
        # Log any errors
        frappe.log_error(frappe.get_traceback(), "Create Task Assignment Template Error")
        return {"status": "error", "message": str(e)}


@frappe.whitelist(allow_guest=True)
def update_task_assignment_template(data):
    try:
        # Ensure template_name is provided
        template_id = data.get("template_id")
        if not template_id:
            return {"status": "error", "message": "Template name is required to update the record."}

        # Fetch the Task Assignment Template document
        template = frappe.get_doc("Task Assignment Template", template_id)

        # Update basic fields
        template.type = data.get("type", template.type)
        template.task_validity = data.get("task_validity", template.task_validity)
        template.start_date = data.get("start_date", template.start_date)
        template.end_date = data.get("end_date", template.end_date)
        template.department = data.get("department", template.department)
        template.designation = data.get("designation", template.designation)
        template.status = data.get("status", template.status)

        # Update tasks child table
        if "tasks" in data:
            for task_data in data.get("tasks", []):
                task_id = task_data.get("task_id")
                if task_id:
                    # Update existing task
                    task = next((t for t in template.tasks if t.name == task_id), None)
                    if task:
                        task.subject = task_data.get("subject", task.subject)
                        task.start_time = task_data.get("start_time", task.start_time)
                        task.end_time = task_data.get("end_time", task.end_time)
                        task.priority = task_data.get("priority", task.priority)
                        task.assignment_date = task_data.get("assignment_date", task.assignment_date)
                        task.sub_task = task_data.get("sub_task", task.sub_task)
                        task.parent_subject = task_data.get("parent_subject", task.parent_subject)
                    else:
                        # Add new task
                        template.append("tasks", {
                            "subject": task_data.get("subject"),
                            "start_time": task_data.get("start_time"),
                            "end_time": task_data.get("end_time"),
                            "priority": task_data.get("priority"),
                            "assignment_date": task_data.get("assignment_date"),
                            "sub_task": task_data.get("sub_task"),
                            "parent_subject": task_data.get("parent_subject")
                        })
                        

        # Update employee_list child table
        template.employee_list = []  # Clears the entire employee_list table

        # Add updated employee_list data
        if "employee_list" in data:
            for employee_data in data.get("employee_list", []):
                template.append("employee_list", {
                    "employee": employee_data.get("employee"),
                    "employee_name": employee_data.get("employee_name")
                })

        # Save the updated document
        template.save()
        frappe.db.commit()

        return {"status": "success", "message": "Task Assignment Template updated successfully", "template_id": template.name}

    except frappe.DoesNotExistError:
        return {"status": "error", "message": "Template not found with the given name."}
    except Exception as e:
        # Log errors
        frappe.log_error(frappe.get_traceback(), "Update Task Assignment Template Error")
        return {"status": "error", "message": str(e)}



@frappe.whitelist(allow_guest=True)
def remove_task_from_template(template_id, task_id):
    try:
        if not template_id:
            return {"status": "error", "message": "Template name is required."}
        if not task_id:
            return {"status": "error", "message": "Task ID is required."}

        if not frappe.db.exists("Task Assignment Template", template_id):
            return {"status": "error", "message": f"Template '{template_id}' does not exist."}

        template = frappe.get_doc("Task Assignment Template", template_id)

        task_to_remove = next((task for task in template.tasks if task.name == task_id), None)

        if task_to_remove:
            template.remove(task_to_remove)
            template.save()
            frappe.db.commit()

            return {
                "status": "success",
                "message": f"Task with ID '{task_id}' removed successfully from template '{template_id}'."
            }
        else:
            return {
                "status": "error",
                "message": f"Task with ID '{task_id}' not found in template '{template_id}'."
            }

    except frappe.DoesNotExistError:
        return {"status": "error", "message": "Task Assignment Template not found."}
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Remove Task from Template Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}



@frappe.whitelist(allow_guest=True)
def remove_task_assignment_template(template_id):
    try:
        if not template_id:
            return {"status": "error", "message": "Template name is required to delete the record."}

        if frappe.db.exists("Task Assignment Template", template_id):
            frappe.delete_doc("Task Assignment Template", template_id,ignore_permissions=True)
            frappe.db.commit()
            return {"status": "success", "message": f"Task Assignment Template '{template_id}' deleted successfully."}
        else:
            return {"status": "error", "message": f"Task Assignment Template '{template_id}' does not exist."}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Remove Task Assignment Template Error")
        return {"status": "error", "message": f"An error occurred while deleting the template: {str(e)}"}





@frappe.whitelist(allow_guest=True)
def create_tasks(
    subject,
    employee,
    Taskpriority=None,
    Tasktype=None,
    parent_task=None,
    is_group=None,
    status="Open",
    exp_start_date=None,
    exp_end_date=None,
    expected_start_time=None,
    expected_end_time=None,
    child_task_id=None,  # Child table row ID
    task_create_type=None, # Task create type
):
    if not subject:
        return "Subject is Mandatory!"
    if not employee:
        return "Employee is Mandatory!"

    # Create a new Task record
    task_record = frappe.new_doc("Task")
    task_record.subject = subject
    task_record.custom_employee = employee
    task_record.type = Tasktype
    task_record.parent_task = parent_task
    task_record.priority = Taskpriority
    task_record.is_group = is_group
    task_record.status = status
    task_record.exp_start_date = exp_start_date
    task_record.exp_end_date = exp_end_date
    task_record.custom_start_time = expected_start_time
    task_record.custom_end_time = expected_end_time

    task_record.insert(ignore_permissions=True)
    frappe.db.commit()

    # If child_task_id is provided, update the corresponding child table entry
    if child_task_id:
        frappe.db.set_value("Meeting Actionable", child_task_id, {
                "task_id": task_record.name,
                "task_create_type": task_create_type
            })
        frappe.db.commit()

    return {"Record": task_record.name, "status": "Task Created Successfully"}


@frappe.whitelist(allow_guest=True)
def task_type():
    taskTypeRecords = frappe.get_list("Task Type", fields=["name","custom_is_daily","custom_is_monthly_fixed"])
    return taskTypeRecords



@frappe.whitelist(allow_guest=True)
def get_pending_reason():
    taskTypeRecords = frappe.get_all("Pending Reason", fields=["reason","reason_required"])
    return taskTypeRecords

@frappe.whitelist(allow_guest=True)
def get_employee():
    employeeRecords = frappe.get_list(
        "Employee", filters={"status": "Active"}, fields=["name", "employee_name"]
    )
    return employeeRecords

@frappe.whitelist(allow_guest=True)
def get_employees():
    employee_id = logged_in_user_details(frappe.session.user).get("employee")
    
    employee_data = frappe.db.get_list(
        "Employee",
        filters={"status": "Active", "name": ["!=", employee_id]},
        fields=["name", "employee_name"],
    )

    return employee_data

@frappe.whitelist(allow_guest=True)
def fetchAllEmployeeTasks(
    task_id=None,
    employee_id=None,
    parent_task=None,
    start_date=None,
    end_date=None,
    approval_pending_start_date=None,
    approval_pending_end_date = None,
    completed_start_date=None,
    completed_end_date = None,
    is_group=None,
    limit=None,
    date=None,
    status=None,
    custom_approval_name=None,
    custom_verifier_name=None,
    isTeam = None,
):
    filters = {}
    # today = frappe.utils.today()

    # General filters
    if isTeam == "Self":
        filters["custom_employee"] = ["=", employee_id]

    elif isTeam == "Team":
        filters["custom_employee"] = ["!=", employee_id]
    if task_id:
        filters["name"] = task_id
    if date:
        filters["exp_start_date"] = date
    if status:
        filters["status"] = status
    # if employee_id:
    #     filters["custom_employee"] = employee_id
    if custom_approval_name:
        filters["custom_approval_name"] = custom_approval_name
    if custom_verifier_name:
        filters["custom_verifier_name"] = custom_verifier_name
    if is_group:
        filters["is_group"] = is_group
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
    if completed_start_date and completed_end_date:
        filters["completed_on"] = ("between", [completed_start_date, completed_end_date])
    if approval_pending_start_date and approval_pending_end_date:
        filters["custom_approval_pending_date"] = ("between", [approval_pending_start_date, approval_pending_end_date])

    if parent_task:
        filters["parent_task"] = parent_task

    # Fetch tasks based on filters
    task_list = frappe.get_list(
        "Task",
        filters=filters,
        fields=["name", "status", "custom_task_forward"],  # Fetch task_forward field
        limit=limit,
    )

    # Initialize task counters
    completed_tasks_count = 0
    overdue_tasks_count = 0
    pending_tasks_count = 0
    open_tasks_count = 0

    task_details = []

    for tasks in task_list:
        particular_task_record = frappe.get_doc("Task", tasks.name)

        # Count tasks by status
        if particular_task_record.status == "Completed":
            completed_tasks_count += 1
        elif particular_task_record.status == "Overdue":
            overdue_tasks_count += 1
        elif particular_task_record.status == "Pending":
            pending_tasks_count += 1
        elif particular_task_record.status == "Open":
            open_tasks_count += 1

        # Append task details
        task_details.append(
            {
                "name": particular_task_record.name,
                "status": particular_task_record.status,
                "exp_start_date": particular_task_record.exp_start_date,
                "exp_end_date": particular_task_record.exp_end_date,
                "expected_start_time": particular_task_record.custom_start_time,
                "expected_end_time": particular_task_record.custom_end_time,
                "actual_start_time": particular_task_record.custom_actual_start_time,
                "actual_end_time": particular_task_record.custom_actual_end_time,
                "subject": particular_task_record.subject,
                "task_template": particular_task_record.custom_task_assignment_template,
                "task_type": particular_task_record.type,
                "task_priority": particular_task_record.priority,
                "employee": particular_task_record.custom_employee,
                "employeeName": frappe.db.get_value("Employee", {"name" : particular_task_record.custom_employee }, "employee_name") or None,
                "is_group": particular_task_record.is_group,
                "parent_task": particular_task_record.parent_task,
                "custom_approval_name": particular_task_record.custom_approval_name,
                "custom_verifier_name": particular_task_record.custom_verifier_name,
                "custom_approval_pending_reason": particular_task_record.custom_approval_pending_reason,
                "custom_approval_reject_reason": particular_task_record.custom_approval_reject_reason,
                "custom_not_verify_reason": particular_task_record.custom_not_verify_reason,
                "custom_task_forward_reason": particular_task_record.custom_task_forward_reason,
                "custom_pendingreason": particular_task_record.custom_pendingreason,
                "custom_approval_approve_reason": particular_task_record.custom_approval_approve_reason,
                "custom_pending_reason": particular_task_record.custom_pending_reason,
                "Department": particular_task_record.department,
                "task_forward": particular_task_record.custom_task_forward,  # Add task_forward flag
                "completed_on":particular_task_record.completed_on,
                "custom_approval_pending_date":particular_task_record.custom_approval_pending_date,
                "custom_hold_date":particular_task_record.custom_hold_date,
                "custom_approval_hold_reason":particular_task_record.custom_approval_hold_reason

            }
        )

    # Final data structure
    final_record = {
        "data": task_details,
        "open_tasks": open_tasks_count,
        "completed_tasks": completed_tasks_count,
        "overdue_tasks": overdue_tasks_count,
        "pending_tasks": pending_tasks_count,
    }

    return final_record




@frappe.whitelist()
def user_with_task_approval_role():
    """
    Fetch users who have the 'Task Approval' role assigned.
    """
    users = frappe.get_all(
        "User",
        filters={"enabled": 1}, 
        fields=["name", "full_name", "email"]
    )

    users_with_task_approval_role = []
    for user in users:
        roles = frappe.get_roles(user["name"])  
        if "Task Approval" in roles:  
            users_with_task_approval_role.append({
                "user_id": user["name"],
                "full_name": user["full_name"],
                # "email": user["email"],
                # "roles": roles
            })

    return users_with_task_approval_role

@frappe.whitelist(allow_guest=True)
def todaysTasks():
    result = {}
    today = frappe.utils.nowdate()
    start_date = f"{today} 00:00:00"
    end_date = f"{today} 23:59:59"
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    taskslist = frappe.get_list("Task", filters={"custom_employee" : loggedInEmployeeId, "is_group" : 1, "exp_start_date" : ("between", [start_date, end_date])}, fields=["name"])
    result.update({"value" : len(taskslist) or 0})
    result.update({"route_options" : {"custom_employee" : loggedInEmployeeId, "is_group" : 1, "exp_start_date" : ("between", [start_date, end_date])}})
    result.update({"route": ["task"]})
    return result



@frappe.whitelist(allow_guest=True)
def todaysTeamTasks():
    result = {}
    today = frappe.utils.nowdate()
    start_date = f"{today} 00:00:00"
    end_date = f"{today} 23:59:59"
    
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    if not loggedInEmployeeId:
        return {"value": 0, "route": ["task"]}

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

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    if not employee:
        return {"value": 0, "route": ["task"]}

    nested_employees = get_nested_employees(employee["name"])


    nested_user_ids = [emp["name"] for emp in nested_employees if emp["user_id"]]

    taskslist = frappe.get_list(
        "Task",
        filters={
            "custom_employee": ["in", nested_user_ids],  
            "is_group": 1,  
            "exp_start_date": ("between", [start_date, end_date])  
        },
        fields=["name"]
    )

    result.update({
        "value": len(taskslist) or 0,
        "route_options": {
            "custom_employee": ["in", nested_user_ids],
            "is_group": 1,
            "exp_start_date": ("between", [start_date, end_date])
        },
        "route": ["task"]
    })
    return result



@frappe.whitelist(allow_guest=True)
def open_task(start_date=None, end_date=None):
    result = {}
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    filters = {
        "custom_employee": loggedInEmployeeId,
        "status": "Open",
        "is_group": 1,
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
    
    open_task_list = frappe.db.count("Task", filters=filters)
    
    result.update({"value": open_task_list})
    result.update({"route_options": filters})
    result.update({"route": ["task"]})
    result.update({"user": frappe.session.user})
    
    return result



@frappe.whitelist(allow_guest=True)
def open_team_task(start_date=None, end_date=None):
    result = {}
    
    # Get the logged-in user's employee ID
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    if not loggedInEmployeeId:
        return {"value": 0, "route": ["task"]}

    def get_nested_employees(employee_name):
        # Recursively fetch all employees who report to a given employee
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

    # Fetch the current employee's details
    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    
    if not employee:
        return {"value": 0, "route": ["task"]}

    nested_employees = get_nested_employees(employee["name"])
    nested_user_ids = [emp["name"] for emp in nested_employees if emp["user_id"]]

    filters = {
        "custom_employee": ["in", nested_user_ids],
        "is_group": 1,  
        "status": "Open"
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    taskslist = frappe.get_list(
        "Task",
        filters=filters,
        fields=["name"]
    )

    result.update({
        "value": len(taskslist) or 0,
        "route_options": filters,
        "route": ["task"]
    })
    return result




@frappe.whitelist(allow_guest=True)
def completed_task(start_date=None, end_date=None):
    result = {}
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    filters = {
        "custom_employee": loggedInEmployeeId,
        "status": "Completed",
        "is_group": 1,
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
    
    open_task_list = frappe.db.count("Task", filters=filters)
    
    result.update({"value": open_task_list})
    result.update({"route_options": filters})
    result.update({"route": ["task"]})
    result.update({"user": frappe.session.user})
    
    return result



@frappe.whitelist(allow_guest=True)
def completed_team_task(start_date=None, end_date=None):
    result = {}
    
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    if not loggedInEmployeeId:
        return {"value": 0, "route": ["task"]}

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

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    
    if not employee:
        return {"value": 0, "route": ["task"]}

    nested_employees = get_nested_employees(employee["name"])
    nested_user_ids = [emp["name"] for emp in nested_employees if emp["user_id"]]

    filters = {
        "custom_employee": ["in", nested_user_ids],
        "is_group": 1,  
        "status": "Completed",
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    taskslist = frappe.get_list(
        "Task",
        filters=filters,
        fields=["name"]
    )

    result.update({
        "value": len(taskslist) or 0,
        "route_options": filters,
        "route": ["task"]
    })
    return result


@frappe.whitelist(allow_guest=True)
def pending_task(start_date=None, end_date=None):
    result = {}
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    filters = {
        "custom_employee": loggedInEmployeeId,
        "status": "Pending",
        "is_group": 1,
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
    
    open_task_list = frappe.db.count("Task", filters=filters)
    
    result.update({"value": open_task_list})
    result.update({"route_options": filters})
    result.update({"route": ["task"]})
    result.update({"user": frappe.session.user})
    
    return result


@frappe.whitelist(allow_guest=True)
def Pending_team_task(start_date=None, end_date=None):
    result = {}
    
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    if not loggedInEmployeeId:
        return {"value": 0, "route": ["task"]}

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

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    
    if not employee:
        return {"value": 0, "route": ["task"]}

    nested_employees = get_nested_employees(employee["name"])
    nested_user_ids = [emp["name"] for emp in nested_employees if emp["user_id"]]

    filters = {
        "custom_employee": ["in", nested_user_ids],
        "is_group": 1,  
        "status": "Pending",
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    taskslist = frappe.get_list(
        "Task",
        filters=filters,
        fields=["name"]
    )

    result.update({
        "value": len(taskslist) or 0,
        "route_options": filters,
        "route": ["task"]
    })
    return result



@frappe.whitelist(allow_guest=True)
def Overdue_task(start_date=None, end_date=None):
    result = {}
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    filters = {
        "custom_employee": loggedInEmployeeId,
        "status": "Overdue",
        "is_group": 1,
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
    
    open_task_list = frappe.db.count("Task", filters=filters)
    
    result.update({"value": open_task_list})
    result.update({"route_options": filters})
    result.update({"route": ["task"]})
    result.update({"user": frappe.session.user})
    
    return result


@frappe.whitelist(allow_guest=True)
def Overdue_team_task(start_date=None, end_date=None):
    result = {}
    
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    if not loggedInEmployeeId:
        return {"value": 0, "route": ["task"]}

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

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    
    if not employee:
        return {"value": 0, "route": ["task"]}

    nested_employees = get_nested_employees(employee["name"])
    nested_user_ids = [emp["name"] for emp in nested_employees if emp["user_id"]]

    filters = {
        "custom_employee": ["in", nested_user_ids],
        "is_group": 1,  
        "status": "Overdue",
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    taskslist = frappe.get_list(
        "Task",
        filters=filters,
        fields=["name"]
    )

    result.update({
        "value": len(taskslist) or 0,
        "route_options": filters,
        "route": ["task"]
    })
    return result


@frappe.whitelist(allow_guest=True)
def Working_task(start_date=None, end_date=None):
    result = {}
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    filters = {
        "custom_employee": loggedInEmployeeId,
        "status": "Working",
        "is_group": 1,
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
    
    open_task_list = frappe.db.count("Task", filters=filters)
    
    result.update({"value": open_task_list})
    result.update({"route_options": filters})
    result.update({"route": ["task"]})
    result.update({"user": frappe.session.user})
    
    return result



@frappe.whitelist(allow_guest=True)
def Working_team_task(start_date=None, end_date=None):
    result = {}
    
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    if not loggedInEmployeeId:
        return {"value": 0, "route": ["task"]}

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

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    
    if not employee:
        return {"value": 0, "route": ["task"]}

    nested_employees = get_nested_employees(employee["name"])
    nested_user_ids = [emp["name"] for emp in nested_employees if emp["user_id"]]

    filters = {
        "custom_employee": ["in", nested_user_ids],
        "is_group": 1,  
        "status": "Working",
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    taskslist = frappe.get_list(
        "Task",
        filters=filters,
        fields=["name"]
    )

    result.update({
        "value": len(taskslist) or 0,
        "route_options": filters,
        "route": ["task"]
    })
    return result



@frappe.whitelist(allow_guest=True)
def Under_Process_task(start_date=None, end_date=None):
    result = {}
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    filters = {
        "custom_employee": loggedInEmployeeId,
        "status": "Under Process",
        "is_group": 1,
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])
    
    open_task_list = frappe.db.count("Task", filters=filters)
    
    result.update({"value": open_task_list})
    result.update({"route_options": filters})
    result.update({"route": ["task"]})
    result.update({"user": frappe.session.user})
    
    return result




@frappe.whitelist(allow_guest=True)
def Under_Process_team_task(start_date=None, end_date=None):
    result = {}
    
    loggedInEmployeeId = logged_in_user_details(user_id=frappe.session.user).get("employee")
    
    if not loggedInEmployeeId:
        return {"value": 0, "route": ["task"]}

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

    employee = frappe.db.get_value(
        "Employee",
        {"user_id": frappe.session.user},
        ["name", "first_name"],
        as_dict=True,
    )
    
    if not employee:
        return {"value": 0, "route": ["task"]}

    nested_employees = get_nested_employees(employee["name"])
    nested_user_ids = [emp["name"] for emp in nested_employees if emp["user_id"]]

    filters = {
        "custom_employee": ["in", nested_user_ids],
        "is_group": 1,  
        "status": "Under Process",
    }
    
    if start_date and end_date:
        filters["exp_start_date"] = ("between", [start_date, end_date])

    taskslist = frappe.get_list(
        "Task",
        filters=filters,
        fields=["name"]
    )

    result.update({
        "value": len(taskslist) or 0,
        "route_options": filters,
        "route": ["task"]
    })
    return result