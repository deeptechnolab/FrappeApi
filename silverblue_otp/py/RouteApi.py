import frappe


@frappe.whitelist(allow_guest=True)
def get_all_routedata(isTeam="Self", route_id=None, limit=None, status=None, date=None):
    try:

        def enrich_territory_data(entry):
            """Fetch area and district names from the Territory doctype."""
            if entry.get("area"):
                area_doc = frappe.get_value(
                    "Territory", entry["area"], "territory_name"
                )
                if area_doc:
                    entry["area"] = {"name": entry["area"], "territory_name": area_doc}

            if entry.get("district"):
                district_doc = frappe.get_value(
                    "Territory", entry["district"], "territory_name"
                )
                if district_doc:
                    entry["district"] = {
                        "name": entry["district"],
                        "territory_name": district_doc,
                    }

            return entry

        loggedInSalesPerson = frappe.call(
            "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
            sales_person_id=frappe.session.user,
        ).get("sales_person")

        filters = {}

        if isTeam == "Team":
            # If isTeam is "Team", fetch all routes for the team
            filters["sales_person"] = ["!=", loggedInSalesPerson]
        elif isTeam == "Self":
            # If isTeam is "Self", fetch routes for the current user
            filters["sales_person"] = ["=", loggedInSalesPerson]

        if route_id:
            # Fetch a specific route allocation record
            route_doc = frappe.get_doc("Route Allocation", route_id)
            route_data = enrich_territory_data(route_doc.as_dict())
            return route_data
        else:
            # Prepare filters

            if status:
                filters["status"] = status
            # if sales_person:
            #     filters["sales_person"] = sales_person
            if date:
                filters["date"] = date

            # Fetch route allocations with optional limit and filters
            route_data = frappe.get_list(
                "Route Allocation", filters=filters, fields=["name"], limit=limit,
                order_by="date desc"
            )

            all_route_data = []
            for data in route_data:
                doc = frappe.get_doc("Route Allocation", data["name"])
                enriched_doc = enrich_territory_data(doc.as_dict())
                all_route_data.append(enriched_doc)

            return all_route_data

    except frappe.DoesNotExistError:
        frappe.throw(f"Route Allocation with ID {route_id} does not exist.")
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Route Data Error")
        return {"success": False, "error": str(e)}
    

