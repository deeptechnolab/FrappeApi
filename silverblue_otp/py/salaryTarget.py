import frappe
import calendar
from datetime import datetime, timedelta
from silverblue_otp.utils.commonAPIs import logged_in_sales_person_details, logged_in_user_details


@frappe.whitelist(allow_guest=True)
def get_months():
    result = []
    months = [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June", 
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
        "Custom",
    ]
    default_option = months[datetime.now().month - 1]
    result.append({"months" : months})
    result.append({"default_option": default_option})
    return result


@frappe.whitelist(allow_guest=True)
def years():
    result = []
    current_year = datetime.now().year
    default_option = current_year
    years = [year for year in range(current_year - 5, current_year + 5)]
    result.append({"years" : years})
    result.append({"default_option": default_option})
    return result


@frappe.whitelist(allow_guest=True)
def get_days_of_month(month_name, year):
    month_number = datetime.strptime(month_name, "%B").month
    num_days = calendar.monthrange(int(year), month_number)[1]
    dates = [
        f"{year}-{month_number:02d}-{day:02d}" 
        for day in range(1, num_days + 1)
    ]
    return dates


@frappe.whitelist(allow_guest=True)
def get_dates_from_date_range(monthType, from_date, to_date):
    if monthType == "Custom":
        from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
        to_date = datetime.strptime(to_date, "%Y-%m-%d").date()
        date_list = []
        current_date = from_date
        while current_date <= to_date:
            date_list.append(current_date)
            current_date += timedelta(days=1)
    dates = [date.strftime("%Y-%m-%d") for date in date_list]
    return dates


@frappe.whitelist(allow_guest=True)
def get_sales_persons_designations():
    result = []
    data = [""] + [
        data.get("name")
        for data in frappe.get_list(
            "Designation", filters={"custom_is_salesperson": 1}, fields=["name"]
        )
    ]
    default_option = logged_in_sales_person_details(frappe.session.user).get(
        "designation"
    )
    result.append({"DesignationData": data})
    result.append({"default_option": default_option})
    return result


@frappe.whitelist(allow_guest=True)
def get_salesPersons():
    result = []
    salesNames = [""] + [
        data.get("sales_person_name")
        for data in frappe.get_list(
            "Sales Person", filters={"enabled": 1}, fields=["sales_person_name"]
        )
    ]
    default_option = logged_in_sales_person_details(frappe.session.user).get(
        "sales_person_name"
    )
    result.append({"salesPersons": salesNames})
    result.append({"default_option": default_option})
    return result
    
# Helper function to get the team members
def getTeamMembers(type, salesPerson):
    if type == "Team":
        def fetch_sub_sales_persons(parent_sales_person):
            sub_sales_persons = frappe.get_list(
                "Sales Person",
                filters={
                    "parent_sales_person": get_the_salesPerson_id(parent_sales_person)
                },
                fields=["sales_person_name"],
            )
            sub_person_names = [
                person["sales_person_name"] for person in sub_sales_persons
            ]
            for sub_person in sub_sales_persons:
                sub_person_names.extend(
                    fetch_sub_sales_persons(sub_person["sales_person_name"])
                )
            return sub_person_names

        all_sub_sales_persons = fetch_sub_sales_persons(salesPerson)
        if len(all_sub_sales_persons) == 0:
            return None
        else:
            return [salesPerson] + sorted(all_sub_sales_persons)
    elif type == "Self":
        return [salesPerson]


# helper function to get the sales person id
def get_the_salesPerson_id(salesPersonName):
    return frappe.db.get_value(
        "Sales Person", {"sales_person_name": salesPersonName}, "name"
    )


# Get the dates of the Month(Helper function)
def Get_Dates_Of_Month(month_name, year):
    month_number = datetime.strptime(month_name, "%B").month
    num_days = calendar.monthrange(int(year), month_number)[1]
    dates = [f"{year}-{month_number:02d}-{day:02d}" for day in range(1, num_days + 1)]
    return dates


