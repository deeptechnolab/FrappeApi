import frappe
from frappe.query_builder import Order
from datetime import date
import datetime
from raven.utils import track_channel_visit
from frappe import _
from silverblue_otp.utils.commonAPIs import logged_in_user_details


# raven members with last message
@frappe.whitelist(allow_guest=True)
def raven_members(hide_archived=False, channel_id=None):
    try:
        channel = frappe.qb.DocType("Raven Channel")
        channel_member = frappe.qb.DocType("Raven Channel Member")

        query = (
            frappe.qb.from_(channel)
            .select(
                channel.name,
                channel.channel_name,
                channel.type,
                channel.channel_description,
                channel.is_archived,
                channel.is_direct_message,
                channel.is_self_message,
                channel.creation,
                channel.owner,
                channel.last_message_timestamp,
                channel.last_message_details,
            )
            .distinct()
            .left_join(channel_member)
            .on(channel.name == channel_member.channel_id)
            .where(
                (channel.type != "Private")
                | (channel_member.user_id == frappe.session.user)
            )
            .where(channel.is_thread == 0)
        )

        filters = []
        if hide_archived:
            filters.append(channel.is_archived == 0)
        if channel_id:
            filters.append(channel.name == channel_id)
        if filters:
            query = query.where(*filters)

        query = query.orderby(channel.last_message_timestamp, order=Order.desc)
        channels = query.run(as_dict=True)

        members = []

        for channel in channels:
            channel_id = channel.get("name")

            members_query = frappe.get_all(
                "Raven Channel Member",
                filters={"channel_id": channel_id},
                fields=[
                    "name",
                    "user_id",
                    "channel_id",
                    "is_admin",
                    "last_visit",
                    "is_synced",
                    "allow_notifications",
                ],
            )

            raven_message_link = frappe.get_value(
                "Raven Message",
                {"channel_id": channel_id},
                ["link_doctype", "link_document"],
            )

            for member in members_query:
                employee_name = "N/A"
                employee_id = "N/A"

                if "@" in member["user_id"]:
                    employee_data = frappe.get_value(
                        "Employee",
                        {"user_id": member["user_id"]},
                        ["employee_name", "name"],
                    )
                    if employee_data:
                        employee_name, employee_id = employee_data

                member["employee_name"] = employee_name
                member["employee_id"] = employee_id
                member["channel_info"] = channel
                member["created_task"] = raven_message_link

                members.append(member)

        return members

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Raven Members Fetch Error")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def raven_message(limit=None, channel_id=None):
    try:
        filters = {}

        if channel_id:
            filters["channel_id"] = channel_id

        channels = frappe.get_list(
            "Raven Message",
            fields=["*"],
            filters=filters,
            limit_page_length=int(limit) if limit else None,
        )
        enriched_channels = []
        for channel in channels:
            if channel.get("link_document"):
                try:
                    task = frappe.get_doc("Task", channel["link_document"])
                    channel["task"] = task
                except frappe.DoesNotExistError:
                    frappe.log_error(
                        f"Task not found for Raven Message: {channel['name']}",
                        "Raven Message Task Fetch Error",
                    )
                except Exception as task_error:
                    frappe.log_error(
                        frappe.get_traceback(),
                        f"Error fetching Task details for Raven Message: {channel['name']}",
                    )

            enriched_channels.append(channel)

        return enriched_channels

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Raven Channels Fetch Error")
        return {"error": str(e)}


# for get all list of users
# @frappe.whitelist(allow_guest=True)
# def get_raven_users_list(limit=None, status=None):

#     try:
#         filters = {}

#         channels = frappe.get_all(
#             "Raven User",
#             fields=["*"],
#             filters=filters,
#             limit_page_length=int(limit) if limit else None,
#         )

#         return channels
#     except Exception as e:
#         frappe.log_error(frappe.get_traceback(), "Raven Channels Fetch Error")
#         return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_raven_users_list(limit=None, status=None):
    try:
        filters = {}
        channel_data = get_channels()

        logged_in_user = frappe.session.user
        filters["name"] = ["!=", logged_in_user]

        # Get users data
        users = frappe.get_all(
            "Raven User",
            fields=["*"],
            filters=filters,
            limit_page_length=int(limit) if limit else None,
        )
        user_names = [user["name"] for user in users]
        channels = frappe.get_all(
            "Raven Channel",
            fields=["*"],
            filters={"owner": ["in", user_names], "default_channel_id": 1},
        )
        combined_data = []
        for user in users:
            matched_channels = [
                channel for channel in channels if channel["owner"] == user["name"]
            ]
            user["channels"] = matched_channels
            combined_data.append(user)

        return combined_data
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Raven Channels Fetch Error")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def get_raven_channels(limit=None, status=None):

    try:
        filters = {}

        channels = frappe.get_all(
            "Raven Channel",
            fields=["*"],
            filters=filters,
            limit_page_length=int(limit) if limit else None,
        )

        return channels
    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Raven Channels Fetch Error")
        return {"error": str(e)}