@frappe.whitelist(allow_guest=True)
def get_all_route_log_data(route_log_id=None, limit=None, date=None , isTeam="Self", route_allocation =None):
    try:
        from datetime import datetime

        def enrich_territory_data(entry):
            if entry.get("area"):
                area_doc = frappe.get_value("Territory", entry["area"], "territory_name")
                if area_doc:
                    entry["area"] = {"name": entry["area"], "territory_name": area_doc}

            if entry.get("district"):
                district_doc = frappe.get_value("Territory", entry["district"], "territory_name")
                if district_doc:
                    entry["district"] = {"name": entry["district"], "territory_name": district_doc}

            return entry

        def append_summary_counts(route_log_doc):
            if not isinstance(route_log_doc, dict):
                route_log_doc = route_log_doc.as_dict()

            route_log_name = route_log_doc["name"]
            route_allocation = route_log_doc.get("route_allocation")
            route_date = route_log_doc.get("date")
            sales_person = route_log_doc.get("sales_person")

            # ----------------------------
            # Handle date conversion
            if isinstance(route_date, str):
                route_date = datetime.strptime(route_date, "%Y-%m-%d").date()
            start_of_day = datetime.combine(route_date, datetime.min.time())
            end_of_day = datetime.combine(route_date, datetime.max.time())
            # ----------------------------

            # --- Revisit Section ---
            revisit_leads = frappe.get_all(
                "Lead List",
                filters={"parent": route_allocation},
                fields=["lead"]
            )
            revisit_lead_ids = [row.lead for row in revisit_leads]

            # Exclude leads already present in route log (new shops)
            new_log_leads = frappe.get_all(
                "Lead List",
                filters={"parent": route_log_name},
                fields=["lead"]
            )
            new_log_lead_ids = [row.lead for row in new_log_leads]
            revisit_lead_ids = [lid for lid in revisit_lead_ids if lid not in new_log_lead_ids]

            # Revisit Total
            revisit_total = len(revisit_lead_ids)

            # Revisit Visited
            revisit_visited = frappe.db.count(
                "Event",
                {
                    "custom_route_log": route_log_name,
                    "status": "Closed",
                    "starts_on": ["between", [start_of_day, end_of_day]],
                    "name": ["in", frappe.get_all(
                        "Event Participants",
                        filters={
                            "reference_doctype": "Lead",
                            "reference_docname": ["in", revisit_lead_ids]
                        },
                        pluck="parent"
                    )]
                },
            )

            # Revisit Not Visited
            revisit_not_visited = frappe.db.count(
                "Event",
                {
                    "custom_route_log": route_log_name,
                    "status": "Open",
                    "starts_on": ["between", [start_of_day, end_of_day]],
                    "name": ["in", frappe.get_all(
                        "Event Participants",
                        filters={
                            "reference_doctype": "Lead",
                            "reference_docname": ["in", revisit_lead_ids]
                        },
                        pluck="parent"
                    )]
                },
            )

            # Revisit Orders
            revisit_order_count, revisit_order_qty, revisit_order_amt = 0, 0, 0
            for lead_id in revisit_lead_ids:
                customer = frappe.db.get_value("Customer", {"lead_name": lead_id}, "name")
                if customer:
                    orders = frappe.get_all(
                        "Sales Order",
                        filters={
                            "customer": customer,
                            "transaction_date": route_date,
                            "docstatus": 1,
                        },
                        fields=["grand_total", "total_qty"],
                    )
                    revisit_order_count += len(orders)
                    for order in orders:
                        revisit_order_amt += order.grand_total or 0
                        revisit_order_qty += order.total_qty or 0

            # --- New Lead Section ---
            new_lead_generated = route_log_doc.get("total_shop", 0)

            # New Customers Generated
            new_customer_generated = 0
            for lead_id in new_log_lead_ids:
                customer = frappe.db.get_value(
                    "Customer",
                    {"lead_name": lead_id, "creation": ["between", [start_of_day, end_of_day]]},
                    "name"
                )
                if customer:
                    new_customer_generated += 1

            # New Shop Orders
            new_shop_order_count, new_shop_order_qty, new_shop_order_amt = 0, 0, 0
            for lead_id in new_log_lead_ids:
                customer = frappe.db.get_value("Customer", {"lead_name": lead_id}, "name")
                if customer:
                    orders = frappe.get_all(
                        "Sales Order",
                        filters={
                            "customer": customer,
                            "transaction_date": route_date,
                            "docstatus": 1,
                        },
                        fields=["grand_total", "total_qty"],
                    )
                    new_shop_order_count += len(orders)
                    for order in orders:
                        new_shop_order_amt += order.grand_total or 0
                        new_shop_order_qty += order.total_qty or 0

            # --- Totals ---
            total_order = revisit_order_count + new_shop_order_count
            total_qty = revisit_order_qty + new_shop_order_qty
            total_amt = revisit_order_amt + new_shop_order_amt

            # Add all summary data
            route_log_doc.update({
                # Revisit
                "revisit_total": revisit_total,
                "revisit_visited": revisit_visited,
                "revisit_not_visited": revisit_not_visited,
                "revisit_order": revisit_order_count,
                "revisit_order_qty": revisit_order_qty,
                "revisit_order_amt": revisit_order_amt,

                # New Lead
                "new_lead_generated": new_lead_generated,
                "new_customer_generated": new_customer_generated,
                "new_shop_order": new_shop_order_count,
                "new_shop_order_qty": new_shop_order_qty,
                "new_shop_order_amt": new_shop_order_amt,

                # Totals
                "total_order": total_order,
                "total_qty": total_qty,
                "total_amt": total_amt,
            })

            return route_log_doc

        # --- Main logic ---
        if route_log_id:
            route_doc = frappe.get_doc("Route Log", route_log_id)
            route_doc_dict = append_summary_counts(route_doc)
            return enrich_territory_data(route_doc_dict)

        loggedInSalesPerson = frappe.call(
            "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
            sales_person_id=frappe.session.user,
        ).get("sales_person")

        filters = {}
        if isTeam == "Team":
            filters["sales_person"] = ["!=", loggedInSalesPerson]
        elif isTeam == "Self":
            filters["sales_person"] = ["=", loggedInSalesPerson]
        if date:
            filters["date"] = date
        
        if route_allocation:
            filters["route_allocation"]= route_allocation

        route_data = frappe.get_list("Route Log", filters=filters, fields=["name"], limit=limit , order_by="date desc")

        all_route_data = []
        for data in route_data:
            doc = frappe.get_doc("Route Log", data["name"])
            summary = append_summary_counts(doc)
            enriched = enrich_territory_data(summary)
            all_route_data.append(enriched)

        return all_route_data

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "get_all_route_log_data failed")
        frappe.throw(f"Error: {str(e)}")