# Calculate Salary for sales persons
def salaryCalculation(salesPersons, dates, type="Self"):
    final_result = []
    date_objects = [datetime.strptime(d, "%Y-%m-%d").date() for d in dates]
    if type == "Self":
        for data in salesPersons:
            salesPersonRecord = frappe.get_doc(
                "Sales Person", get_the_salesPerson_id(data)
            )
            employee_name = frappe.db.get_value(
                "Employee", {"name": salesPersonRecord.get("employee")}, "employee_name"
            )
            employee_margin = frappe.db.get_value("Employee", {"name": salesPersonRecord.get("employee")}, "custom_per_order_margin") or 0
            person_data = {
                "employee_name": employee_name,
                "sales_person": salesPersonRecord.get("sales_person_name"),
                "designation": salesPersonRecord.get("custom_employee_designation"),
                "dates": [{}],
                "salary": [{}]
            }
            person_data["dates"][0].update({
                date.strftime("%Y-%m-%d"): f"{boxCount(salesPersonName=salesPersonRecord.get('name'), date=date.strftime('%Y-%m-%d'), itemGroup=None)} / NA"
                for date in date_objects
            })
            person_data["salary"][0].update({
                date.strftime("%Y-%m-%d"): f"{employee_margin * boxCount(salesPersonName=salesPersonRecord.get('name'), date=date.strftime('%Y-%m-%d'), itemGroup=None)}"
                for date in date_objects
            })
            if salesPersonRecord.get("custom_daily_item_group_details"):
                for itemGroupDets in salesPersonRecord.get("custom_daily_item_group_details"):
                    start_date = itemGroupDets.get("date")
                    end_date = itemGroupDets.get("to_date")
                    target = itemGroupDets.get("target")
                    itemGroup = itemGroupDets.get("item_group")
                    if start_date and end_date and target:
                        for date in date_objects:
                            if start_date <= date <= end_date:
                                acheived_target = boxCount(
                                    salesPersonName=salesPersonRecord.get("name"),
                                    date=date.strftime("%Y-%m-%d"),
                                    itemGroup=itemGroup
                                )
                                salary_per_box = employee_margin * acheived_target
                                person_data["dates"][0][date.strftime("%Y-%m-%d")] = f"{acheived_target} / {target}"
                                person_data["salary"][0][date.strftime("%Y-%m-%d")] = f"{salary_per_box}"
            final_result.append(person_data)
        return final_result
    elif type == "Team":
        date_objects = [datetime.strptime(d, "%Y-%m-%d").date() for d in dates]
        for data in salesPersons:
            salesPersonRecord = frappe.get_doc(
                "Sales Person", get_the_salesPerson_id(data)
            )
            employee_name = frappe.db.get_value(
                "Employee", {"name": salesPersonRecord.get("employee")}, "employee_name"
            )
            employee_margin = frappe.db.get_value("Employee", {"name": salesPersonRecord.get("employee")}, "custom_per_order_margin") or 0
            person_data = {
                "employee_name": employee_name,
                "sales_person": salesPersonRecord.get("sales_person_name"),
                "designation": salesPersonRecord.get("custom_employee_designation"),
                "dates": [{}],
                "salary": [{}]
            }
            person_data["dates"][0].update({
                date.strftime("%Y-%m-%d"): f"{boxCount(salesPersonName=salesPersonRecord.get('name'), date=date.strftime('%Y-%m-%d'), itemGroup=None)} / NA"
                for date in date_objects
            })
            person_data["salary"][0].update({
                date.strftime("%Y-%m-%d"): f"{employee_margin * boxCount(salesPersonName=salesPersonRecord.get('name'), date=date.strftime('%Y-%m-%d'), itemGroup=None)}"
                for date in date_objects
            })
            if salesPersonRecord.get("custom_daily_item_group_details"):
                for itemGroupDets in salesPersonRecord.get(
                    "custom_daily_item_group_details"
                ):
                    start_date = itemGroupDets.get("date")
                    end_date = itemGroupDets.get("to_date")
                    target = itemGroupDets.get("target")
                    itemGroup = itemGroupDets.get("item_group")
                    if start_date and end_date and target:
                        for date in date_objects:
                            if start_date <= date <= end_date:
                                acheived_target = boxCount(salesPersonName=salesPersonRecord.get("name"), date=date.strftime("%Y-%m-%d"), itemGroup=itemGroup)
                                salary_per_box = employee_margin * acheived_target
                                person_data["dates"][0][date.strftime("%Y-%m-%d")] = f"{acheived_target} / {target}"
                                person_data["salary"][0][date.strftime("%Y-%m-%d")] = f"{salary_per_box}"
            final_result.append(person_data)
        return final_result

# Helper function to get the order quantity
def boxCount(salesPersonName, date, itemGroup):
    quantity = 0
    sales_order_records = frappe.get_list(
        "Sales Order",
        filters={
            "custom_sales_person": salesPersonName,
            "transaction_date": date,
            "docstatus": 1,
        },
        fields=["name"],
    )
    for orderData in sales_order_records:
        sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
        if sales_order_record:
            for orderItem in sales_order_record.get("items"):
                if itemGroup in getParentGroups(orderItem.get("item_group")):
                    quantity += orderItem.get("qty")
    return quantity


