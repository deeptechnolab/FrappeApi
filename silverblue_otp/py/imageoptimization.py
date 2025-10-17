import frappe, os, io
import os
from PIL import Image
from pathlib import Path
from werkzeug.utils import secure_filename
from silverblue_otp.py.imageUpload import upload_file_to_bucket
from drive.api.files import create_folder , create_link

# To Upload Files to S3 
@frappe.whitelist(allow_guest=True)
def upload_file(LeadRecordName, ImageType):
    ImageFieldNames = {
        "ShopOwner": "custom_owner_photo",
        "ShopOutside": "custom_shop_outside_photo",
        "ShopInside": "custom_shop_inside_photo",
    }
    if ImageType not in ImageFieldNames:
        return {"status": "error", "message": "Invalid Image Type"}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded"}
    try:
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        filename = upload_response.get("filename")
        if file_url:
            frappe.enqueue(
                "silverblue_otp.py.imageoptimization.create_file_record",
                file_name=filename,
                file_url=file_url,
                attached_to_doctype="Lead",
                attached_to_name=LeadRecordName,
                attached_to_field=ImageFieldNames[ImageType],
            )
            return {"status": "success", "file_url": file_url}
        return {"status": "error", "message": "File upload failed"}
    except Exception as error:
        return {"status": "error", "message": f"Image processing failed: {str(error)}"}

# To make a record in File doctype
def create_file_record(file_name, file_url, attached_to_doctype, attached_to_name, attached_to_field=None):
    new_file = frappe.get_doc({
        "doctype": "File",
        "file_name": file_name,
        "file_url": file_url,
        "attached_to_doctype": attached_to_doctype,
        "attached_to_name": attached_to_name,
        "attached_to_field": attached_to_field,
    })
    new_file.insert(ignore_permissions=True)
    frappe.db.commit()
    return new_file