# @frappe.whitelist(allow_guest=True)
# def get_all_route_log_data(route_log_id=None, limit=None, date=None , isTeam="Self"):
#     try:

#         def enrich_territory_data(entry):
#             """Fetch area and district names from the Territory doctype."""
#             if entry.get("area"):
#                 area_doc = frappe.get_value(
#                     "Territory", entry["area"], "territory_name"
#                 )
#                 if area_doc:
#                     entry["area"] = {"name": entry["area"], "territory_name": area_doc}

#             if entry.get("district"):
#                 district_doc = frappe.get_value(
#                     "Territory", entry["district"], "territory_name"
#                 )
#                 if district_doc:
#                     entry["district"] = {
#                         "name": entry["district"],
#                         "territory_name": district_doc,
#                     }

#             return entry

#         def append_summary_counts(route_log_doc):
#             # ✅ Convert to dict if passed as object
#             if not isinstance(route_log_doc, dict):
#                 route_log_doc = route_log_doc.as_dict()

#             route_log_name = route_log_doc["name"]
#             route_allocation = route_log_doc.get("route_allocation")
#             route_date = route_log_doc.get("date")
#             sales_person = route_log_doc.get("sales_person")

#             # ✅ Total Leads under Route Allocation (across all dates)
#             total_leads_allocation = frappe.db.count(
#                 "Lead List", filters={"parent": route_allocation}
#             )

#             # ✅ Leads for current Route Log (specific date)
#             lead_rows = frappe.get_all(
#                 "Lead List", filters={"parent": route_log_name}, fields=["lead"]
#             )
#             lead_ids = [row.lead for row in lead_rows]
#             new_lead_generated = len(lead_ids)

#             from datetime import datetime, timedelta

#             # Ensure route_date is a proper datetime.date object
#             if isinstance(route_date, str):
#                 route_date = datetime.strptime(route_date, "%Y-%m-%d").date()

#             start_of_day = datetime.combine(route_date, datetime.min.time())
#             end_of_day = datetime.combine(route_date, datetime.max.time())

#             visited = frappe.db.count(
#                 "Event",
#                 {
#                     "custom_route_log": route_log_name,
#                     "status": "Closed",
#                     "starts_on": ["between", [start_of_day, end_of_day]],
#                 },
#             )

#             not_visited = frappe.db.count(
#                 "Event",
#                 {
#                     "custom_route_log": route_log_name,
#                     "status": "Open",
#                     "starts_on": ["between", [start_of_day, end_of_day]],
#                 },
# )

#             # ✅ Sales Orders Summary
#             sales_order_count = 0
#             total_amount = 0
#             total_qty = 0.0

#             for lead_id in lead_ids:
#                 customer = frappe.db.get_value(
#                     "Customer", {"lead_name": lead_id}, "name"
#                 )
#                 if customer:
#                     orders = frappe.get_all(
#                         "Sales Order",
#                         filters={
#                             "customer": customer,
#                             "transaction_date": route_date,
#                             "custom_sales_person": sales_person,
#                             "docstatus": 1,
#                         },
#                         fields=["grand_total", "total_qty"],
#                     )
#                     sales_order_count += len(orders)
#                     for order in orders:
#                         total_amount += order.grand_total or 0
#                         total_qty += order.total_qty or 0

