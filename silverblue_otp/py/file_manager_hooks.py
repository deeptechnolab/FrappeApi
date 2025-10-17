import frappe

def update_attached_document(file_doc, method):
    if file_doc.attached_to_doctype and file_doc.attached_to_name and file_doc.file_url:
        try:
            attached_doc = frappe.get_doc(file_doc.attached_to_doctype, file_doc.attached_to_name)

            if hasattr(attached_doc, file_doc.attached_to_field):
                setattr(attached_doc, file_doc.attached_to_field, file_doc.file_url)
                attached_doc.attached_to_field = ""

                attached_doc.save()
                frappe.db.commit()  
        except Exception as e:
            frappe.log_error(f"Error updating attached document: {str(e)}", "File URL Update")
            pass
# def update_attached_document(file_doc, method):
#     """
#     Update the attached document's fields with file URLs for multiple images.
#     """
#     if file_doc.attached_to_doctype and file_doc.attached_to_name and file_doc.file_url:
#         try:
#             attached_doc = frappe.get_doc(file_doc.attached_to_doctype, file_doc.attached_to_name)
            
#             # Ensure the attached field is a dictionary or a list of fields to update
#             field_mappings = getattr(attached_doc, "image_field_mappings", None)
            
#             if field_mappings and isinstance(field_mappings, dict):
#                 for field_name, file_url in field_mappings.items():
#                     print("\n\n\n\n","file_url",file_url,field_name)
#                     if hasattr(attached_doc, field_name):
#                         setattr(attached_doc, field_name, file_url)
                
#                 attached_doc.save()
#                 frappe.db.commit()
#             else:
#                 # Handle single field update for backward compatibility
#                 if hasattr(attached_doc, file_doc.attached_to_field):
#                     setattr(attached_doc, file_doc.attached_to_field, file_doc.file_url)
#                     attached_doc.save()
#                     frappe.db.commit()
#         except Exception as e:
#             frappe.log_error(f"Error updating attached document: {str(e)}", "File URL Update")
