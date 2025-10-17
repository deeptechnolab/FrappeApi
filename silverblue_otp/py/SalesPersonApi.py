import frappe
import frappe.utils
from datetime import datetime, timedelta
from silverblue_otp.utils.commonAPIs import (
    logged_in_sales_person_details,
    logged_in_user_details,
)
from silverblue_otp.utils.commonAPIs import get_date_range, getWorkingDays


# Sales Order Print link
@frappe.whitelist()
def print_sales_order(SalesRecord, Doctype):
    base_url = frappe.utils.get_url()
    download_url = f"{base_url}/api/method/frappe.utils.print_format.download_pdf"
    params = {
        "doctype": Doctype,
        "name": SalesRecord,
        "format": "Sales Order SPOSPL Version-1",
        "no_letterhead": 0,
        "letterhead": "Common Header",
        "settings": "{}",
        "_lang": "en",
    }
    full_url = f"{download_url}?{frappe.utils.urlencode(params)}"
    return full_url


# Logged in Sales Person Details
@frappe.whitelist(allow_guest=True)
def logged_sales_person_details():
    showTeam = True
    isTemplateBased = False
    itemGroups = []
    final_result = {}
    childDesignations = []
    designationWiseUsers = {}
    details = logged_in_sales_person_details(frappe.session.user)
    employeeId = logged_in_user_details(frappe.session.user).get("employee")
    salesPersonDesignations = list(
        frappe.db.sql(
            """
                select name, custom_is_parent_sales_person, custom_hierarchy_level from `tabDesignation` where custom_is_salesperson = 1
            """,
            as_dict=True,
        )
    )
    # Template Based Logic
    if frappe.get_doc("Employee", employeeId).get("custom_target_template"):
        isTemplateBased = True
    final_result.update({"isTemplateBased": isTemplateBased})
    # Show Team Logic
    for designation in salesPersonDesignations:
        if (
            designation.get("name") == details.get("designation")
            and designation.get("custom_is_parent_sales_person") == 0
        ):
            showTeam = False
            break
    final_result.update({"showTeam": showTeam})
    # Designation Logic
    childDesignations = [
        designation["name"]
        for designation in salesPersonDesignations
        if designation["custom_hierarchy_level"]
        <= next(
            d["custom_hierarchy_level"]
            for d in salesPersonDesignations
            if d["name"] == details.get("designation")
        )
    ]
    final_result.update({"designantions": childDesignations})
    final_result.update({"curDesignation": details.get("designation")})
    # Designation Wise Users
    if showTeam:
        for designation in childDesignations:
            designationWiseUsers.update(
                {
                    designation: [
                        {
                            "salesPersonId": salesPerson["name"],
                            "salesPersonName": frappe.get_doc(
                                "Employee", salesPerson["employee"]
                            ).get("employee_name"),
                            "profilePic": frappe.request.cookies.get("user_image")
                            or "https://avatar.iran.liara.run/public/22",
                        }
                        for salesPerson in frappe.get_list(
                            "Sales Person",
                            fields=["*"],
                        )
                        if salesPerson.get("custom_employee_designation") == designation
                    ],
                }
            )
    else:
        designationWiseUsers.update(
            {
                details.get("designation"): [
                    {
                        "salesPersonId": details.get("sales_person"),
                        "salesPersonName": frappe.db.get_value(
                            "Employee",
                            {
                                "name": frappe.get_doc(
                                    "Sales Person", details.get("sales_person")
                                ).get("employee")
                            },
                            "employee_name",
                        ),
                        "profilePic": frappe.request.cookies.get("user_image")
                        or "https://avatar.iran.liara.run/public/22",
                    }
                ]
            }
        )
    final_result.update({"designationWiseUsers": designationWiseUsers})
    # Item Group Logic
    itemGroups = [
        {"group": itemGroupData.get("name"), "groupUrl": itemGroupData.get("image")}
        for itemGroupData in frappe.get_list(
            "Item Group",
            filters={"is_group": 1, "parent_item_group": "Products"},
            fields=["name", "image"],
        )
    ]
    if itemGroups:
        itemGroups.append(
            {"group": "All Groups", "groupUrl": "/files/allItemGroups.jpeg"}
        )
        final_result.update({"itemGroups": itemGroups})
    return final_result


