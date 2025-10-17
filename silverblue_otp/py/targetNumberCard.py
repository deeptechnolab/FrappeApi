import frappe
from datetime import datetime, timedelta
import calendar

logged_in_user = frappe.session.user
employee_name = frappe.db.get_value(
    "Employee", {"user_id": logged_in_user}, ["name", "designation"]
)
sales_person_name = (
    "Sales Team"
    if logged_in_user == "Administrator"
    else (
        frappe.db.get_value("Sales Person", {"employee": employee_name[0]}, "name")
        if employee_name
        else None
    )
)


# Lead Target API
@frappe.whitelist(allow_guest=True)
def get_todays_lead_target(type="Team"):
    today_date = datetime.now().date()
    lead_list = []
    result = {}
    total_lead_achieved = 0
    self_target = 0
    if sales_person_name == "Sales Team":
        if type == "Team":
            sales_person_records = frappe.get_list("Sales Person", fields=["name"])
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        lead_date = lead.date
                        lead_to = lead.to
                        lead_target = lead.target
                        if lead_date and lead_to:
                            if lead_date <= today_date <= lead_to:
                                self_target += lead_target
                leads_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                    },
                )
                leads_data = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leads_data)
                total_lead_achieved += leads_today
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            if sales_person_doc.custom_lead:
                for lead in sales_person_doc.custom_lead:
                    lead_date = lead.date
                    lead_to = lead.to
                    lead_target = lead.target
                    if lead_date and lead_to:
                        if lead_date <= today_date <= lead_to:
                            self_target += lead_target
            leads_today = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
            )
            leads_data = frappe.get_list(
                "Lead",
                filters={
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
                fields=[
                    "title",
                    "custom_sales_person",
                    "status",
                    "custom_lead_group",
                    "mobile_no",
                    "custom_lead_response",
                    "industry",
                ],
            )
            lead_list.extend(leads_data)
            total_lead_achieved += leads_today
    else:
        if type == "Team":
            sales_person_records = frappe.get_list("Sales Person", fields=["name"])
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data.get("name"))
                if sales_person_doc.custom_lead:
                    for data in sales_person_doc.custom_lead:
                        lead_date = data.get("date")
                        lead_to = data.get("to")
                        lead_target = data.get("target")
                        if lead_date and lead_to:
                            if lead_date <= today_date <= lead_to:
                                self_target += lead_target
                    leads_today = frappe.db.count(
                        "Lead",
                        {
                            "custom_sales_person": sales_person_doc.get("name"),
                            "creation": [
                                "between",
                                [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                            ],
                        },
                    )
                    leads_data = frappe.get_list(
                        "Lead",
                        filters={
                            "custom_sales_person": sales_person_doc.get("name"),
                            "creation": [
                                "between",
                                [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                            ],
                        },
                        fields=[
                            "title",
                            "custom_sales_person",
                            "status",
                            "custom_lead_group",
                            "mobile_no",
                            "custom_lead_response",
                            "industry",
                        ],
                    )
                    lead_list.extend(leads_data)
                    total_lead_achieved += leads_today
        elif type == "Self":
            sales_person_record = frappe.get_doc("Sales Person", sales_person_name)
            if sales_person_record.custom_lead:
                for data in sales_person_record.custom_lead:
                    lead_date = data.get("date")
                    lead_to = data.get("to")
                    lead_target = data.get("target")
                    if lead_date and lead_to:
                        if lead_date <= today_date <= lead_to:
                            self_target += lead_target
            leads_today = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": sales_person_record.get("name"),
                    "creation": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
            )
            leads_data = frappe.get_list(
                "Lead",
                filters={
                    "custom_sales_person": sales_person_record.get("name"),
                    "creation": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
                fields=[
                    "title",
                    "custom_sales_person",
                    "status",
                    "custom_lead_group",
                    "mobile_no",
                    "custom_lead_response",
                    "industry",
                ],
            )
            lead_list.extend(leads_data)
            total_lead_achieved += leads_today
    result.update(
        {
            "value": self_target,
            "fieldtype": "Int",
            "selfLeadAcheived": total_lead_achieved,
            "lead_data": lead_list,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_weeks_lead_target(type="Team"):
    result = {}
    total_target = 0
    lead_list = []
    lead_target_acheived = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    start_of_the_week = frappe.db.get_single_value(
        "System Settings", "first_day_of_the_week"
    )
    weekday_index = list(calendar.day_name).index(start_of_the_week)
    today_date = datetime.now().date()
    today_weekday = today_date.weekday()
    days_difference = (today_weekday - weekday_index) % 7
    start_date = today_date - timedelta(days=days_difference)
    this_weeks_dates = [(start_date + timedelta(days=i)) for i in range(7)]
    filtered_dates = this_weeks_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                custom_lead_data = []
                holiday_dates = set()
                sunday_dates = set()
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )
                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if (
                        lead["including_sundays"] == 0
                        and lead["consider_holiday_list"] == 0
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if (
                        lead["consider_holiday_list"] == 1
                        and lead["including_sundays"] == 0
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    if (
                        lead["consider_holiday_list"] == 1
                        and lead["including_sundays"] == 1
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_weeks_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_weeks_today
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                custom_lead_data = []
                holiday_dates = set()
                sunday_dates = set()
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )
                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if (
                        lead["including_sundays"] == 0
                        and lead["consider_holiday_list"] == 0
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if (
                        lead["consider_holiday_list"] == 1
                        and lead["including_sundays"] == 0
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    if (
                        lead["consider_holiday_list"] == 1
                        and lead["including_sundays"] == 1
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
            leads_this_weeks_today = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
            )
            leadData = frappe.get_list(
                "Lead",
                filters={
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
                fields=[
                    "title",
                    "custom_sales_person",
                    "status",
                    "custom_lead_group",
                    "mobile_no",
                    "custom_lead_response",
                    "industry",
                ],
            )
            lead_list.extend(leadData)
            lead_target_acheived += leads_this_weeks_today
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                custom_lead_data = []
                holiday_dates = set()
                sunday_dates = set()
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )
                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if (
                        lead["including_sundays"] == 0
                        and lead["consider_holiday_list"] == 0
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if (
                        lead["consider_holiday_list"] == 1
                        and lead["including_sundays"] == 0
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    if (
                        lead["consider_holiday_list"] == 1
                        and lead["including_sundays"] == 1
                    ):
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_weeks_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_weeks_today
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            custom_lead_data = []
            holiday_dates = set()
            sunday_dates = set()
            if sales_person_doc.get("custom_lead"):
                for lead in sales_person_doc.get("custom_lead"):
                    custom_lead_data.append(
                        {
                            "from_date": lead.get("date"),
                            "to_date": lead.get("to"),
                            "lead_target": lead.get("target"),
                            "including_sundays": lead.get("including_sundays"),
                            "consider_holiday_list": lead.get("consider_holiday_list"),
                        }
                    )
                    if lead.get("holiday_list"):
                        holiday_record = frappe.get_doc(
                            "Holiday List", lead.get("holiday_list")
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for lead in custom_lead_data:
                if (
                    lead["including_sundays"] == 0
                    and lead["consider_holiday_list"] == 0
                ):
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if (
                    lead["consider_holiday_list"] == 1
                    and lead["including_sundays"] == 0
                ):
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                if (
                    lead["consider_holiday_list"] == 1
                    and lead["including_sundays"] == 1
                ):
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if lead["from_date"] <= date <= lead["to_date"]:
                        total_target += lead["lead_target"]
            leads_this_weeks_today = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
            )
            leadData = frappe.get_list(
                "Lead",
                filters={
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
                fields=[
                    "title",
                    "custom_sales_person",
                    "status",
                    "custom_lead_group",
                    "mobile_no",
                    "custom_lead_response",
                    "industry",
                ],
            )
            lead_list.extend(leadData)
            lead_target_acheived += leads_this_weeks_today
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "LeadAcheived": lead_target_acheived,
            "lead_data": lead_list,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_months_lead_target(type="Team"):
    result = {}
    total_target = 0
    lead_list = []
    lead_target_acheived = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    today_date = datetime.now().date()
    start_date = today_date.replace(day=1)
    _, last_day = calendar.monthrange(today_date.year, today_date.month)
    end_date = today_date.replace(day=last_day)
    this_month_dates = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
    ]
    filtered_dates = this_month_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_lead_data = []
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )

                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_months_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_months_today
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_lead_data = []
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )

                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_lead_data = []
            if sales_person_doc.custom_lead:
                for lead in sales_person_doc.custom_lead:
                    custom_lead_data.append(
                        {
                            "from_date": lead.date,
                            "to_date": lead.to,
                            "lead_target": lead.target,
                            "including_sundays": lead.including_sundays,
                            "consider_holiday_list": lead.consider_holiday_list,
                        }
                    )

                    if lead.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", lead.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for lead in custom_lead_data:
                if lead["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if lead["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if lead["from_date"] <= date <= lead["to_date"]:
                        total_target += lead["lead_target"]
            leads_this_months_today = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
            )
            leadData = frappe.get_list(
                "Lead",
                filters={
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
                fields=[
                    "title",
                    "custom_sales_person",
                    "status",
                    "custom_lead_group",
                    "mobile_no",
                    "custom_lead_response",
                    "industry",
                ],
            )
            lead_list.extend(leadData)
            lead_target_acheived += leads_this_months_today
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_lead_data = []
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )

                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_months_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_months_today
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_lead_data = []
            if sales_person_doc.custom_lead:
                for lead in sales_person_doc.custom_lead:
                    custom_lead_data.append(
                        {
                            "from_date": lead.date,
                            "to_date": lead.to,
                            "lead_target": lead.target,
                            "including_sundays": lead.including_sundays,
                            "consider_holiday_list": lead.consider_holiday_list,
                        }
                    )

                    if lead.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", lead.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for lead in custom_lead_data:
                if lead["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if lead["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if lead["from_date"] <= date <= lead["to_date"]:
                        total_target += lead["lead_target"]
            leads_this_months_today = frappe.db.count(
                "Lead",
                {
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
            )
            leadData = frappe.get_list(
                "Lead",
                filters={
                    "custom_sales_person": sales_person_name,
                    "creation": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
                fields=[
                    "title",
                    "custom_sales_person",
                    "status",
                    "custom_lead_group",
                    "mobile_no",
                    "custom_lead_response",
                    "industry",
                ],
            )
            lead_list.extend(leadData)
            lead_target_acheived += leads_this_months_today
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "LeadAcheived": lead_target_acheived,
            "lead_data": lead_list,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_years_lead_target(type="Team"):
    result = {}
    total_target = 0
    lead_target_acheived = 0
    lead_list = []
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    today_date = datetime.now().date()
    start_date = today_date.replace(month=1, day=1)
    _, last_day = calendar.monthrange(today_date.year, 12)
    end_date = today_date.replace(month=12, day=last_day)
    this_year_dates = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
    ]
    filtered_dates = this_year_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_lead_data = []
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )
                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_years_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_years_today
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_lead_data = []
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )
                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_lead_data = []
            if sales_person_doc.custom_lead:
                for lead in sales_person_doc.custom_lead:
                    custom_lead_data.append(
                        {
                            "from_date": lead.date,
                            "to_date": lead.to,
                            "lead_target": lead.target,
                            "including_sundays": lead.including_sundays,
                            "consider_holiday_list": lead.consider_holiday_list,
                        }
                    )
                    if lead.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", lead.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_years_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_years_today
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_lead_data = []
                if sales_person_doc.custom_lead:
                    for lead in sales_person_doc.custom_lead:
                        custom_lead_data.append(
                            {
                                "from_date": lead.date,
                                "to_date": lead.to,
                                "lead_target": lead.target,
                                "including_sundays": lead.including_sundays,
                                "consider_holiday_list": lead.consider_holiday_list,
                            }
                        )
                        if lead.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", lead.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_years_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": data["name"],
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_years_today
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_lead_data = []
            if sales_person_doc.custom_lead:
                for lead in sales_person_doc.custom_lead:
                    custom_lead_data.append(
                        {
                            "from_date": lead.date,
                            "to_date": lead.to,
                            "lead_target": lead.target,
                            "including_sundays": lead.including_sundays,
                            "consider_holiday_list": lead.consider_holiday_list,
                        }
                    )
                    if lead.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", lead.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
                for lead in custom_lead_data:
                    if lead["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if lead["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if lead["from_date"] <= date <= lead["to_date"]:
                            total_target += lead["lead_target"]
                leads_this_years_today = frappe.db.count(
                    "Lead",
                    {
                        "custom_sales_person": sales_person_name,
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                leadData = frappe.get_list(
                    "Lead",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "creation": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "title",
                        "custom_sales_person",
                        "status",
                        "custom_lead_group",
                        "mobile_no",
                        "custom_lead_response",
                        "industry",
                    ],
                )
                lead_list.extend(leadData)
                lead_target_acheived += leads_this_years_today
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "LeadAcheived": lead_target_acheived,
            "lead_data": lead_list,
        }
    )

    return result


# VISIT Target API
@frappe.whitelist(allow_guest=True)
def get_todays_visit_target(type="Team"):
    visit_data = []
    result = {}
    total_target = 0
    total_visit_achieved = 0
    today_date = datetime.now().date()
    if sales_person_name == "Sales Team":
        if type == "Team":
            sales_person_records = frappe.get_list("Sales Person", fields=["name"])
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        visit_date = visit.get("from")
                        visit_to = visit.to
                        visit_target = visit.target
                        if visit_date and visit_to:
                            if visit_date <= today_date <= visit_to:
                                total_target += visit_target
                visits_today = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_today
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            if sales_person_doc.custom_daily_visit_details:
                for visit in sales_person_doc.custom_daily_visit_details:
                    visit_date = visit.get("from")
                    visit_to = visit.to
                    visit_target = visit.target
                    if visit_date and visit_to:
                        if visit_date <= today_date <= visit_to:
                            total_target += visit_target
            visits_today = frappe.db.count(
                "Event",
                {
                    "custom_sales_person": sales_person_name,
                    "status": "Closed",
                    "starts_on": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
            )
            visitData = frappe.get_list(
                "Event",
                filters={
                    "custom_sales_person": sales_person_name,
                    "status": "Closed",
                    "starts_on": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
                fields=[
                    "subject",
                    "custom_sales_person",
                    "status",
                    "starts_on",
                    "ends_on",
                ],
            )
            visit_data.extend(visitData)
            total_visit_achieved += visits_today
    else:
        if type == "Team":
            sales_person_records = frappe.get_list("Sales Person", fields=["name"])
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        visit_date = visit.get("from")
                        visit_to = visit.to
                        visit_target = visit.target
                        if visit_date and visit_to:
                            if visit_date <= today_date <= visit_to:
                                total_target += visit_target
                visits_today = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_today
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            if sales_person_doc.custom_daily_visit_details:
                for visit in sales_person_doc.custom_daily_visit_details:
                    visit_date = visit.get("from")
                    visit_to = visit.to
                    visit_target = visit.target
                    if visit_date and visit_to:
                        if visit_date <= today_date <= visit_to:
                            total_target += visit_target
            visits_today = frappe.db.count(
                "Event",
                {
                    "custom_sales_person": sales_person_name,
                    "status": "Closed",
                    "starts_on": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
            )
            visitData = frappe.get_list(
                "Event",
                filters={
                    "custom_sales_person": sales_person_name,
                    "status": "Closed",
                    "starts_on": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                },
                fields=[
                    "subject",
                    "custom_sales_person",
                    "status",
                    "starts_on",
                    "ends_on",
                ],
            )
            visit_data.extend(visitData)
            total_visit_achieved += visits_today
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "visitsAcheived": total_visit_achieved,
            "visit_data": visit_data,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_weeks_visit_target(type="Team"):
    result = {}
    visit_data = []
    total_target = 0
    total_visit_achieved = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    start_of_the_week = frappe.db.get_single_value(
        "System Settings", "first_day_of_the_week"
    )
    weekday_index = list(calendar.day_name).index(start_of_the_week)
    today_date = datetime.now().date()
    today_weekday = today_date.weekday()
    days_difference = (today_weekday - weekday_index) % 7
    start_date = today_date - timedelta(days=days_difference)
    this_weeks_dates = [(start_date + timedelta(days=i)) for i in range(7)]
    filtered_dates = this_weeks_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )
                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_weeks = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_weeks
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )
                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_weeks = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": sales_person_name,
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_weeks
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )
                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_weeks = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "status": "Closed",
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_weeks
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_visit_data = []
            if sales_person_doc.custom_daily_visit_details:
                for visit in sales_person_doc.custom_daily_visit_details:
                    custom_visit_data.append(
                        {
                            "from_date": visit.get("from"),
                            "to_date": visit.to,
                            "visit_target": visit.target,
                            "including_sundays": visit.including_sundays,
                            "consider_holiday_list": visit.consider_holiday_list,
                        }
                    )
                    if visit.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", visit.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for visit in custom_visit_data:
                if visit["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if visit["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if visit["from_date"] <= date <= visit["to_date"]:
                        total_target += visit["visit_target"]
            visits_this_weeks = frappe.db.count(
                "Event",
                {
                    "custom_sales_person": sales_person_name,
                    "status": "Closed",
                    "starts_on": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
            )
            visitData = frappe.get_list(
                "Event",
                filters={
                    "custom_sales_person": sales_person_name,
                    "status": "Closed",
                    "starts_on": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
                fields=[
                    "subject",
                    "custom_sales_person",
                    "status",
                    "starts_on",
                    "ends_on",
                ],
            )
            visit_data.extend(visitData)
            total_visit_achieved += visits_this_weeks
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "visitsAcheived": total_visit_achieved,
            "visit_data": visit_data,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_months_visit_target(type="Team"):
    visit_data = []
    result = {}
    total_target = 0
    total_visit_achieved = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    today_date = datetime.now().date()
    start_date = today_date.replace(day=1)
    _, last_day = calendar.monthrange(today_date.year, today_date.month)
    end_date = today_date.replace(day=last_day)
    this_month_dates = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
    ]
    filtered_dates = this_month_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )

                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_months = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_months
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )

                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_months = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": sales_person_name,
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_months
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )

                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_months = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_months
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_visit_data = []
            if sales_person_doc.custom_daily_visit_details:
                for visit in sales_person_doc.custom_daily_visit_details:
                    custom_visit_data.append(
                        {
                            "from_date": visit.get("from"),
                            "to_date": visit.to,
                            "visit_target": visit.target,
                            "including_sundays": visit.including_sundays,
                            "consider_holiday_list": visit.consider_holiday_list,
                        }
                    )

                    if visit.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", visit.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for visit in custom_visit_data:
                if visit["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if visit["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if visit["from_date"] <= date <= visit["to_date"]:
                        total_target += visit["visit_target"]
            visits_this_months = frappe.db.count(
                "Event",
                {
                    "custom_sales_person": sales_person_name,
                    "starts_on": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
            )
            visitData = frappe.get_list(
                "Event",
                filters={
                    "custom_sales_person": sales_person_name,
                    "starts_on": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
                fields=[
                    "subject",
                    "custom_sales_person",
                    "status",
                    "starts_on",
                    "ends_on",
                ],
            )
            visit_data.extend(visitData)
            total_visit_achieved += visits_this_months
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "visitsAcheived": total_visit_achieved,
            "visit_data": visit_data,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_years_visit_target(type="Team"):
    result = {}
    visit_data = []
    total_target = 0
    total_visit_achieved = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    today_date = datetime.now().date()
    start_date = today_date.replace(month=1, day=1)
    _, last_day = calendar.monthrange(today_date.year, 12)
    end_date = today_date.replace(month=12, day=last_day)
    this_year_dates = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
    ]
    filtered_dates = this_year_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )
                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_years = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_years
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )
                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_years = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": sales_person_name,
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_years
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_visit_data = []
                if sales_person_doc.custom_daily_visit_details:
                    for visit in sales_person_doc.custom_daily_visit_details:
                        custom_visit_data.append(
                            {
                                "from_date": visit.get("from"),
                                "to_date": visit.to,
                                "visit_target": visit.target,
                                "including_sundays": visit.including_sundays,
                                "consider_holiday_list": visit.consider_holiday_list,
                            }
                        )
                        if visit.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", visit.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for visit in custom_visit_data:
                    if visit["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if visit["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if visit["from_date"] <= date <= visit["to_date"]:
                            total_target += visit["visit_target"]
                visits_this_years = frappe.db.count(
                    "Event",
                    {
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                )
                visitData = frappe.get_list(
                    "Event",
                    filters={
                        "custom_sales_person": data["name"],
                        "starts_on": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                    },
                    fields=[
                        "subject",
                        "custom_sales_person",
                        "status",
                        "starts_on",
                        "ends_on",
                    ],
                )
                visit_data.extend(visitData)
                total_visit_achieved += visits_this_years
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_visit_data = []
            if sales_person_doc.custom_daily_visit_details:
                for visit in sales_person_doc.custom_daily_visit_details:
                    custom_visit_data.append(
                        {
                            "from_date": visit.get("from"),
                            "to_date": visit.to,
                            "visit_target": visit.target,
                            "including_sundays": visit.including_sundays,
                            "consider_holiday_list": visit.consider_holiday_list,
                        }
                    )
                    if visit.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", visit.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for visit in custom_visit_data:
                if visit["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if visit["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if visit["from_date"] <= date <= visit["to_date"]:
                        total_target += visit["visit_target"]
            visits_this_years = frappe.db.count(
                "Event",
                {
                    "custom_sales_person": sales_person_name,
                    "starts_on": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
            )
            visitData = frappe.get_list(
                "Event",
                filters={
                    "custom_sales_person": sales_person_name,
                    "starts_on": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                },
                fields=[
                    "subject",
                    "custom_sales_person",
                    "status",
                    "starts_on",
                    "ends_on",
                ],
            )
            visit_data.extend(visitData)
            total_visit_achieved += visits_this_years
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "visitAcheived": total_visit_achieved,
            "visit_data": visit_data,
        }
    )

    return result


# Order Group Target API
@frappe.whitelist(allow_guest=True)
def get_todays_order_group_target(type="Team"):
    result = {}
    self_target = 0
    total_order_acheived = 0
    order_list = []
    today_date = datetime.now().date()
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        order_date = order.get("date")
                        order_to = order.get("to_date")
                        order_target = order.get("target")
                        if order_date and order_to:
                            if order_date <= today_date <= order_to:
                                self_target += order_target
                todays_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in todays_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        order_date = order.get("date")
                        order_to = order.get("to_date")
                        order_target = order.get("target")
                        if order_date and order_to:
                            if order_date <= today_date <= order_to:
                                self_target += order_target
                todays_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "transaction_date": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "transaction_date": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in todays_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        order_date = order.get("date")
                        order_to = order.get("to_date")
                        order_target = order.get("target")
                        if order_date and order_to:
                            if order_date <= today_date <= order_to:
                                self_target += order_target
                todays_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in todays_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            if sales_person_doc.custom_daily_item_group_details:
                for order in sales_person_doc.custom_daily_item_group_details:
                    order_date = order.get("date")
                    order_to = order.get("to_date")
                    order_target = order.get("target")
                    if order_date and order_to:
                        if order_date <= today_date <= order_to:
                            self_target += order_target
            todays_orders = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                    "docstatus": 1,
                },
                fields=["name"],
            )
            orderData = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [f"{today_date} 00:00:00", f"{today_date} 23:59:59"],
                    ],
                    "docstatus": 1,
                },
                fields=[
                    "customer_name",
                    "transaction_date",
                    "custom_sales_person",
                    "total_qty",
                    "rounded_total",
                ],
            )
            order_list.extend(orderData)
            for orderData in todays_orders:
                sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
                if sales_order_record:
                    for orderdata in sales_order_record.get("items"):
                        total_order_acheived += orderdata.get("qty")
    result.update(
        {
            "value": self_target,
            "fieldtype": "Int",
            "ordersAcheived": total_order_acheived,
            "order_data": order_list,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_weeks_order_group_target(type="Team"):
    result = {}
    order_list = []
    total_target = 0
    total_order_acheived = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    start_of_the_week = frappe.db.get_single_value(
        "System Settings", "first_day_of_the_week"
    )
    weekday_index = list(calendar.day_name).index(start_of_the_week)
    today_date = datetime.now().date()
    today_weekday = today_date.weekday()
    days_difference = (today_weekday - weekday_index) % 7
    start_date = today_date - timedelta(days=days_difference)
    this_weeks_dates = [(start_date + timedelta(days=i)) for i in range(7)]
    filtered_dates = this_weeks_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.get("to_date"),
                                "order_target": order.get("target"),
                                "including_sundays": order.get("included_sundays"),
                                "consider_holiday_list": order.get(
                                    "consider_holiday_list"
                                ),
                            }
                        )
                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_weeks_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_weeks_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_order_group_data = []
            if sales_person_doc.custom_daily_item_group_details:
                for order in sales_person_doc.custom_daily_item_group_details:
                    custom_order_group_data.append(
                        {
                            "from_date": order.get("date"),
                            "to_date": order.get("to_date"),
                            "order_target": order.get("target"),
                            "including_sundays": order.get("included_sundays"),
                            "consider_holiday_list": order.get("consider_holiday_list"),
                        }
                    )
                    if order.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", order.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for order in custom_order_group_data:
                if order["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if order["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if order["from_date"] <= date <= order["to_date"]:
                        total_target += order["order_target"]
            this_weeks_orders = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=["name"],
            )
            orderData = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=[
                    "customer_name",
                    "transaction_date",
                    "custom_sales_person",
                    "total_qty",
                    "rounded_total",
                ],
            )
            order_list.extend(orderData)
            for orderData in this_weeks_orders:
                sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
                if sales_order_record:
                    for orderdata in sales_order_record.get("items"):
                        total_order_acheived += orderdata.get("qty")
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.get("to_date"),
                                "order_target": order.get("target"),
                                "including_sundays": order.get("included_sundays"),
                                "consider_holiday_list": order.get(
                                    "consider_holiday_list"
                                ),
                            }
                        )
                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_weeks_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_weeks_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_order_group_data = []
            if sales_person_doc.custom_daily_item_group_details:
                for order in sales_person_doc.custom_daily_item_group_details:
                    custom_order_group_data.append(
                        {
                            "from_date": order.get("date"),
                            "to_date": order.get("to_date"),
                            "order_target": order.get("target"),
                            "including_sundays": order.get("included_sundays"),
                            "consider_holiday_list": order.get("consider_holiday_list"),
                        }
                    )
                    if order.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", order.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for order in custom_order_group_data:
                if order["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if order["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if order["from_date"] <= date <= order["to_date"]:
                        total_target += order["order_target"]
            this_weeks_orders = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=["name"],
            )
            orderData = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=[
                    "customer_name",
                    "transaction_date",
                    "custom_sales_person",
                    "total_qty",
                    "rounded_total",
                ],
            )
            order_list.extend(orderData)
            for orderData in this_weeks_orders:
                sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
                if sales_order_record:
                    for orderdata in sales_order_record.get("items"):
                        total_order_acheived += orderdata.get("qty")
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "orderAcheived": total_order_acheived,
            "order_data": order_list,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_months_order_group_target(type="Team"):
    result = {}
    order_list = []
    total_target = 0
    total_order_acheived = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    today_date = datetime.now().date()
    start_date = today_date.replace(day=1)
    _, last_day = calendar.monthrange(today_date.year, today_date.month)
    end_date = today_date.replace(day=last_day)
    this_month_dates = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
    ]
    filtered_dates = this_month_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.to_date,
                                "order_target": order.target,
                                "including_sundays": order.included_sundays,
                                "consider_holiday_list": order.consider_holiday_list,
                            }
                        )

                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_months_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_months_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.to_date,
                                "order_target": order.target,
                                "including_sundays": order.included_sundays,
                                "consider_holiday_list": order.consider_holiday_list,
                            }
                        )

                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_months_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_months_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.to_date,
                                "order_target": order.target,
                                "including_sundays": order.included_sundays,
                                "consider_holiday_list": order.consider_holiday_list,
                            }
                        )

                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_months_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_months_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_order_group_data = []
            if sales_person_doc.custom_daily_item_group_details:
                for order in sales_person_doc.custom_daily_item_group_details:
                    custom_order_group_data.append(
                        {
                            "from_date": order.get("date"),
                            "to_date": order.to_date,
                            "order_target": order.target,
                            "including_sundays": order.included_sundays,
                            "consider_holiday_list": order.consider_holiday_list,
                        }
                    )

                    if order.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", order.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for order in custom_order_group_data:
                if order["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if order["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if order["from_date"] <= date <= order["to_date"]:
                        total_target += order["order_target"]
            this_months_orders = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=["name"],
            )
            orderData = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=[
                    "customer_name",
                    "transaction_date",
                    "custom_sales_person",
                    "total_qty",
                    "rounded_total",
                ],
            )
            order_list.extend(orderData)
            for orderData in this_months_orders:
                sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
                if sales_order_record:
                    for orderdata in sales_order_record.get("items"):
                        total_order_acheived += orderdata.get("qty")
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "orderAcheived": total_order_acheived,
            "order_data": order_list,
        }
    )
    return result


