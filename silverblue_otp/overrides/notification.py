import frappe, json
from frappe.email.doctype.notification.notification import Notification
from frappe.email.doctype.notification.notification import get_reference_doctype, get_reference_name
from frappe.desk.doctype.notification_log.notification_log import enqueue_create_notification

class CustomNotification(Notification):
	def create_system_notification(self, doc, context):
		subject = self.subject
		if "{" in subject:
			subject = frappe.render_template(self.subject, context)
		attachments = self.get_attachment(doc)
		recipients, cc, bcc = self.get_list_of_recipients(doc, context)
		users = recipients + cc + bcc
		if not users:
			return
		notification_doc = {
			"type": "Alert",
			"document_type": get_reference_doctype(doc),
			"document_name": get_reference_name(doc),
			"subject": subject,
			"custom_send_mobile_noti": self.custom_send_mobile_noti,
			"custom_mobile_module": self.custom_mobile_module,     
			"from_user": doc.modified_by or doc.owner,
			"email_content": frappe.render_template(self.message, context),
			"attached_file": attachments and json.dumps(attachments[0]),
		}
		enqueue_create_notification(users, notification_doc)