# Helper function to get the filter product
def map_order_data(orderGroupData, achievedOrderData):
    achieved_map = {item["item_group"]: item["target"] for item in achievedOrderData}
    result = []

    for order in orderGroupData:
        item_group = order["item_group"]
        target = order["target"]
        achieved = achieved_map.get(item_group, 0)

        if item_group == "All Item Groups":
            achieved = sum(achieved_map.values()) if achievedOrderData else 0

        result.append(
            {"item_group": item_group, "target": target, "achieved": achieved}
        )

    return result


@frappe.whitelist(allow_guest=True)
def getSalesPersons():
    employee_id = logged_in_user_details(frappe.session.user).get("employee")
    active_employee_ids = frappe.get_all(
        "Employee",
        filters={"status": "Active", "name": ["!=", employee_id]},
        pluck="name",
    )
    if not active_employee_ids:
        return []
    sales_persons = frappe.get_all(
        "Sales Person",
        filters={
            "enabled": 1,
            "employee": ["in", active_employee_ids],
            "custom_employee_full_name": ["!=", ""]
        },
        fields=["name", "employee", "sales_person_name", "custom_employee_full_name"],
    )
    for sp in sales_persons:
        sp["user_id"] = frappe.get_value("Employee", sp.get("employee"), "user_id")

    return sales_persons


@frappe.whitelist()
def targetDets(
    type="Self",
    SalesPerson=None,
    timespan="Today",
    fromDate=None,
    toDate=None,
    itemType="All",
    item=None,
):
    # Initialize merged result
    merged_result = {
        "fromDate": None,
        "to_date": None,
        "include_sundays": 0,
        "include_holidays": 0,
        "daily_lead": 0,
        "daily_revisit": 0,
        "sales_person": None,
        "employee": None,
        "holiday_list": None,
        "items": [],
        "leadTarget": 0,
        "revisitTarget": 0,
        "acheivedLeadTarget": 0,
        "acheivedRevisitTarget": 0,
    }
    if type == "Self":
        salesPerson = logged_in_sales_person_details(
            sales_person_id=frappe.session.user
        ).get("sales_person")
    else:
        salesPerson = SalesPerson
    if not salesPerson:
        return {"error": "No Sales Person found for the logged-in user."}

    if timespan == "Custom":
        if not fromDate or not toDate:
            return {
                "error": "Please provide both fromDate and toDate for custom timespan."
            }
    start_date, end_date = get_date_range(
        period=timespan, startDate=fromDate, endDate=toDate
    )
    if isinstance(start_date, str):
        start_date = datetime.strptime(start_date, "%Y-%m-%d").date()
    if isinstance(end_date, str):
        end_date = datetime.strptime(end_date, "%Y-%m-%d").date()
    query = """
        SELECT 
            ta.name AS targetId,
            ta.fromDate,
            ta.to_date,
            ta.including_sundays AS include_sundays,
            ta.working_on_holidays AS include_holidays,
            ta.daily_lead_target AS daily_lead,
            ta.daily_revisit_target AS daily_revisit,
            sp.name AS sales_person,
            sp.employee AS employee,
            e.holiday_list AS holiday_list,
            digt.items AS item_group,
            digt.target AS orderTarget
        FROM `tabTarget Assignment` ta
        LEFT JOIN `tabDaily Item Group Target` digt ON ta.name = digt.parent
        LEFT JOIN `tabSales Person` sp ON ta.sales_person_id = sp.name
        LEFT JOIN `tabEmployee` e ON sp.employee = e.name
        WHERE ta.sales_person_id = %s
        AND ta.fromDate <= %s
        AND ta.to_date >= %s
    """

    raw_results = frappe.db.sql(
        query, (salesPerson, end_date, start_date), as_dict=True
    )
    grouped = {}
    for row in raw_results:
        tid = row["targetId"]
        if tid not in grouped:
            grouped[tid] = {
                "targetId": tid,
                "fromDate": max(row["fromDate"], start_date).strftime("%Y-%m-%d"),
                "to_date": min(row["to_date"], end_date).strftime("%Y-%m-%d"),
                "include_sundays": row["include_sundays"],
                "include_holidays": row["include_holidays"],
                "daily_lead": row["daily_lead"],
                "daily_revisit": row["daily_revisit"],
                "sales_person": row["sales_person"],
                "employee": row["employee"],
                "holiday_list": row["holiday_list"],
                "items": [],
            }
        if row["item_group"]:
            grouped[tid]["items"].append(
                {
                    "item": row["item_group"],
                    "orderTarget": int(row["orderTarget"])
                    * getWorkingDays(
                        start_date,
                        end_date,
                        row["include_sundays"],
                        row["include_holidays"],
                        row["holiday_list"],
                    ),
                }
            )
    for data in grouped.values():
        working_days = getWorkingDays(
            data["fromDate"],
            data["to_date"],
            data["include_sundays"],
            data["include_holidays"],
            data["holiday_list"],
        )
        data["leadTarget"] = int(data["daily_lead"]) * working_days
        data["revisitTarget"] = int(data["daily_revisit"]) * working_days

        data["acheivedLeadTarget"] = frappe.db.count(
            "Lead",
            filters={
                "custom_sales_person": data["sales_person"],
                "creation": [
                    "between",
                    [data["fromDate"] + " 00:00:00", data["to_date"] + " 23:59:59"],
                ],
            },
        )

        data["acheivedRevisitTarget"] = frappe.db.count(
            "Event",
            filters={
                "custom_sales_person": data["sales_person"],
                "status": "Closed",
                "creation": [
                    "between",
                    [data["fromDate"] + " 00:00:00", data["to_date"] + " 23:59:59"],
                ],
            },
        )

    # Merge all grouped values
    for data in grouped.values():
        if (
            not merged_result["fromDate"]
            or data["fromDate"] < merged_result["fromDate"]
        ):
            merged_result["fromDate"] = data["fromDate"]
        if not merged_result["to_date"] or data["to_date"] > merged_result["to_date"]:
            merged_result["to_date"] = data["to_date"]

        merged_result["include_sundays"] = (
            merged_result["include_sundays"] or data["include_sundays"]
        )
        merged_result["include_holidays"] = (
            merged_result["include_holidays"] or data["include_holidays"]
        )
        merged_result["daily_lead"] = data["daily_lead"]
        merged_result["daily_revisit"] = data["daily_revisit"]
        merged_result["sales_person"] = data["sales_person"]
        merged_result["employee"] = data["employee"]
        merged_result["holiday_list"] = data["holiday_list"]
        merged_result["items"].extend(data["items"])

        merged_result["leadTarget"] += data["leadTarget"]
        merged_result["revisitTarget"] += data["revisitTarget"]
        merged_result["acheivedLeadTarget"] += data["acheivedLeadTarget"]
        merged_result["acheivedRevisitTarget"] += data["acheivedRevisitTarget"]

    # Filter items if itemType and item are specified
    if itemType in ["Item Group", "Item"] and item:
        merged_result["items"] = [
            i for i in merged_result["items"] if i["item"] == item
        ]

    return [merged_result]