# Lead KYC Attachments
@frappe.whitelist(allow_guest=True)
def leadKYCAttachments(LeadRecordName, KYCDocument):
    if not LeadRecordName or not KYCDocument:
        return {"status": "error", "message": "Missing required parameters."}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded."}
    try:
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        frappe.enqueue(
            "silverblue_otp.py.imageoptimization.leadKYCRow",
            leadRecord=LeadRecordName,
            KYCDocument=KYCDocument,
            fileURL=file_url,
        )
        return {
            "status": "success",
            "message": "File uploaded and processed successfully.",
        }
    except Exception as e:
        frappe.log_error(message=str(e), title="Lead KYC Attachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}

@frappe.whitelist(allow_guest=True)
def KYCAttachments(KYCRecordName, KYCDocument,DocumentValue):
    if not KYCRecordName or not KYCDocument:
        return {"status": "error", "message": "Missing required parameters."}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded."}
    try:
        print("\n\n\n\n\n\n\n\n",KYCDocument)
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        frappe.enqueue(
            "silverblue_otp.py.imageoptimization.kycVerification",
            kycRecord=KYCRecordName,
            KYCDocument=KYCDocument,
            DocumentValue=DocumentValue,
            fileURL=file_url,
        )
        return {
            "status": "success",
            "message": "File uploaded and processed successfully.",
        }
    except Exception as e:
        frappe.log_error(message=str(e), title="Lead KYC Attachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}


# Function to process and resize the image (no changes needed here)
def process_image(input_path, output_path, max_width=600):
    try:
        image = Image.open(input_path)
        width, height = image.size
        aspect_ratio = width / height
        new_height = max_width / aspect_ratio
        image = image.resize((max_width, round(new_height)))
        image.save(output_path, optimize=True)
    except Exception as e:
        raise Exception(f"Image processing failed: {str(e)}")

# Function to attach KYC Documents in Lead 
def leadKYCRow(leadRecord, KYCDocument, fileURL):
    try:
        leadData = frappe.get_doc("Lead", leadRecord)
        for data in leadData.get("custom_document_checklist", []):
            if data.document_name == KYCDocument:
                data.upload_document = fileURL
        leadData.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        raise Exception(f"Failed to update Lead KYC Row: {str(e)}")

# Optimized Expense Claim Attachments
@frappe.whitelist(allow_guest=True)
def expenseClaimAttachments(expenseDocname):
    if not expenseDocname:
        return {"status": "error", "message": "Missing required parameters."}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded."}
    try:
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        filename = upload_response.get("filename")
        frappe.enqueue(
            "silverblue_otp.py.imageoptimization.create_file_record",
            file_name=filename,
            file_url=file_url,
            attached_to_doctype="Expense Claim",
            attached_to_name=expenseDocname,
            attached_to_field=None,
        )
        return {
            "status": "success",
            "message": f"File uploaded and processed successfully.",
        }
    except Exception as file_error:
        return {"status": "error", "message": f"Failed to save file: {str(file_error)}"}

# Optimized Employee Check-in Attachments
@frappe.whitelist(allow_guest=True)
def employeeCheckinAttachments(checkInRecord):
    if not checkInRecord:
        return {"status": "error", "message": "Missing required parameters."}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded."}
    try:
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        filename = upload_response.get("filename")
        if not file_url or not filename:
            return {"status": "error", "message": "File upload failed or returned empty data."}
        # Directly create File record instead of enqueue
        file_doc = frappe.get_doc({
            "doctype": "File",
            "file_url": file_url,
            "file_name": filename,
            "attached_to_doctype": "Employee Checkin",
            "attached_to_name": checkInRecord,
            "attached_to_field": None,
        })
        file_doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return {
            "status": "success",
            "message": "File uploaded and attached successfully."
        }
    except Exception as file_error:
        frappe.log_error(frappe.get_traceback(), "employeeCheckinAttachments failed")
        return {"status": "error", "message": f"Failed to save file: {str(file_error)}"}




@frappe.whitelist(allow_guest=True)
def revisitAttachments(eventRecord):
    if not eventRecord:
        return {"status": "error", "message": "Missing required parameters."}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded."}
    try:
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        filename = upload_response.get("filename")
        frappe.enqueue(
            "silverblue_otp.py.imageoptimization.create_file_record",
            file_name=filename,
            file_url=file_url,
            attached_to_doctype="Event",
            attached_to_name=eventRecord,
            attached_to_field=None,
        )
        return {
            "status": "success",
            "message": f"File uploaded and processed successfully."
        }
    except Exception as file_error:
        return {"status": "error", "message": f"Failed to save file: {str(file_error)}"}



@frappe.whitelist(allow_guest=True)
def meetingAttachment(meetingId, file_url=None):
    if not meetingId:
        return {"status": "error", "message": "Missing required parameter: meetingId"}

    try:
        # Get uploaded file (if any)
        uploaded_file = frappe.request.files.get("file")

        meeting_team = frappe.get_doc("Drive Team", {"title": "Meeting Management"})

        pre_meeting_folder = frappe.get_doc("Drive File", {
            "title": "Meeting",
            "team": meeting_team.name,
            "is_group": 1,
            "is_active": 1
        })

        meeting_folder = frappe.get_doc("Drive File", {
            "title": meetingId,
            "parent_entity": pre_meeting_folder.name,
            "is_group": 1,
            "is_active": 1
        })

        # --- Step 1: Handle Upload or Link ---
        if uploaded_file:
            # File upload path
            upload_response = upload_file_to_bucket()
            file_url = upload_response.get("file_url")
            filename = upload_response.get("filename")

            # Create File record asynchronously
            frappe.enqueue(
                "silverblue_otp.py.imageoptimization.create_file_record",
                file_name=filename,
                file_url=file_url,
                attached_to_doctype="Meeting",
                attached_to_name=meetingId,
                attached_to_field=None,
            )

            create_link(
            team=meeting_team.name,
            title=filename,
            link=file_url,
            personal=False,
            parent=meeting_folder.name
        )

        else :
            file_url = frappe.parse_json(file_url)

            if isinstance(file_url, list):
                for item in file_url:
                    url = item.get("file_url")
                    fname = item.get("filename") or (url.split("/")[-1] if url else None)

                    if not url or not fname:
                        continue  # Skip invalid entries

                    new_file = frappe.get_doc({
                        "doctype": "File",
                        "file_url": url,
                        "file_name": fname,
                        "attached_to_doctype": "Meeting",
                        "attached_to_name": meetingId,
                    })
                    new_file.insert(ignore_permissions=True)

                     # Create Drive link
                    create_link(
                        team=meeting_team.name,
                        title=fname,
                        link=url,
                        personal=False,
                        parent=meeting_folder.name
                    )
            else:
                return {"status": "error", "message": "No file uploaded or valid file_url data provided."}           

       
        return {
            "status": "success",
            "message": "File uploaded and linked successfully."
        }

    except frappe.DoesNotExistError as e:
        return {"status": "error", "message": f"Folder or team not found: {str(e)}"}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "meetingAttachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}



@frappe.whitelist(allow_guest=True)
def meetingSchedulecAttachment(meetingId, file_url=None):
    if not meetingId:
        return {"status": "error", "message": "Missing required parameter: meetingId"}

    try:
        uploaded_file = frappe.request.files.get("file")

        # --- Step 1: Prepare Drive folders ---
        meeting_team = frappe.get_doc("Drive Team", {"title": "Meeting Management"})

        meeting_schedule_folder = frappe.get_doc("Drive File", {
            "title": "Meeting Schedule",
            "team": meeting_team.name,
            "is_group": 1,
            "is_active": 1
        })

        meeting_schedule_folder = frappe.get_doc("Drive File", {
            "title": meetingId,
            "parent_entity": meeting_schedule_folder.name,
            "is_group": 1,
            "is_active": 1
        })

        # --- Step 2: Handle uploaded file ---
        if uploaded_file:
            upload_response = upload_file_to_bucket()
            file_url = upload_response.get("file_url")
            filename = upload_response.get("filename")

            frappe.enqueue(
                "silverblue_otp.py.imageoptimization.create_file_record",
                file_name=filename,
                file_url=file_url,
                attached_to_doctype="Meeting Schedule",
                attached_to_name=meetingId,
                attached_to_field=None,
            )

            create_link(
                team=meeting_team.name,
                title=filename,
                link=file_url,
                personal=False,
                parent=meeting_schedule_folder.name
            )

        # --- Step 3: Handle list of file links (as JSON or list) ---
        else:
            file_url = frappe.parse_json(file_url)

            if isinstance(file_url, list):
                for item in file_url:
                    url = item.get("file_url")
                    fname = item.get("filename") or (url.split("/")[-1] if url else None)

                    if not url or not fname:
                        continue  # skip incomplete entry

                    new_file = frappe.get_doc({
                        "doctype": "File",
                        "file_url": url,
                        "file_name": fname,
                        "attached_to_doctype": "Meeting Schedule",
                        "attached_to_name": meetingId,
                    })
                    new_file.insert(ignore_permissions=True)

                    create_link(
                        team=meeting_team.name,
                        title=fname,
                        link=url,
                        personal=False,
                        parent=meeting_schedule_folder.name
                    )
            else:
                return {"status": "error", "message": "No file uploaded or valid file_url data provided."}

        return {
            "status": "success",
            "message": "File(s) uploaded and linked successfully."
        }

    except frappe.DoesNotExistError as e:
        return {"status": "error", "message": f"Folder or team not found: {str(e)}"}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "meetingScheduleAttachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}






@frappe.whitelist(allow_guest=True)
def upload_photos(KYCRecordName, ImageType):
    ImageFieldNames = {
        "ShopOwner": "owner_photo",
        "ShopOutside": "shop_outside_photo",
        "ShopInside": "shop_inside_photo",
    }
    if ImageType not in ImageFieldNames:
        return {"status": "error", "message": "Invalid Image Type"}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded"}
    try:
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        filename = upload_response.get("filename")
        if file_url:
            frappe.enqueue(
                "silverblue_otp.py.imageoptimization.create_file_record",
                file_name=filename,
                file_url=file_url,
                attached_to_doctype="KYC Verification",
                attached_to_name=KYCRecordName,
                attached_to_field=ImageFieldNames[ImageType],
            )
            return {"status": "success", "file_url": file_url}
        return {"status": "error", "message": "File upload failed"}
    except Exception as error:
        return {"status": "error", "message": f"Image processing failed: {str(error)}"}
    



#verifier phtotos
@frappe.whitelist(allow_guest=True)
def VerifierImgUpload(KYCRecordName):
    if not KYCRecordName :
        return {"status": "error", "message": "Missing required parameters."}
    uploaded_file = frappe.request.files.get("file")
    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded."}
    try:
        upload_response = upload_file_to_bucket() 
        file_url = upload_response.get("file_url")
        frappe.enqueue(
            "silverblue_otp.py.imageoptimization.verifierImage",
            kycRecord=KYCRecordName,
            # VerifierImg=VerifierImg,
            fileURL=file_url,
        )
        return {
            "status": "success",
            "message": "File uploaded and processed successfully.",
        }
    except Exception as e:
        frappe.log_error(message=str(e), title="Lead KYC Attachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}
    

def verifierImage(kycRecord, fileURL=None):
    try:
        kycData = frappe.get_doc("KYC Verification", kycRecord)
        kycData.verifier_photo=fileURL
        kycData.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        raise Exception(f"Failed to update Lead KYC Row: {str(e)}")
    



@frappe.whitelist(allow_guest=True)
def KYCAmultipleImg(KYCRecordName):
    if not KYCRecordName:
        return {"status": "error", "message": "Missing required parameters."}

    uploaded_file = frappe.request.files.get("file") 

    if not uploaded_file:
        return {"status": "error", "message": "No file uploaded."}

    try:
        upload_response = upload_file_to_bucket()  
        file_url = upload_response.get("file_url")

        if file_url:
            frappe.enqueue(
                "silverblue_otp.py.imageoptimization.create_file_record",
                file_name=uploaded_file.filename,
                file_url=file_url,
                attached_to_doctype="KYC Verification", 
                attached_to_name=KYCRecordName
            )

        return {
            "status": "success",
            "message": "File uploaded and processed successfully.",
            "file_url": file_url
        }

    except Exception as e:
        frappe.log_error(message=str(e), title="KYC Attachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}



def kycVerification(kycRecord, KYCDocument=None,DocumentValue=None, fileURL=None):
    try:
        kycData = frappe.get_doc("KYC Verification", kycRecord)
        if kycData:
            for data in kycData.get("document_checklist", []):
                if data.get("document_name") == KYCDocument:
                    data.document_value = DocumentValue
                    data.upload_document = fileURL
        kycData.save(ignore_permissions=True)
        frappe.db.commit()
    except Exception as e:
        raise Exception(f"Failed to update Lead KYC Row: {str(e)}")
    





@frappe.whitelist(allow_guest=True)
def premeetingAttachment(meetingId, file_url=None):
    
    if not meetingId:
        return {"status": "error", "message": "Missing required parameter: meetingId"}

    try:
        uploaded_file = frappe.request.files.get("file")

        # --- Get Drive Team and Folder Structure ---
        meeting_team = frappe.get_doc("Drive Team", {"title": "Meeting Management"})

        pre_meeting_folder = frappe.get_doc("Drive File", {
            "title": "Pre Meeting",
            "team": meeting_team.name,
            "is_group": 1,
            "is_active": 1
        })

        meeting_folder = frappe.get_doc("Drive File", {
            "title": meetingId,
            "parent_entity": pre_meeting_folder.name,
            "is_group": 1,
            "is_active": 1
        })

        # --- Handle File Upload ---
        if uploaded_file:
            upload_response = upload_file_to_bucket()
            file_url = upload_response.get("file_url")
            filename = upload_response.get("filename")

            # Enqueue file record creation
            frappe.enqueue(
                "silverblue_otp.py.imageoptimization.create_file_record",
                file_name=filename,
                file_url=file_url,
                attached_to_doctype="Pre Meeting",
                attached_to_name=meetingId,
                attached_to_field=None,
            )

            # Create Drive link
            create_link(
                team=meeting_team.name,
                title=filename,
                link=file_url,
                personal=False,
                parent=meeting_folder.name
            )

        # --- Handle file_url as list of links ---
        else:
            file_url = frappe.parse_json(file_url)


            if isinstance(file_url, list):
                for item in file_url:
                    url = item.get("file_url")
                    fname = item.get("filename") or (url.split("/")[-1] if url else None)

                    if not url or not fname:
                        continue  # Skip invalid entries

                    # Create File doc
                    new_file = frappe.get_doc({
                        "doctype": "File",
                        "file_url": url,
                        "file_name": fname,
                        "attached_to_doctype": "Pre Meeting",
                        "attached_to_name": meetingId,
                    })
                    new_file.insert(ignore_permissions=True)

                    # Create Drive link
                    create_link(
                        team=meeting_team.name,
                        title=fname,
                        link=url,
                        personal=False,
                        parent=meeting_folder.name
                    )
            else:
                return {"status": "error", "message": "No file uploaded or valid file_url data provided."}

        return {
            "status": "success",
            "message": "File(s) uploaded and linked successfully."
        }

    except frappe.DoesNotExistError as e:
        return {"status": "error", "message": f"Folder or team not found: {str(e)}"}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "PremeetingAttachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}

@frappe.whitelist(allow_guest=True)
def SurveyFormMultipleImg(SurveyFormName):
    if not SurveyFormName:
        return {"status": "error", "message": "Missing required parameter: SurveyFormName."}

    # ✅ Get multiple uploaded files (if frontend sends multiple)
    uploaded_files = frappe.request.files.getlist("file")

    if not uploaded_files or len(uploaded_files) == 0:
        return {"status": "error", "message": "No files uploaded."}

    file_urls = []

    try:
        for uploaded_file in uploaded_files:
            # Upload file to S3 (make sure your function accepts 'file' argument)
            upload_response = upload_file_to_bucket(file=uploaded_file)

            if not upload_response or "file_url" not in upload_response:
                continue  # Skip if upload failed

            file_url = upload_response["file_url"]

            # ✅ Create File document linked to Survey Form
            file_doc = frappe.get_doc({
                "doctype": "File",
                "file_url": file_url,
                "attached_to_doctype": "Survey Form",
                "attached_to_name": SurveyFormName,
                "is_private": 0
            })
            file_doc.insert(ignore_permissions=True)

            file_urls.append(file_url)

        frappe.db.commit()

        if not file_urls:
            return {"status": "error", "message": "File upload failed for all files."}

        return {
            "status": "success",
            "message": f"{len(file_urls)} file(s) uploaded and attached successfully.",
            "file_urls": file_urls
        }

    except Exception as e:
        frappe.log_error(message=frappe.get_traceback(), title="SurveyForm Attachment Error")
        return {"status": "error", "message": f"An error occurred: {str(e)}"}

