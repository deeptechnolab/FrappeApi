
import os, re, json, mimetypes

import frappe
from pypika import Order
from pathlib import Path
from werkzeug.wrappers import Response
from werkzeug.utils import secure_filename, send_file
from drive.api.permissions import get_entity_with_permissions
# import mimemapper

from drive.utils.files import (
    get_home_folder,
    get_new_title,
    update_file_size,
    if_folder_exists,
    FileManager,
)
from datetime import date, timedelta
import magic
from datetime import datetime
from drive.api.notifications import notify_mentions
from drive.api.storage import storage_bar_data


@frappe.whitelist()
def search(query, team):
    """
    Full search implementation with Drive File details and permissions.
    """
    text = frappe.db.escape(" ".join(k + "*" for k in query.split()))
    user = frappe.db.escape(frappe.session.user)
    team = frappe.db.escape(team)

    try:
        basic_results = frappe.db.sql(
            f"""
            SELECT `tabDrive File`.name
            FROM `tabDrive File`
            LEFT JOIN `tabUser` ON `tabDrive File`.`owner` = `tabUser`.`name`
            WHERE `tabDrive File`.team = {team}
                AND `tabDrive File`.`is_active` = 1
                AND (`tabDrive File`.`owner` = {user} OR `tabDrive File`.is_private = 0)
                AND `tabDrive File`.`parent_entity` <> ''
                AND MATCH(title) AGAINST ({text} IN BOOLEAN MODE)
            GROUP BY `tabDrive File`.`name`
            """,
            as_dict=True,
        )

        # Now enrich each result with full details
        enriched_results = []
        for row in basic_results:
            try:
                full_data = get_entity_with_permissions(row.name)
                enriched_results.append(full_data)
            except Exception as detail_error:
                frappe.log_error(frappe.get_traceback(), "Search Enrich Error")

        return enriched_results

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Frappe Drive Search Error")
        return {"error": str(e)}


@frappe.whitelist()
def team():
    meeting_team_name = frappe.db.get_value("Drive Team", {"title": "Meeting Management"}, "name")
    return meeting_team_name