# Fetch Item Groups
@frappe.whitelist(allow_guest=True)
def fetchItemGroups():
    item_groups = frappe.get_list(
        "Item Group",
        filters={"parent_item_group": "Products"},
        fields=["name", "item_group_name"],
    )
    item_groups.insert(0, {"name": "All Groups", "item_group_name": "All Groups"})
    return item_groups


# Fetch Items Based on Item Group
@frappe.whitelist(allow_guest=True)
def fetchItems(itemGroup=None):
    filters = {
        "is_sales_item": 1,
        "disabled": 0,
    }

    if itemGroup:
        filters["item_group"] = itemGroup

    items = frappe.get_list(
        "Item",
        filters=filters,
        fields=["name", "item_name"],
    )
    return items



# Target Analytics
@frappe.whitelist()
def targetAnalytics(**kwargs):
    """
    Get total target amount for an employee, considering holidays and Sundays.
    Rules:
    1. including_sundays=1, working_on_holidays=1 => count all days
    2. including_sundays=1, working_on_holidays=0 => skip holidays
    3. including_sundays=0, working_on_holidays=1 => skip Sundays
    4. including_sundays=0, working_on_holidays=0 => skip Sundays + holidays
    """
    from silverblue_otp.utils.commonAPIs import get_creation_date_filters
    from datetime import timedelta

    # ---------------- AUTH ---------------- #
    employeeId, salesPersonId = _get_employee_and_salesperson(**kwargs)
    if not employeeId and not salesPersonId:
        frappe.response["http_status_code"] = 401
        return {"status": "Unauthorized", "message": "Please login first."}

    # ---------------- FILTERS ---------------- #
    salesPerson_filter_for_target = _get_sales_person_filter_for_target(
        kwargs, salesPersonId
    )
    salesPerson_filter_for_orders = _get_sales_person_filter_for_orders(
        kwargs, salesPersonId
    )
    start_date, end_date, date_filter = _get_date_filter(
        kwargs, get_creation_date_filters
    )
    order_date_filter = _get_order_date_filter(kwargs, get_creation_date_filters)

    # ---------------- FETCH DATA ---------------- #
    target_data = _fetch_targets(
        salesPerson_filter_for_target, date_filter, "Occasion Based"
    ) or _fetch_targets(salesPerson_filter_for_target, date_filter)
    if not target_data:
        frappe.response["http_status_code"] = 404
        return {"status": "No data found", "message": "No records matching the filters"}

    # ---------------- PRELOAD HOLIDAYS ---------------- #
    holidays_map = _preload_holidays(target_data)

    # ---------------- CALCULATE TOTAL ---------------- #
    total_target_amount = _calculate_total(
        target_data, start_date, end_date, holidays_map
    )

    # return _fetch_orders(salesPerson_filter_for_orders, order_date_filter)

    return {
        "status": "success",
        "total_target_amount": total_target_amount,
        "achieved_target": _fetch_orders(
            salesPerson_filter_for_orders, order_date_filter
        ).get("achieved_target", 0),
        "total_orders": _fetch_orders(
            salesPerson_filter_for_orders, order_date_filter
        ).get("total_orders", 0),
        "total_completed_orders": _fetch_orders(
            salesPerson_filter_for_orders, order_date_filter
        ).get("completed_orders", 0),
        "total_cancelled_orders": _fetch_orders(
            salesPerson_filter_for_orders, order_date_filter
        ).get("cancelled_orders", 0),
        "total_not_delivered_orders": _fetch_orders(
            salesPerson_filter_for_orders, order_date_filter
        ).get("not_delivered_orders", 0),
        "total_not_billed_orders": _fetch_orders(
            salesPerson_filter_for_orders, order_date_filter
        ).get("not_billed_orders", 0),
        "total_pending_orders": _fetch_orders(
            salesPerson_filter_for_orders, order_date_filter
        ).get("pending_orders", 0),
    }


