import frappe


@frappe.whitelist()
def targetTemplateData(docname, month, year):
    currentMonthsWorkingDays = 0
    itemGroupData = []
    targetTemplateRecord = frappe.get_doc("Target Breakdown", docname)
    currentMonthsWorkingDays += sum(
        months.working_days
        for months in targetTemplateRecord.get("overview", [])
        if months.month == month and int(months.year) == int(year)
    )
    if currentMonthsWorkingDays > 0:
        [
            itemGroupData.append(
                {
                    "itemGroup": itemGroups.get("item_group"),
                    "target": round(
                        itemGroups.get("target_per_month") / currentMonthsWorkingDays
                    ),
                }
            )
            for itemGroups in targetTemplateRecord.get("itemgroups")
        ]
    return itemGroupData

@frappe.whitelist(allow_guest=True)
def locationParams():
    return {
        "radius": frappe.db.get_single_value(
            "Target Settings", "fetch_location_in_minutes"
        ),
        "minutes": frappe.db.get_single_value(
            "Target Settings", "distance_circumference"
        ),
    }

# @frappe.whitelist(allow_guest=True)
# def 