#             # ✅ Add summary data to route_log_doc
#             route_log_doc["new_lead_generated"] = new_lead_generated
#             route_log_doc["total_leads"] = total_leads_allocation
#             route_log_doc["visited"] = visited
#             route_log_doc["not_visited"] = not_visited
#             route_log_doc["sales_order_count"] = sales_order_count
#             route_log_doc["sales_order_amount"] = total_amount
#             route_log_doc["total_qty"] = total_qty

#             return route_log_doc

#         # ✅ Single route log mode
#         if route_log_id:
#             route_doc = frappe.get_doc("Route Log", route_log_id)
#             route_doc_dict = append_summary_counts(route_doc)
#             return enrich_territory_data(route_doc_dict)

#         # ✅ Multiple route logs (filtered or limited)
#         loggedInSalesPerson = frappe.call(
#             "silverblue_otp.utils.commonAPIs.logged_in_sales_person_details",
#             sales_person_id=frappe.session.user,
#         ).get("sales_person")

#         filters = {}

#         if isTeam == "Team":
#             # If isTeam is "Team", fetch all routes for the team
#             filters["sales_person"] = ["!=", loggedInSalesPerson]
#         elif isTeam == "Self":
#             # If isTeam is "Self", fetch routes for the current user
#             filters["sales_person"] = ["=", loggedInSalesPerson]
#         if date:
#             filters["date"] = date

#         route_data = frappe.get_list(
#             "Route Log", filters=filters, fields=["name"], limit=limit
#         )

#         all_route_data = []
#         for data in route_data:
#             doc = frappe.get_doc("Route Log", data["name"])
#             summary = append_summary_counts(doc)
#             enriched = enrich_territory_data(summary)
#             all_route_data.append(enriched)

#         return all_route_data

#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "get_all_route_log_data failed")
#         frappe.throw(f"Error: {str(e)}")

@frappe.whitelist(allow_guest=True)
def create_routedata(
    sales_person,
    lead_list=None,
    reference_route=None,
    disabled=None,
    date=None,
    district=None,
    area=None,
    status=None,
    type=None,
    source=None,
    destination=None,
    longitude=None,
    latitude=None,
    to_longitude=None,
    to_latitude=None,
    repetation_days=None,
    day=None,
    repeat_type=None,
    custom_recurrence=None,
    repeat_every=None,
    new_lead_target= None
):

    route_allocation = frappe.new_doc("Route Allocation")
    route_allocation.new_lead_target = new_lead_target
    route_allocation.sales_person = sales_person
    route_allocation.day = day
    route_allocation.date = date
    route_allocation.district = district
    route_allocation.area = area
    route_allocation.status = status
    route_allocation.disabled = disabled
    route_allocation.type = type
    route_allocation.source = source
    route_allocation.destination = destination
    route_allocation.longitude = longitude
    route_allocation.latitude = latitude
    route_allocation.to_longitude = to_longitude
    route_allocation.to_latitude = to_latitude
    route_allocation.reference_route = (reference_route,)
    route_allocation.repetation_days = repetation_days
    route_allocation.repeat_type = repeat_type
    route_allocation.custom_recurrence = custom_recurrence
    route_allocation.repeat_every = repeat_every

    if lead_list:
        for lead in lead_list:
            lead_doc = frappe.new_doc("Lead List")
            lead_doc.lead = lead.get("lead")
            lead_doc.shop = lead.get("shop")
            lead_doc.latitude = lead.get("latitude")
            lead_doc.longitude = lead.get("longitude")

            route_allocation.append("lead_list", lead_doc)

    route_allocation.insert(ignore_permissions=True)
    frappe.db.commit()

    return {"success": True, "route_allocation_name": route_allocation.name}