@frappe.whitelist(allow_guest=True)
def send_message(
    channel_id,
    text,
    is_reply=False,
    linked_message=None,
    json_content=None,
    department=None,
):
    clean_text = text
    if clean_text:
        if is_reply:
            doc = frappe.get_doc(
                {
                    "doctype": "Raven Message",
                    "channel_id": channel_id,
                    "text": clean_text,
                    "message_type": "Text",
                    "is_reply": is_reply,
                    "linked_message": linked_message,
                    "json": json_content,
                }
            )
        else:
            doc = frappe.get_doc(
                {
                    "doctype": "Raven Message",
                    "channel_id": channel_id,
                    "text": clean_text,
                    "message_type": "Text",
                    "json": json_content,
                }
            )
        channelMembers = [
            members.get("user_id")
            for members in frappe.get_list(
                "Raven Channel Member", filters={"channel_id": channel_id}, fields=["*"]
            )
            if frappe.session.user != members.get("user_id")
        ]
        doc.insert()
        task_doc = frappe.get_doc("Raven Message Action", {"is_defult_task_action": 1})
        action_id = task_doc.name
        create_task_result = create_task_from_message(
            action_id,
            doc.name,
            logged_in_user_details(channelMembers[0]).get("employee"),
            clean_text,
            department,
        )
        return {
            "message": "Message sent, Task created, and action executed",
            "message_id": doc.name,
            "employee_id": channelMembers[0],
            "action_result": create_task_result,
            "peer_user_id": channelMembers[0],
        }


@frappe.whitelist(allow_guest=True)
def create_task_from_message(
    action_id, message_id, employee_id, clean_text, department
):
    """
    Create a Task dynamically from a Raven Message.
    """
    message = frappe.get_doc("Raven Message", message_id)
    exp_start_date = date.today()
    type = ("Special",)
    values = {
        "subject": f"Task for Message: {message_id}",
        "description": message.text,
        "status": "Open",
        "custom_employee": employee_id,
        "subject": clean_text,
        "exp_start_date": exp_start_date,
        "department": department,
        "is_group": 1,
        "type": "Special",
    }

    result = execute_action(
        action_name=action_id,
        message_id=message_id,
        values=values,
    )
    return result


def execute_action(action_name: str, message_id: str, values: dict):
    """
    Execute a message action
    """

    frappe.has_permission(
        doctype="Raven Message", doc=message_id, ptype="read", throw=True
    )
    action = frappe.get_doc("Raven Message Action", action_name)
    message = frappe.get_doc("Raven Message", message_id)

    if action.action == "Create Document":
        doc = frappe.get_doc({"doctype": action.document_type, **values})

        doc.insert()
        frappe.db.commit()

        if not message.link_doctype and not message.link_document:
            message.flags.editing_metadata = True
            message.link_doctype = doc.doctype
            message.link_document = doc.name
            message.save(ignore_permissions=True)

        return {
            "message": "Document created successfully",
            "document": doc.name,
            "doctype": doc.doctype,
        }

    if action.action == "Custom Function":
        function_name = frappe.get_attr(action.custom_function_path)

        if function_name:
            return function_name(**values)
        else:
            frappe.throw(("Function {0} not found").format(action.custom_function_path))


@frappe.whitelist(allow_guest=True)
def get_channels(hide_archived=False):
    channels = get_channel_list(hide_archived)
    for channel in channels:
        peer_user_id = get_peer_user_id(
            channel.get("name"),
            channel.get("is_direct_message"),
            channel.get("is_self_message"),
        )
        channel["peer_user_id"] = peer_user_id
        if peer_user_id:
            user_full_name = frappe.get_cached_value("User", peer_user_id, "full_name")
            channel["full_name"] = user_full_name
    return channels