@frappe.whitelist(allow_guest=True)
def get_this_years_order_group_target(type="Team"):
    result = {}
    order_list = []
    total_target = 0
    total_order_acheived = 0
    sales_person_records = frappe.get_list("Sales Person", fields=["name"])
    today_date = datetime.now().date()
    start_date = today_date.replace(month=1, day=1)
    _, last_day = calendar.monthrange(today_date.year, 12)
    end_date = today_date.replace(month=12, day=last_day)
    this_year_dates = [
        (start_date + timedelta(days=i))
        for i in range((end_date - start_date).days + 1)
    ]
    filtered_dates = this_year_dates[:]
    if sales_person_name == "Sales Team":
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.to_date,
                                "order_target": order.target,
                                "including_sundays": order.included_sundays,
                                "consider_holiday_list": order.consider_holiday_list,
                            }
                        )
                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_years_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_years_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.to_date,
                                "order_target": order.target,
                                "including_sundays": order.included_sundays,
                                "consider_holiday_list": order.consider_holiday_list,
                            }
                        )
                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_years_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": sales_person_name,
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_years_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
    else:
        if type == "Team":
            for data in sales_person_records:
                sales_person_doc = frappe.get_doc("Sales Person", data["name"])
                holiday_dates = set()
                sunday_dates = set()
                custom_order_group_data = []
                if sales_person_doc.custom_daily_item_group_details:
                    for order in sales_person_doc.custom_daily_item_group_details:
                        custom_order_group_data.append(
                            {
                                "from_date": order.get("date"),
                                "to_date": order.to_date,
                                "order_target": order.target,
                                "including_sundays": order.included_sundays,
                                "consider_holiday_list": order.consider_holiday_list,
                            }
                        )
                        if order.holiday_list:
                            holiday_record = frappe.get_doc(
                                "Holiday List", order.holiday_list
                            )
                            if holiday_record.get("holidays"):
                                for dates in holiday_record.get("holidays"):
                                    if dates.weekly_off != 1:
                                        holiday_dates.add(dates.get("holiday_date"))
                                    elif dates.weekly_off == 1:
                                        sunday_dates.add(dates.get("holiday_date"))
                for order in custom_order_group_data:
                    if order["including_sundays"] != 1:
                        filtered_dates = [
                            date for date in filtered_dates if date.weekday() != 6
                        ]
                    if order["consider_holiday_list"] == 1:
                        filtered_dates = [
                            date for date in filtered_dates if date not in holiday_dates
                        ]
                    for date in filtered_dates:
                        if order["from_date"] <= date <= order["to_date"]:
                            total_target += order["order_target"]
                this_years_orders = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=["name"],
                )
                orderData = frappe.get_list(
                    "Sales Order",
                    filters={
                        "custom_sales_person": data["name"],
                        "transaction_date": [
                            "between",
                            [
                                f"{filtered_dates[0]} 00:00:00",
                                f"{filtered_dates[-1]} 23:59:59",
                            ],
                        ],
                        "docstatus": 1,
                    },
                    fields=[
                        "customer_name",
                        "transaction_date",
                        "custom_sales_person",
                        "total_qty",
                        "rounded_total",
                    ],
                )
                order_list.extend(orderData)
                for orderData in this_years_orders:
                    sales_order_record = frappe.get_doc(
                        "Sales Order", orderData["name"]
                    )
                    if sales_order_record:
                        for orderdata in sales_order_record.get("items"):
                            total_order_acheived += orderdata.get("qty")
        elif type == "Self":
            sales_person_doc = frappe.get_doc("Sales Person", sales_person_name)
            holiday_dates = set()
            sunday_dates = set()
            custom_order_group_data = []
            if sales_person_doc.custom_daily_item_group_details:
                for order in sales_person_doc.custom_daily_item_group_details:
                    custom_order_group_data.append(
                        {
                            "from_date": order.get("date"),
                            "to_date": order.to_date,
                            "order_target": order.target,
                            "including_sundays": order.included_sundays,
                            "consider_holiday_list": order.consider_holiday_list,
                        }
                    )
                    if order.holiday_list:
                        holiday_record = frappe.get_doc(
                            "Holiday List", order.holiday_list
                        )
                        if holiday_record.get("holidays"):
                            for dates in holiday_record.get("holidays"):
                                if dates.weekly_off != 1:
                                    holiday_dates.add(dates.get("holiday_date"))
                                elif dates.weekly_off == 1:
                                    sunday_dates.add(dates.get("holiday_date"))
            for order in custom_order_group_data:
                if order["including_sundays"] != 1:
                    filtered_dates = [
                        date for date in filtered_dates if date.weekday() != 6
                    ]
                if order["consider_holiday_list"] == 1:
                    filtered_dates = [
                        date for date in filtered_dates if date not in holiday_dates
                    ]
                for date in filtered_dates:
                    if order["from_date"] <= date <= order["to_date"]:
                        total_target += order["order_target"]
            this_years_orders = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=["name"],
            )
            orderData = frappe.get_list(
                "Sales Order",
                filters={
                    "custom_sales_person": sales_person_name,
                    "transaction_date": [
                        "between",
                        [
                            f"{filtered_dates[0]} 00:00:00",
                            f"{filtered_dates[-1]} 23:59:59",
                        ],
                    ],
                    "docstatus": 1,
                },
                fields=[
                    "customer_name",
                    "transaction_date",
                    "custom_sales_person",
                    "total_qty",
                    "rounded_total",
                ],
            )
            order_list.extend(orderData)
            for orderData in this_years_orders:
                sales_order_record = frappe.get_doc("Sales Order", orderData["name"])
                if sales_order_record:
                    for orderdata in sales_order_record.get("items"):
                        total_order_acheived += orderdata.get("qty")
    result.update(
        {
            "value": total_target,
            "fieldtype": "Int",
            "orderAcheived": total_order_acheived,
            "order_data": order_list,
        }
    )

    return result