@frappe.whitelist(allow_guest=True)
def update_routedata(
    route_id,
    day=None,
    sales_person=None,
    lead_list=None,
    date=None,
    disabled=None,
    district=None,
    area=None,
    status=None,
    type=None,
    source=None,
    destination=None,
    longitude=None,
    latitude=None,
    to_longitude=None,
    to_latitude=None,
    repeat_type=None,
    custom_recurrence=None,
    repeat_every=None,
    is_working = None,
    new_lead_target= None
):

    try:
        route_allocation = frappe.get_doc("Route Allocation", route_id)

        if sales_person:
            route_allocation.sales_person = sales_person
        if day:
            route_allocation.day = day
        if date:
            route_allocation.date = date
        if district:
            route_allocation.district = district
        if area:
            route_allocation.area = area
        if status:
            route_allocation.status = status
        if type:
            route_allocation.type = type
        if source:
            route_allocation.source = source
        if destination:
            route_allocation.destination = destination
        if longitude:
            route_allocation.longitude = longitude
        if latitude:
            route_allocation.latitude = latitude
        if to_longitude:
            route_allocation.to_longitude = to_longitude
        if to_latitude:
            route_allocation.to_latitude = to_latitude
        if disabled:
            route_allocation.disabled = disabled
        if repeat_type:
            route_allocation.repeat_type = repeat_type
        if custom_recurrence:
            route_allocation.custom_recurrence = custom_recurrence
        if repeat_every:
            route_allocation.repeat_every = repeat_every
        if is_working:
            route_allocation.is_working = is_working
        if new_lead_target:
            route_allocation.new_lead_target = new_lead_target


        if lead_list:
            route_allocation.lead_list = []
            for lead in frappe.parse_json(lead_list):
                route_allocation.append(
                    "lead_list",
                    {
                        "lead": lead.get("lead"),
                        "shop": lead.get("shop"),
                        "latitude": lead.get("latitude"),
                        "longitude": lead.get("longitude"),
                    },
                )

        route_allocation.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "Route updated successfully",
            "record": route_allocation.as_dict(),
        }
    except frappe.DoesNotExistError:
        frappe.throw(f"Route Allocation with ID  does not exist.")
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Route Data Error")
        return {"status": "Failed", "error": str(e)}


@frappe.whitelist(allow_guest=True)
def update_route_logdata(
    route_log_id,
    day=None,
    sales_person=None,
    lead_list=None,
    date=None,
    disabled=None,
    district=None,
    area=None,
    status=None,
    type=None,
    source=None,
    destination=None,
    longitude=None,
    latitude=None,
    to_longitude=None,
    to_latitude=None,
    repeat_type=None,
    custom_recurrence=None,
    repeat_every=None,
    is_working = None
):

    try:
        route_log = frappe.get_doc("Route Log", route_log_id)

        if sales_person:
            route_log.sales_person = sales_person
        if day:
            route_log.day = day
        if date:
            route_log.date = date
        if district:
            route_log.district = district
        if area:
            route_log.area = area
        if status:
            route_log.status = status
        if type:
            route_log.type = type
        if source:
            route_log.source = source
        if destination:
            route_log.destination = destination
        if longitude:
            route_log.longitude = longitude
        if latitude:
            route_log.latitude = latitude
        if to_longitude:
            route_log.to_longitude = to_longitude
        if to_latitude:
            route_log.to_latitude = to_latitude
        if disabled:
            route_log.disabled = disabled
        if repeat_type:
            route_log.repeat_type = repeat_type
        if custom_recurrence:
            route_log.custom_recurrence = custom_recurrence
        if repeat_every:
            route_log.repeat_every = repeat_every
        if is_working:
            route_log.is_working = is_working

        if lead_list:
            route_log.lead_list = []
            for lead in frappe.parse_json(lead_list):
                route_log.append(
                    "lead_list",
                    {
                        "lead": lead.get("lead"),
                        "shop": lead.get("shop"),
                        "latitude": lead.get("latitude"),
                        "longitude": lead.get("longitude"),
                    },
                )

        route_log.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "Route Log updated successfully",
            "record": route_log.as_dict(),
        }
    except frappe.DoesNotExistError:
        frappe.throw(f"Route Log with ID  does not exist.")
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Update Route Log Data Error")
        return {"status": "Failed", "error": str(e)}