def get_peer_user_id(channel_id, is_direct_message, is_self_message=False):
    """
    For a given channel, fetches the user id of the peer
    """
    if is_direct_message == 0:
        return None
    if is_self_message:
        return frappe.session.user
    return frappe.db.get_value(
        "Raven Channel Member",
        {"channel_id": channel_id, "user_id": ["!=", frappe.session.user]},
        "user_id",
    )


def get_channel_list(hide_archived=False):
    channel = frappe.qb.DocType("Raven Channel")
    channel_member = frappe.qb.DocType("Raven Channel Member")

    query = (
        frappe.qb.from_(channel)
        .select(
            channel.name,
            channel.channel_name,
            channel.type,
            channel.channel_description,
            channel.is_archived,
            channel.is_direct_message,
            channel.is_self_message,
            channel.creation,
            channel.owner,
            channel.last_message_timestamp,
            channel.last_message_details,
            channel.default_channel_id,
        )
        .distinct()
        .left_join(channel_member)
        .on(channel.name == channel_member.channel_id)
        .where(channel.is_thread == 0)
        .where(channel.is_self_message != 1)
        .where(channel.is_direct_message == 1)
        .where(channel_member.user_id == frappe.session.user)
    )

    if hide_archived:
        query = query.where(channel.is_archived == 0)

    query = query.orderby(channel.last_message_timestamp, order=Order.desc)

    return query.run(as_dict=True)


@frappe.whitelist(allow_guest=True)
def get_department():
    employee_list = frappe.get_all("Employee", fields=["department"])

    department_list = [
        employee.get("department")
        for employee in employee_list
        if employee.get("department")
    ]

    departments = list(set(department_list))

    return departments


@frappe.whitelist(allow_guest=True)
def get_default_channels(hide_archived=False):
    channels = get_owner_channels(hide_archived)
    for channel in channels:
        peer_user_id = get_peer_user_id(
            channel.get("name"),
            channel.get("is_direct_message"),
            channel.get("is_self_message"),
        )
        channel["peer_user_id"] = peer_user_id
        if peer_user_id:
            user_full_name = frappe.get_cached_value("User", peer_user_id, "full_name")
            channel["full_name"] = user_full_name
    return channels


def get_peer_user_id(channel_id, is_direct_message, is_self_message=False):
    """
    For a given channel, fetches the user id of the peer
    """
    if is_direct_message == 0:
        return None
    if is_self_message:
        return frappe.session.user
    return frappe.db.get_value(
        "Raven Channel Member",
        {"channel_id": channel_id, "user_id": ["!=", frappe.session.user]},
        "user_id",
    )


def get_owner_channels(hide_archived=False):

    channel = frappe.qb.DocType("Raven Channel")
    channel_member = frappe.qb.DocType("Raven Channel Member")

    query = (
        frappe.qb.from_(channel)
        .select(
            channel.name,
            channel.channel_name,
            channel.type,
            channel.channel_description,
            channel.is_archived,
            channel.is_direct_message,
            channel.is_self_message,
            channel.creation,
            channel.owner,
            channel.last_message_timestamp,
            channel.last_message_details,
            channel.default_channel_id,
        )
        .distinct()
        .left_join(channel_member)
        .on(channel.name == channel_member.channel_id)
        .where(channel.is_thread == 0)
        .where((channel.owner == frappe.session.user))
    )

    if hide_archived:
        query = query.where(channel.is_archived == 0)

    query = query.orderby(channel.last_message_timestamp, order=Order.desc)

    return query.run(as_dict=True)


# #update channels
# @frappe.whitelist(allow_guest=True)
# def update_channel(channel_id, channel_name=None, default_channel_id=None, is_archived=None):
#     channel = frappe.get_doc("Raven Channel", channel_id)
#     if channel_name:
#         channel.channel_name = channel_name
#     if default_channel_id:
#         channel.default_channel_id = default_channel_id


#     channel.save(ignore_permissions=True)

#     return {"message": "Channel updated successfully", "channel_id": channel_id}


# @frappe.whitelist(allow_guest=True)
# def update_channel(
#     channel_id, channel_name=None, default_channel_id=None, is_archived=None
# ):
#     channel = frappe.get_doc("Raven Channel", channel_id)

#     if channel_name:
#         channel.channel_name = channel_name
#     if default_channel_id is not None:
#         owner_channels = frappe.get_all(
#             "Raven Channel",
#             filters={"owner": channel.owner},
#             fields=["name", "default_channel_id"],
#         )