# ----------- HELPERS FOR TARGET ANALYTICS ----------- #
def _get_employee_and_salesperson(**kwargs):
    employeeId = kwargs.get("employee_id") if kwargs.get("employee_id") else None
    salesPersonId = kwargs.get("sales_person") if kwargs.get("sales_person") else None
    return employeeId, salesPersonId


def _get_sales_person_filter_for_target(kwargs, salesPersonId):
    is_self = int(kwargs.get("is_self", 1))
    if is_self:
        return f"ta.sales_person_id = '{salesPersonId}'"
    specific_employee = kwargs.get("specific_employee")
    if specific_employee:
        return f"ta.sales_person_id = '{specific_employee}'"
    return f"""
        ta.sales_person_id IN (
            SELECT name FROM `tabSales Person`
            WHERE lft > (SELECT lft FROM `tabSales Person` WHERE name='{salesPersonId}')
            AND rgt < (SELECT rgt FROM `tabSales Person` WHERE name='{salesPersonId}')
        )
    """


def _get_sales_person_filter_for_orders(kwargs, salesPersonId):
    is_self = int(kwargs.get("is_self", 1))
    if is_self:
        return f"so.custom_sales_person = '{salesPersonId}'"
    specific_employee = kwargs.get("specific_employee")
    if specific_employee:
        return f"so.custom_sales_person = '{specific_employee}'"
    return f"""
        so.custom_sales_person IN (
            SELECT name FROM `tabSales Person`
            WHERE lft > (SELECT lft FROM `tabSales Person` WHERE name='{salesPersonId}')
            AND rgt < (SELECT rgt FROM `tabSales Person` WHERE name='{salesPersonId}')
        )
    """


def _get_date_filter(kwargs, get_creation_date_filter):
    date_filter, start_date, end_date = "", None, None
    if kwargs.get("filterBy"):
        start_date, end_date = get_creation_date_filter(
            kwargs.get("filterBy"), kwargs.get("start_date"), kwargs.get("to_date")
        )
        date_filter = (
            f"AND ta.fromdate <= '{end_date}' AND ta.to_date >= '{start_date}'"
        )
    return start_date, end_date, date_filter