@frappe.whitelist(allow_guest=True)
def delete_routedata(route_id):

    try:
        if not frappe.db.exists("Route Allocation", route_id):
            frappe.throw(f"Route Allocation with ID {route_id} does not exist.")

        frappe.delete_doc("Route Allocation", route_id, ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "Success",
            "message": "Route Allocation deleted successfully.",
        }

    except frappe.DoesNotExistError as e:
        frappe.throw(str(e))
    except frappe.PermissionError:
        frappe.throw("You do not have the necessary permissions to delete this record.")
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Delete Route Data Error")
        return {"status": "Failed", "error": str(e)}


@frappe.whitelist(allow_guest=True)
def repeat_routedata(route_id=None):

    def enrich_area_district_data(entry):
        """Enrich area and district fields with label-value pairs."""
        if entry.get("area"):
            area_doc = frappe.get_value("Territory", entry["area"], "territory_name")
            if area_doc:
                entry["area"] = {"name": entry["area"], "territory_name": area_doc}

        if entry.get("district"):
            district_doc = frappe.get_value(
                "Territory", entry["district"], "territory_name"
            )
            if district_doc:
                entry["district"] = {
                    "name": entry["district"],
                    "territory_name": district_doc,
                }

        return entry

    if not route_id:
        frappe.throw("Please provide a route_id to fetch the data.")

    try:
        route_data = frappe.get_list(
            "Route Allocation",
            filters={"reference_route": route_id},
            fields=["name", "sales_person", "area", "district", "reference_route"],
        )

        if not route_data:
            route_doc = frappe.get_doc("Route Allocation", route_id)
            enriched_route_data = enrich_area_district_data(route_doc.as_dict())
            return enriched_route_data

        route_doc = frappe.get_doc("Route Allocation", route_id)
        child_data_to_exclude = []

        for route in route_data:
            reference_route_doc = frappe.get_doc("Route Allocation", route["name"])
            for lead in reference_route_doc.lead_list:
                child_data_to_exclude.append({"lead": lead.lead, "shop": lead.shop})

        filtered_lead_list = [
            lead
            for lead in route_doc.lead_list
            if {"lead": lead.lead, "shop": lead.shop} not in child_data_to_exclude
        ]

        route_doc.lead_list = filtered_lead_list

        enriched_reference_data = [
            enrich_area_district_data(
                frappe.get_doc("Route Allocation", route["name"]).as_dict()
            )
            for route in route_data
        ]
        enriched_route_data = enrich_area_district_data(route_doc.as_dict())

        return {
            "reference_routes": enriched_reference_data,
            "route_data": enriched_route_data,
        }

    except frappe.DoesNotExistError:
        frappe.throw(f"Route Allocation with ID {route_id} does not exist.")
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Repeat Route Data Error")
        return {"success": False, "error": str(e)}


def get_system_country():
    """Fetches the country from System Settings."""
    try:
        return frappe.db.get_single_value("System Settings", "country")
    except Exception as e:
        frappe.log_error(f"Error fetching country: {str(e)}", "get_system_country")
        return None


@frappe.whitelist(allow_guest=True)
def get_district_data():
    """Fetches all Districts based on the country in System Settings."""
    country = get_system_country()
    if not country:
        return {"error": "Country not found in System Settings."}

    filters = {"custom_territory_type": "Districts", "custom_country": country}

    try:
        data = frappe.get_all(
            "Territory",
            filters=filters,
            fields=["name", "territory_name"],
        )
        return data
    except Exception as e:
        frappe.log_error(f"Error fetching districts: {str(e)}", "get_district_data")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_area_data(district=None):
    """Fetches all Areas under a specific District based on the country in System Settings."""
    country = get_system_country()
    if not country:
        return {"error": "Country not found in System Settings."}

    filters = {"custom_territory_type": "Area", "custom_country": country}

    if district:
        filters["name"] = ["descendants of", district]

    try:
        data = frappe.get_all(
            "Territory",
            filters=filters,
            fields=["name", "territory_name"],
        )
        return data
    except Exception as e:
        frappe.log_error(f"Error fetching areas: {str(e)}", "get_area_data")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_sales_person():
    filters = {}
    try:
        data = frappe.get_list(
            "Sales Person",
            fields=["name"],
        )
        return data
    except Exception as e:
        return {"error": str(e)}