#         if int(default_channel_id) == 1:
#             for ch in owner_channels:
#                 if ch["name"] != channel_id and ch["default_channel_id"]:
#                     other_channel = frappe.get_doc("Raven Channel", ch["name"])
#                     other_channel.default_channel_id = 0
#                     other_channel.save(ignore_permissions=True)

#         channel.default_channel_id = default_channel_id

#     if is_archived is not None:
#         channel.is_archived = is_archived

#     channel.save(ignore_permissions=True)

#     owner_channels = frappe.get_all(
#         "Raven Channel",
#         filters={"owner": channel.owner},
#         fields=[
#             "name",
#             "channel_name",
#             "type",
#             "channel_description",
#             "is_archived",
#             "default_channel_id",
#             "last_message_timestamp",
#             "last_message_details",
#         ],
#         order_by="creation desc",
#     )

#     return {"message": owner_channels}


@frappe.whitelist(allow_guest=True)
def update_channel(
    channel_id, channel_name=None, default_channel_id=None, is_archived=None
):
    filtered_channels = [
        channels
        for channels in get_channel_list(hide_archived=False)
        if channels["name"] != channel_id
    ]
    frappe.db.sql(
        """
        UPDATE `tabRaven Channel`
        SET default_channel_id = 0
    """
    )
    frappe.db.sql(
        """
        UPDATE `tabRaven Channel`
        SET default_channel_id = 1
        WHERE name = %s
    """,
        channel_id,
    )
    if channel_name:
        frappe.db.sql(
            """
            UPDATE `tabRaven Channel`
            SET channel_name = %s
            WHERE name = %s
        """,
            (channel_name, channel_id),
        )
    frappe.db.commit()
    return {
        "message": "Channel updated successfully",
        "channel_id": channel_id,
    }


# for get a old message from raven
@frappe.whitelist(allow_guest=True)
def get_messages(channel_id: str, limit: int = None, base_message: str | None = None):
    """
    API to get list of messages for a channel, ordered by creation date (newest first)
    """
    if not frappe.has_permission(doctype="Raven Channel", doc=channel_id, ptype="read"):
        frappe.throw(
            _("You do not have permission to access this channel"),
            frappe.PermissionError,
        )

    if base_message:
        return get_messages_around_base(channel_id, base_message)

    message = frappe.qb.DocType("Raven Message")

    messages = (
        frappe.qb.from_(message)
        .select(
            message.name,
            message.owner,
            message.creation,
            message.modified,
            message.text,
            message.file,
            message.message_type,
            message.message_reactions,
            message.is_reply,
            message.linked_message,
            message._liked_by,
            message.channel_id,
            message.thumbnail_width,
            message.thumbnail_height,
            message.file_thumbnail,
            message.link_doctype,
            message.link_document,
            message.replied_message_details,
            message.content,
            message.is_edited,
            message.is_forwarded,
            message.poll_id,
            message.is_bot_message,
            message.bot,
            message.hide_link_preview,
            message.is_thread,
        )
        .where(message.channel_id == channel_id)
        .orderby(message.creation, order=Order.desc)
        .orderby(message.name, order=Order.desc)
        .limit(limit)
        .run(as_dict=True)
    )

    # Enrich messages with task details
    enriched_messages = []
    for msg in messages:
        if msg.get("link_document"):
            try:
                task = frappe.get_doc("Task", msg["link_document"])
                msg["task"] = task
            except frappe.DoesNotExistError:
                frappe.log_error(
                    f"Task not found for Raven Message: {msg['name']}",
                    "Raven Message Task Fetch Error",
                )
            except Exception as task_error:
                frappe.log_error(
                    frappe.get_traceback(),
                    f"Error fetching Task details for Raven Message: {msg['name']}",
                )
        enriched_messages.append(msg)

    has_old_messages = False

    # Check if older messages are available
    if len(messages) == limit:
        # Check if there are more messages available
        older_message = frappe.db.get_all(
            "Raven Message",
            pluck="name",
            filters={
                "channel_id": channel_id,
                "creation": ("<", messages[-1].creation),
            },
            order_by="creation desc, name desc",
            limit=1,
        )

        if len(older_message) > 0:
            has_old_messages = True

    track_channel_visit(channel_id=channel_id, commit=True)
    return {
        "messages": enriched_messages,
        "has_old_messages": has_old_messages,
        "has_new_messages": False,
    }