# Helper functions to Get Parent Item Groups
def getParentGroups(itemGroup):
    itemGroupRecord = frappe.get_doc("Item Group", itemGroup)
    parentGroups = []
    while itemGroupRecord.parent_item_group:
        parentGroups.append(itemGroupRecord.parent_item_group)
        itemGroupRecord = frappe.get_doc("Item Group", itemGroupRecord.parent_item_group)
    return parentGroups

# Get the dates from the range
@frappe.whitelist()
def get_dates_from_date_rangeFormat(from_date, to_date):
    from_date = datetime.strptime(from_date, "%Y-%m-%d").date()
    to_date = datetime.strptime(to_date, "%Y-%m-%d").date()
    date_list = []
    current_date = from_date
    while current_date <= to_date:
        date_list.append(current_date)
        current_date += timedelta(days=1)
    return [date.strftime("%Y-%m-%d") for date in date_list]


@frappe.whitelist(allow_guest=True)
def fetchSalesPersonDetails(
    monthType=None,
    year=None,
    designation=None,
    from_date=None,
    to_date=None,
    type="Self",
    salesPerson=None,
):
    if monthType != "Custom":
        dates = Get_Dates_Of_Month(monthType, year)
    else:
        dates = get_dates_from_date_rangeFormat(from_date, to_date)
    if designation is not None and salesPerson is not None and type == "Self":
        salesPersons = [
            data.get("sales_person_name")
            for data in frappe.get_list(
                "Sales Person",
                filters={
                    "name": get_the_salesPerson_id(salesPerson),
                    "custom_employee_designation": designation,
                },
                fields=["sales_person_name"],
            )
        ]
        return salaryCalculation(salesPersons, dates, type=type)
    elif designation is not None and salesPerson is not None and type == "Team":
        salesPersons = getTeamMembers(salesPerson=salesPerson, type="Team")
        if salesPersons is None:
            return
        else:
            return salaryCalculation(salesPersons, dates, type="Team")
    elif designation is not None and salesPerson is None and type == "Team":
        designationWiseSalesPersons = [
            data.get("sales_person_name")
            for data in frappe.get_list(
                "Sales Person",
                filters={"custom_employee_designation": designation},
                fields=["sales_person_name"],
            )
        ]
        salesPersons = []
        for data in designationWiseSalesPersons:
            team_members = getTeamMembers(salesPerson=data, type="Team")
            if team_members:
                salesPersons.extend(team_members)
        if not salesPersons:
            return f"{designation} doesn't have any team."
        else:
            return salaryCalculation(salesPersons, dates, type="Team")
    elif designation is not None and salesPerson is None and type == "Self":
        salesPersons = [
            data.get("sales_person_name")
            for data in frappe.get_list(
                "Sales Person",
                filters={"custom_employee_designation": designation},
                fields=["sales_person_name"],
            )
        ]
        return salaryCalculation(salesPersons, dates, type="Self")
    elif designation is None and salesPerson is not None and type == "Self":
        salesPersons = [
            data.get("sales_person_name")
            for data in frappe.get_list(
                "Sales Person",
                filters={"name": get_the_salesPerson_id(salesPerson)},
                fields=["sales_person_name"],
            )
        ]
        return salaryCalculation(salesPersons, dates, type="Self")
    elif designation is None and salesPerson is not None and type == "Team":
        salesPersons = getTeamMembers(salesPerson=salesPerson, type="Team")
        if salesPersons is None:
            return
        else:
            return salaryCalculation(salesPersons, dates, type="Team")
    elif (designation is None and salesPerson is None) and (
        type == "Team" or type == "Self"
    ):
        return ""


@frappe.whitelist(allow_guest=True)
def defaultValues():
    result = []
    months = [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June", 
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
        "Custom",
    ]
    current_year = datetime.now().year
    default_month = months[datetime.now().month - 1]
    default_designation = logged_in_sales_person_details(frappe.session.user).get(
        "designation"
    )
    default_salesPerson = logged_in_sales_person_details(frappe.session.user).get(
        "sales_person_name"
    )
    result.append({
        "month" : default_month,
        "year" : current_year,
        "designation" : default_designation,
        "salesPerson" : default_salesPerson
    })
    return result


        