def _get_order_date_filter(kwargs, get_creation_date_filter):
    date_filter = ""
    if kwargs.get("filterBy"):
        start_date, end_date = get_creation_date_filter(
            kwargs.get("filterBy"), kwargs.get("start_date"), kwargs.get("to_date")
        )
        date_filter = f"AND so.transaction_date BETWEEN '{start_date}' AND '{end_date}'"
    return date_filter


def _fetch_targets(salesPerson_filter_for_target, date_filter, target_type=None):
    type_condition = f"AND ta.target_type = '{target_type}'" if target_type else ""
    return frappe.db.sql(
        f"""
        SELECT 
            ta.name as target_assignment,
            ta.target_type,
            ta.fromdate,
            ta.to_date,
            ta.holiday_list,
            ta.including_sundays,
            ta.working_on_holidays,
            SUM(dit.target_amount) as total_target_amount
        FROM `tabTarget Assignment` ta
        LEFT JOIN `tabDaily Item Group Target` dit ON dit.parent = ta.name
        WHERE {salesPerson_filter_for_target} {date_filter} {type_condition}
        GROUP BY ta.name, ta.target_type
        """,
        as_dict=True,
    )


def _fetch_orders(sp_filter_orders, date_filter):
    """Fetch all order stats in a single query with conditional aggregation."""
    data = frappe.db.sql(
        f"""
        SELECT
            COALESCE(SUM(CASE WHEN so.status IN ('To Deliver','Completed') AND so.docstatus=1 THEN so.rounded_total END), 0) AS achieved_target,
            COUNT(CASE WHEN so.docstatus = 1 THEN 1 END) AS total_orders,
            COUNT(CASE WHEN so.docstatus = 1 AND so.status = 'Completed' THEN 1 END) AS completed_orders,
            COUNT(CASE WHEN so.docstatus = 2 THEN 1 END) AS cancelled_orders,
            COUNT(CASE WHEN so.docstatus = 1 AND so.delivery_status = 'Not Delivered' THEN 1 END) AS not_delivered_orders,
            COUNT(CASE WHEN so.docstatus = 1 AND so.status = 'To Bill' THEN 1 END) AS not_billed_orders,
            COUNT(CASE WHEN so.docstatus = 1 AND so.status = 'To Deliver and Bill' THEN 1 END) AS pending_orders
        FROM `tabSales Order` so
        WHERE {sp_filter_orders} {date_filter}
        """,
        as_dict=True,
    )
    return (
        data[0]
        if data
        else {
            "achieved_target": 0,
            "total_orders": 0,
            "completed_orders": 0,
            "cancelled_orders": 0,
            "not_delivered_orders": 0,
            "not_billed_orders" : 0,
            "pending_orders" : 0
        }
    )


def _preload_holidays(target_data):
    holiday_lists = {
        row["holiday_list"] for row in target_data if row.get("holiday_list")
    }
    holidays_map = {}
    if holiday_lists:
        holiday_records = frappe.db.sql(
            f"""
            SELECT parent, holiday_date 
            FROM `tabHoliday` 
            WHERE parent IN ({",".join(["%s"] * len(holiday_lists))})
            """,
            tuple(holiday_lists),
            as_dict=True,
        )
        for h in holiday_records:
            holidays_map.setdefault(h["parent"], set()).add(h["holiday_date"])
    return holidays_map


def _calculate_total(target_data, start_date, end_date, holidays_map):
    from datetime import timedelta

    total_target_amount = 0
    day_ptr = start_date

    while day_ptr <= end_date:
        for row in target_data:
            if not (row["fromdate"] <= day_ptr <= row["to_date"]):
                continue

            inc_sundays = row.get("including_sundays", 0)
            work_holidays = row.get("working_on_holidays", 0)
            hlist = row.get("holiday_list")

            is_sunday = day_ptr.weekday() == 6
            is_holiday = hlist and day_ptr in holidays_map.get(hlist, set())

            if inc_sundays and work_holidays:
                valid = True
            elif inc_sundays and not work_holidays:
                valid = not is_holiday
            elif not inc_sundays and work_holidays:
                valid = not is_sunday
            else:
                valid = not (is_sunday or is_holiday)

            if valid:
                total_target_amount += row["total_target_amount"] or 0

        day_ptr += timedelta(days=1)
    return total_target_amount
