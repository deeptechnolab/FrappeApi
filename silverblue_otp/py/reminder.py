import frappe, json
from datetime import datetime, timedelta


@frappe.whitelist()
def createReminder(
    doctype,
    docname,
    type,
    users,
    remindFromTime,
    remindToTime,
    remindMeIn,
    reminderFromDate,
    reminderToDate,
    atWhatTime,
    description,
):
    users = json.loads(users)
    fieldsMapping = {
        "Every Fifteen Mins": 15,
        "Every Thirty Mins": 30,
        "Every Sixty Mins": 60,
    }
    remindFromTime = datetime.strptime(remindFromTime, "%Y-%m-%d %H:%M:%S")
    remindToTime = datetime.strptime(remindToTime, "%Y-%m-%d %H:%M:%S")
    reminder_times = []
    if type != "Custom" and type != "Daily":
        interval_minutes = fieldsMapping.get(type, 15)
        current_time = remindFromTime
        while current_time <= remindToTime:
            reminder_times.append(current_time)
            current_time += timedelta(minutes=interval_minutes)
    elif type == "Custom":
        interval_minutes = int(remindMeIn)
        current_time = remindFromTime
        while current_time <= remindToTime:
            reminder_times.append(current_time)
            current_time += timedelta(minutes=interval_minutes)
    elif type == "Daily":
        reminderFromDate = datetime.strptime(reminderFromDate, "%Y-%m-%d")
        reminderToDate = datetime.strptime(reminderToDate, "%Y-%m-%d")
        atWhatTime = datetime.strptime(atWhatTime, "%H:%M:%S")
        current_time = datetime(
            reminderFromDate.year,
            reminderFromDate.month,
            reminderFromDate.day,
            atWhatTime.hour,
            atWhatTime.minute,
            atWhatTime.second,
        )
        while current_time <= reminderToDate:
            reminder_times.append(current_time)
            current_time += timedelta(days=1)
        if current_time - timedelta(days=1) != reminderToDate:
            reminder_times.append(
                datetime(
                    reminderToDate.year,
                    reminderToDate.month,
                    reminderToDate.day,
                    atWhatTime.hour,
                    atWhatTime.minute,
                    atWhatTime.second,
                )
            )
    for user in users:
        for timestamp in reminder_times:
            reminder = frappe.new_doc("Reminder")
            reminder.update(
                {
                    "reminder_docname": docname,
                    "reminder_doctype": doctype,
                    "user": user,
                    "remind_at": timestamp,
                    "description": description,
                }
            )
            reminder.insert()
    return "Reminders created successfully"