def get_messages_around_base(channel_id: str, base_message: str):
    """
    Get 10 messages before base message and 10 messages after
    """
    from_timestamp = frappe.get_cached_value("Raven Message", base_message, "creation")

    older_messages = fetch_older_messages(channel_id, base_message, from_timestamp, 10)
    newer_messages = fetch_newer_messages(
        channel_id, base_message, from_timestamp, 10, include_from_message=True
    )

    combined_messages = newer_messages.get("messages", []) + older_messages.get(
        "messages", []
    )

    return {
        **older_messages,
        **newer_messages,
        "messages": combined_messages,
        "from_timestamp": from_timestamp,
    }


def fetch_older_messages(
    channel_id: str,
    from_message: str,
    from_timestamp: datetime.datetime,
    limit: int = 20,
):
    message = frappe.qb.DocType("Raven Message")
    messages = (
        frappe.qb.from_(message)
        .select(
            message.name,
            message.owner,
            message.creation,
            message.modified,
            message.text,
            message.file,
            message.message_type,
            message.message_reactions,
            message.is_reply,
            message.linked_message,
            message._liked_by,
            message.channel_id,
            message.thumbnail_width,
            message.thumbnail_height,
            message.file_thumbnail,
            message.link_doctype,
            message.link_document,
            message.replied_message_details,
            message.content,
            message.is_edited,
            message.is_forwarded,
            message.poll_id,
            message.is_bot_message,
            message.bot,
            message.hide_link_preview,
            message.is_thread,
        )
        .where(message.channel_id == channel_id)
        .where(
            (message.creation < from_timestamp)
            | ((message.creation == from_timestamp) & (message.name < from_message))
        )
        .orderby(message.creation, order=Order.desc)
        .orderby(message.name, order=Order.desc)
        .limit(limit)
        .run(as_dict=True)
    )

    has_old_messages = False

    # Check if older messages are available
    if len(messages) == limit:
        # Check if there are more messages available
        older_message = frappe.db.get_all(
            "Raven Message",
            pluck="name",
            filters={
                "channel_id": channel_id,
                "creation": ("<=", messages[-1].creation),
                "name": ["!=", messages[-1].name],
            },
            order_by="creation desc, name desc",
            limit=1,
        )

        if len(older_message) > 0:
            has_old_messages = True

    return {"messages": messages, "has_old_messages": has_old_messages}


def fetch_newer_messages(
    channel_id: str,
    from_message: str,
    from_timestamp: datetime.datetime,
    limit: int = 20,
    include_from_message: bool = False,
):

    message = frappe.qb.DocType("Raven Message")

    if include_from_message:
        condition = (message.creation > from_timestamp) | (
            (message.creation == from_timestamp) & (message.name >= from_message)
        )

    else:
        condition = (message.creation > from_timestamp) | (
            (message.creation == from_timestamp) & (message.name > from_message)
        )

    messages = (
        frappe.qb.from_(message)
        .select(
            message.name,
            message.owner,
            message.creation,
            message.modified,
            message.text,
            message.file,
            message.message_type,
            message.message_reactions,
            message.is_reply,
            message.linked_message,
            message._liked_by,
            message.channel_id,
            message.thumbnail_width,
            message.thumbnail_height,
            message.file_thumbnail,
            message.link_doctype,
            message.link_document,
            message.replied_message_details,
            message.content,
            message.is_edited,
            message.is_forwarded,
            message.poll_id,
            message.is_bot_message,
            message.bot,
            message.hide_link_preview,
            message.is_thread,
        )
        .where(message.channel_id == channel_id)
        .where(condition)
        .orderby(message.creation, order=Order.asc)
        .orderby(message.name, order=Order.asc)
        .limit(limit)
        .run(as_dict=True)
    )

    has_new_messages = False

    # Check if newer messages are available
    if len(messages) == limit:
        # Check if there are more messages available
        newer_message = frappe.db.get_all(
            "Raven Message",
            pluck="name",
            filters={
                "channel_id": channel_id,
                "creation": (">=", messages[-1].creation),
                "name": ["!=", messages[-1].name],
            },
            order_by="creation asc, name asc",
            limit=1,
        )

        if len(newer_message) > 0:
            has_new_messages = True

    # The messages are in ascending order, so reverse them
    messages.reverse()
    return {"messages": messages, "has_new_messages": has_new_messages}
