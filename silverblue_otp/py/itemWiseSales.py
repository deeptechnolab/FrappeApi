import frappe
from frappe.desk.query_report import run

@frappe.whitelist(allow_guest=True)
def getItemChartData(fromDate, toDate):
    result = []
    chartLabels = run(report_name="Item-wise Sales History", filters= {"company":frappe.defaults.get_user_default('Company'),"from_date":fromDate,"to_date":toDate}).get("chart").get("data").get("labels")
    chartData = run(report_name="Item-wise Sales History", filters= {"company":frappe.defaults.get_user_default('Company'),"from_date":fromDate,"to_date":toDate}).get("chart").get("data").get("datasets")
    result.append(chartLabels)
    result.append(chartData)
    return result
