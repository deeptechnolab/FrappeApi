# kyc verification
import frappe
from datetime import datetime
from frappe.model.mapper import get_mapped_doc
from frappe.utils import strip_html_tags
from frappe import _


import frappe
from frappe import _

@frappe.whitelist(allow_guest=True) 
def get_kyc_verification(request_from_name=None, status=None,limit=None):
    user = frappe.session.user

    if not frappe.get_roles(user) or "KYC Verifier" not in frappe.get_roles(user):
        frappe.throw(_("You are not authorized to view this data"), frappe.PermissionError)

    filters = {}

    if request_from_name:
        filters["name1"] = ["like", f"%{request_from_name.upper()}%"]
    if status:
        filters["status"] = status

    limit = int(limit) if limit and limit.isdigit() else None

    kyc_verificationlist = frappe.get_all(
        "KYC Verification",
        filters=filters,
        fields=[
            "name", "address", "request_from", "verifier",
            "contact_no", "reference_name", "name1", "status", "reference_type"
        ],
        limit_page_length=limit 
    )

    return [
        {
            "id": kyc["name"],
            "address": kyc["address"],
            "verifier": kyc["verifier"],
            "contact_no": kyc["contact_no"],
            "request_from": kyc["request_from"], 
            "status": kyc["status"],
            "request_from_name": kyc["name1"],
            "reference_type": kyc["reference_type"],
            "cus_id": kyc["reference_name"],
        }
        for kyc in kyc_verificationlist
    ]



@frappe.whitelist(allow_guest=True)
def get_kyc_detail(kyc_name):
    kyc_detail = frappe.get_doc("KYC Verification", kyc_name)

    photos = frappe.get_all(
        "File",
        filters={"attached_to_name": kyc_name, "attached_to_doctype": "KYC Verification","attached_to_field":""},
        fields=["file_url"]
    )

    photo_urls = [photo["file_url"] for photo in photos]
    if kyc_detail.requested_doc == "Sales Person":
        sales_person_name=frappe.get_value("Sales Person",{"name":kyc_detail.request_from},"sales_person_name")

    document_checklist = []
    for doc in kyc_detail.document_checklist:
        document_checklist.append(
            {
                "DocumentName": doc.document_name,
                "Status": doc.status,
                "DocumentValue": doc.document_value,
                "UploadDocument": doc.upload_document,
            }
        )

    response = {
        "address": kyc_detail.address,
        "request_from": sales_person_name,
        "referenceType": kyc_detail.reference_type,
        "verifier": kyc_detail.verifier,
        "verifier_photo": kyc_detail.verifier_photo,
        "contactNo": kyc_detail.contact_no,
        "referenceName": kyc_detail.reference_name,
        "fullName": kyc_detail.name1,
        "group": kyc_detail.group,
        "website": kyc_detail.website,
        "email_address": kyc_detail.email_address,
        "industry_type": kyc_detail.industry_type,
        "company": kyc_detail.company,
        "status": kyc_detail.status,
        "validFrom": kyc_detail.valid_from,
        "validTo": kyc_detail.valid_to,
        "documentChecklist": document_checklist,
        "owner_photo": kyc_detail.owner_photo,
        "shop_outside_photo": kyc_detail.shop_outside_photo,
        "shop_inside_photo": kyc_detail.shop_inside_photo,
        "photos": photo_urls  # Add list of attached photos
    }

    if kyc_detail.reference_type == "Customer":
        customer_doc = frappe.get_doc("Customer", kyc_detail.reference_name)
        if customer_doc.lead_name:
            lead_doc = frappe.get_doc("Lead", customer_doc.lead_name)
            response["ownerPhoto"] = lead_doc.custom_owner_photo
            response["shopOutside"] = lead_doc.custom_shop_outside_photo
            response["shopInside"] = lead_doc.custom_shop_inside_photo

    return response




# post api
@frappe.whitelist(allow_guest=True)
def verifier_list():
    user_roles = frappe.get_all(
        "Has Role",
        filters={"role": "KYC Verifier"},
        fields=["parent"]
    )

    user_ids = [user["parent"] for user in user_roles]

    if not user_ids:
        return []
    users = frappe.get_all(
        "User",
        filters={"name": ["in", user_ids]},
        fields=["name", "full_name"]
    )

    return users



@frappe.whitelist(allow_guest=True)
def request_from_list():
    request_doc = ["Customer", "Sales Person", "Employee", "Sales Partner"]
    return request_doc


@frappe.whitelist(allow_guest=True)
def request_from(reference_type, search_text=None):
    filters = []
    if search_text:
        filters.append(["name", "like", f"%{search_text}%"])
    doc_list = frappe.get_all(
        reference_type, fields=["name","customer_name"], filters=filters, limit_page_length=50
    )

    return doc_list


@frappe.whitelist(allow_guest=True)
def get_reference_details(reference_type, reference_name):
    response = {}

    reference_mappings = {
        "Customer": "customer_name",
        "Supplier": "supplier_name",
        "Employee": "employee_name",
        "Sales Partner": "partner_name",
    }
    field_name = reference_mappings.get(reference_type)
    if field_name:
        value = frappe.db.get_value(reference_type, reference_name, field_name)
        response["field_value"] = value if value else "No record found or invalid field"
    else:
        response["field_value"] = f"No field mapping found for {reference_type}"
    contact_name = frappe.db.get_value(
        "Dynamic Link",
        {
            "link_doctype": reference_type,
            "link_name": reference_name,
            "parenttype": "Contact",
        },
        "parent",
    )

    if contact_name:
        mobile_no = frappe.db.get_value(
            "Contact Phone",
            {
                "parent": contact_name,
                "parentfield": "phone_nos",
                "is_primary_mobile_no": 1,
            },
            "phone",
        )
        response["contact_number"] = (
            mobile_no if mobile_no else "No primary mobile found"
        )
    else:
        response["contact_number"] = "No contact found"
    address_name = frappe.db.get_value(
        "Dynamic Link",
        {
            "link_doctype": reference_type,
            "link_name": reference_name,
            "parenttype": "Address",
        },
        "parent",
    )

    if address_name:
        address = frappe.db.get_value(
            "Address",
            {"name": address_name},
            ["address_line1", "address_line2", "city", "state", "pincode", "country"],
            as_dict=True,
        )
        response["address"] = address if address else "No address found"
    else:
        response["address"] = "No address linked"

    group_field_mapping = {
        "Customer": "customer_group",
        "Supplier": "supplier_group",
        "Sales Partner": "partner_type",
    }

    group_field = group_field_mapping.get(reference_type)
    if group_field:
        group = frappe.db.get_value(reference_type, reference_name, group_field)
        response["user_group"] = group if group else "No group found"
    else:
        response["user_group"] = f"Group field not defined for {reference_type}"

    return response


# create a new Kyc
@frappe.whitelist(allow_guest=True)
def add_kyc_verification(
    reference_type, reference_name, valid_from, valid_to, document_data=None
):
    from datetime import datetime

    reference_details = get_reference_details(reference_type, reference_name)

    def format_date(date_str):
        try:
            return datetime.strptime(date_str, "%d/%m/%y").strftime("%Y-%m-%d")
        except ValueError:
            return None

    kyc_doc = frappe.get_doc(
        {
            "doctype": "KYC Verification",
            "reference_type": reference_type,
            "reference_name": reference_name,
            "name1": reference_details.get("field_value"),
            "contact_number": reference_details.get("contact_number"),
            "address": str(reference_details.get("address")),
            "group": reference_details.get("user_group"),
            "valid_from": None,
            "valid_to": None,
            "document_checklist": [],
        }
    )

    if valid_from:
        formatted_from = format_date(valid_from)
        if formatted_from:
            kyc_doc.valid_from = formatted_from
        else:
            return {
                "status": "error",
                "message": "Invalid valid_from date format. Use DD/MM/YY.",
            }

    if valid_to:
        formatted_to = format_date(valid_to)
        if formatted_to:
            kyc_doc.valid_to = formatted_to
        else:
            return {
                "status": "error",
                "message": "Invalid valid_to date format. Use DD/MM/YY.",
            }

    if document_data:
        for doc in document_data:
            kyc_doc.append(
                "document_checklist",
                {
                    "document_name": doc.get("document_name"),
                    "document_value": doc.get("document_value"),
                },
            )

    kyc_doc.insert(ignore_permissions=True)
    frappe.db.commit()

    return {
        "status": "success",
        "message": "KYC Verification added",
        "kyc_name": kyc_doc.name,
    }


# UPDATE KYC


@frappe.whitelist(allow_guest=True)
def update_kyc_verification(kyc_id, valid_from=None, valid_to=None, document_data=None):
    try:
        kyc_doc = frappe.get_doc("KYC Verification", kyc_id)

        def format_date(date_str):
            return datetime.strptime(date_str, "%d/%m/%y").strftime("%Y-%m-%d")

        if valid_from:
            formatted_from = format_date(valid_from)
            if formatted_from:
                kyc_doc.valid_from = formatted_from
            else:
                return {
                    "status": "error",
                    "message": "Invalid valid_from date format. Use DD/MM/YY.",
                }

        if valid_to:
            formatted_to = format_date(valid_to)
            if formatted_to:
                kyc_doc.valid_to = formatted_to
            else:
                return {
                    "status": "error",
                    "message": "Invalid valid_to date format. Use DD/MM/YY.",
                }

        if document_data:
            kyc_doc.set("document_checklist", [])

            if isinstance(document_data, dict):
                document_data = [document_data]

            for doc in document_data:
                kyc_doc.append(
                    "document_checklist",
                    {
                        "document_name": doc.get("document_name"),
                        "document_value": doc.get("document_value"),
                    },
                )

        kyc_doc.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": "KYC Verification updated",
            "kyc_name": kyc_doc.name,
        }

    except frappe.DoesNotExistError:
        return {
            "status": "error",
            "message": f"KYC Verification with ID {kyc_id} not found",
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}


# kyc KYC Documents List api

@frappe.whitelist(allow_guest=True)
def kycDocumetsList():
    kyc_documents = frappe.get_list("KYC Documents", fields=["name"])
    return kyc_documents

# @frappe.whitelist(allow_guest=True)
# def get_kyc_question_list(use_for,reference_type=None, group=None, cus_id=None):
#     filters = {
#         "custom_use_for": use_for if use_for == "Survey Form" else "Kyc verification"
#     }
#     if reference_type:
#         filters["custom_reference_type"] = reference_type
#     if group:
#         filters["custom_reference_group"] = group
 
#     kyc_quizzes = frappe.get_all(
#         "LMS Quiz",
#         filters=filters,
#         pluck="name",
#     )
 
#     print("\n\n\n\n\n", kyc_quizzes)
#     response = []
#     for quiz_name in kyc_quizzes:
#         quiz_doc = frappe.get_doc("LMS Quiz", quiz_name)
 
#         question_submitted = frappe.get_all(
#             "LMS Quiz Submission",
#             filters={"custom_customer": cus_id, "quiz": quiz_name},
#             fields=["name"]  # Fetching the submission ID
#         )
 
#         submitted_data = []
#         if question_submitted:
#             for submission in question_submitted:
#                 submission_doc = frappe.get_doc("LMS Quiz Submission", submission["name"])
#                 result_data = [
#                     {
#                         "result_id": result.name,
#                         "question": strip_html_tags(result.question) ,
#                         "question_name": result.question_name,
#                         "answer": result.answer,
#                         "custom_others":result.custom_others,
#                         "custom_remarks":result.custom_remarks
#                     }
#                     for result in submission_doc.result
#                 ]
 
#                 submitted_data.append({
#                     "submission_id": submission_doc.name,
#                     "result": result_data
#                 })
 
#         questions = []
#         for q in quiz_doc.questions:
#             question_detail = frappe.get_doc("LMS Question", q.question)
#             question_detail.question = strip_html_tags(question_detail.question)
 
#             questions.append({
#                 "question_id": q.name,
#                 "question": q.question,
#                 "options": q.marks,
#                 "question_detail": question_detail,
#                 "type": q.type,
#             })
 
#         response.append({
#             "quiz_id": quiz_doc.name,
#             "quiz_title": quiz_doc.title,
#             "questions": questions,
#             "submitted": True if question_submitted else False,
#             "submitted_data": submitted_data  # Include the result data
#         })
 
#     return response


# @frappe.whitelist(allow_guest=True)
# def get_kyc_question_list(use_for,reference_type=None, group=None, cus_id=None):
#     filters = {
#         "custom_use_for": use_for if use_for == "Survey Form" else "Kyc verification"
#     }
#     if reference_type:
#         filters["custom_reference_type"] = reference_type
#     if group:
#         filters["custom_reference_group"] = group
 
#     kyc_quizzes = frappe.get_all(
#         "LMS Quiz",
#         filters=filters,
#         pluck="name",
#     )
 
#     print("\n\n\n\n\n", kyc_quizzes)
#     response = []
#     for quiz_name in kyc_quizzes:
#         quiz_doc = frappe.get_doc("LMS Quiz", quiz_name)
 
#         question_submitted = frappe.get_all(
#             "LMS Quiz Submission",
#             filters={"custom_customer": cus_id, "quiz": quiz_name},
#             fields=["name"]  # Fetching the submission ID
#         )
 
#         submitted_data = []
#         if question_submitted:
#             for submission in question_submitted:
#                 submission_doc = frappe.get_doc("LMS Quiz Submission", submission["name"])
#                 result_data = [
#                     {
#                         "result_id": result.name,
#                         "question": strip_html_tags(result.question) ,
#                         "question_name": result.question_name,
#                         "answer": result.answer,
#                         "custom_others":result.custom_others,
#                         "custom_remarks":result.custom_remarks
#                     }
#                     for result in submission_doc.result
#                 ]
 
#                 submitted_data.append({
#                     "submission_id": submission_doc.name,
#                     "result": result_data
#                 })
 
#         questions = []
#         for q in quiz_doc.questions:
#             question_detail = frappe.get_doc("LMS Question", q.question)
#             question_detail.question = strip_html_tags(question_detail.question)
 
#             questions.append({
#                 "question_id": q.name,
#                 "question": q.question,
#                 "options": q.marks,
#                 "question_detail": question_detail,
#                 "type": q.type,
#                 "custom_add_attachments":q.custom_add_attachments,
#                 "custom_photo_quantity_selection":q.custom_photo_quantity_selection
                
#             })
 
#         response.append({
#             "quiz_id": quiz_doc.name,
#             "quiz_title": quiz_doc.title,
#             "questions": questions,
#             "submitted": True if question_submitted else False,
#             "submitted_data": submitted_data  # Include the result data
#         })
 
#     return response
@frappe.whitelist(allow_guest=True)
def get_kyc_question_list(use_for,reference_type=None, group=None, cus_id=None,survey_type=None):
    # filters = {
    #     "custom_use_for": use_for if use_for == "Survey Form" else "Kyc verification"
    # }
    filters = {}
    if use_for == "Survey Form":
        filters["custom_use_for"] = "Survey Form"
    elif use_for == "KYC Verification":
        filters["custom_use_for"] = "Kyc verification"
    elif use_for == "Lead":
        filters["custom_use_for"] = "Lead"
    elif use_for == "Opportunity":
        filters["custom_use_for"] = "Opportunity"
    else:
        filters["custom_use_for"] = "Other"
    if reference_type:
        filters["custom_reference_type"] = reference_type
    if group:
        filters["custom_reference_group"] = group
    if survey_type:
        filters["custom_type_of_survey"] = survey_type
    kyc_quizzes = frappe.get_all(
        "LMS Quiz",
        filters=filters,
        pluck="name",
    )
 
    print("\n\n\n\n\n", kyc_quizzes)
    response = []
    for quiz_name in kyc_quizzes:
        quiz_doc = frappe.get_doc("LMS Quiz", quiz_name)
 
        question_submitted = frappe.get_all(
            "LMS Quiz Submission",
            filters={"custom_customer": cus_id, "quiz": quiz_name},
            fields=["name"]  # Fetching the submission ID
        )
 
        submitted_data = []
        if question_submitted:
            for submission in question_submitted:
                submission_doc = frappe.get_doc("LMS Quiz Submission", submission["name"])
                result_data = [
                    {
                        "result_id": result.name,
                        "question": strip_html_tags(result.question) ,
                        "question_name": result.question_name,
                        "answer": result.answer,
                        "custom_others":result.custom_others,
                        "custom_remarks":result.custom_remarks
                    }
                    for result in submission_doc.result
                ]
 
                submitted_data.append({
                    "submission_id": submission_doc.name,
                    "result": result_data
                })
 
        questions = []
        for q in quiz_doc.questions:
            question_detail = frappe.get_doc("LMS Question", q.question)
            question_detail.question = strip_html_tags(question_detail.question)
 
            questions.append({
                "question_id": q.name,
                "question": q.question,
                "options": q.marks,
                "question_detail": question_detail,
                "type": q.type,
                # "custom_add_attachments":q.custom_add_attachments,
                # "custom_photo_quantity_selection":q.custom_photo_quantity_selection
                
            })
 
        response.append({
            "quiz_id": quiz_doc.name,
            "quiz_title": quiz_doc.title,
            "questions": questions,
            "submitted": True if question_submitted else False,
            "submitted_data": submitted_data  # Include the result data
        })
 
    return response

# for add responce in a LMS Question Submission

    


@frappe.whitelist(allow_guest=True)
def add_response(quiz, results, reference_type, verifier=None):
    score = 0
    is_open_ended = False
    percentage = 0
    login_user = frappe.session.user

    quiz_details = frappe.db.get_value(
        "LMS Quiz",
        quiz,
        ["total_marks", "passing_percentage", "lesson", "course"],
        as_dict=1,
    )
    
    if not quiz_details:
        frappe.throw(_("Invalid Quiz"))

    existing_submission = frappe.db.exists(
        "LMS Quiz Submission", 
        {"quiz": quiz, "custom_customer": reference_type}
    )
    if existing_submission:
        frappe.throw(_("A submission already exists for this quiz and customer."))

    employee = frappe.db.get_value("Employee", {"user_id": login_user}, "name")
    sales_person = frappe.db.get_value("Sales Person", {"employee": employee}, "name")
    score_out_of = quiz_details.total_marks
    for result in results:
        question_details = frappe.db.get_value(
            "LMS Quiz Question",
            {"parent": quiz, "question": result.get("question_name")},
            ["question", "marks", "question_detail", "type"],
            as_dict=1,
        )
        if not question_details:
            continue

        result["answer"] = result.get("answer", "")
        result["question_name"] = question_details.question
        result["question"] = question_details.question_detail
        result["marks_out_of"] = question_details.marks

        if question_details.type != "Open Ended":
            correct = all(result.get("is_correct", []))  # Ensure all answers are correct
            result["is_correct"] = correct
            marks = question_details.marks if correct else 0
            result["marks"] = marks
            score += marks
        else:
            result["is_correct"] = 0
            is_open_ended = True

    percentage = (score / score_out_of) * 100 if score_out_of else 0

    # Create new submission
    submission = frappe.new_doc("LMS Quiz Submission")
    submission.update({
        "doctype": "LMS Quiz Submission",
        "quiz": quiz,
        "result": results,
        "custom_sales_person": sales_person,
        "score": score,
        "score_out_of": score_out_of,
        "member": frappe.session.user,
        "custom_customer": reference_type,
        "percentage": percentage,
        "passing_percentage": quiz_details.passing_percentage,
    })

    submission.save(ignore_permissions=True)
    frappe.db.commit()

    return {
        "score": score,
        "score_out_of": score_out_of,
        "submission": submission.name,
        "pass": percentage >= quiz_details.passing_percentage,
        "percentage": percentage,
        "is_open_ended": is_open_ended,
    }





@frappe.whitelist(allow_guest=True)
def kyc_verification_request(source_name,target_doc=None):
    def postprocess(source, target):
        target.requested_doc = "Sales Person"
        target.request_from = source.custom_sales_person
        target.reference_type = "Customer"
        target.reference_name = source.name
        target.group = source.customer_group
        target.name1 = source.customer_name
        target.industry_type = source.industry
        target.website=source.website
        
        # Fetch Contact Details
        contact_name = frappe.db.get_value(
            "Dynamic Link", 
            {
                "link_doctype": target.reference_type, 
                "link_name": target.reference_name, 
                "parenttype": "Contact"
            }, 
            "parent"
        )
        if contact_name:
            mobile_no = frappe.db.get_value(
                "Contact Phone", 
                {
                    "parent": contact_name, 
                    "parentfield": "phone_nos", 
                    "is_primary_mobile_no": 1
                }, 
                "phone"
            )
            if mobile_no:
                target.contact_no = mobile_no
        if contact_name:
                email_ids = frappe.db.get_value("Contact Email", 
                                                {"parent": contact_name, 
                                                 "parentfield": "email_ids", 
                                                 "is_primary": 1}, 
                                                "email_id")
                if email_ids:
                    target.email_address= email_ids

        # Fetch Address Details
        address_name = frappe.db.get_value(
            "Dynamic Link",
            {
                "link_doctype": target.reference_type,
                "link_name": target.reference_name,
                "parenttype": "Address"
            },
            "parent"
        )
        
        if address_name:
            address = frappe.db.get_value(
                "Address",
                {"name": address_name},
                ["address_line1", "address_line2", "city", "state", "pincode", "country"],
                as_dict=True
            )
            if address:
                target.address = ", ".join(
                    filter(None, [
                        address.get("address_line1"),
                        address.get("address_line2"),
                        address.get("city"),
                        address.get("state"),
                        address.get("pincode"),
                        address.get("country")
                    ])
                )
            else:
                target.address = "Address not found"
        else:
            target.address = "No linked address"

    # **Map Customer to KYC Verification**
    doclist = get_mapped_doc(
        "Customer",
        source_name,
        {
            "Customer": {
                "doctype": "KYC Verification",
                "field_map": {
                    "name": "reference_name",
                    "customer_group": "group",
                    "mobile_no": "mobile",
                    "email_ids":"email_address"
                },
            },
        },
        target_doc,
        postprocess
    )

    doclist.insert()
    frappe.db.commit()

    return doclist

@frappe.whitelist(allow_guest=True)
def customer_quiz_responses(reference_name, quiz):
    response = []
    
    submissions = frappe.get_all(
        "LMS Quiz Submission",
        filters={"custom_customer": reference_name, "quiz": quiz},
        fields=["quiz","quiz_title","member","member_name","verifier","custom_customer","name"]  # Fetch all fields
    )

    for submit in submissions:
        child_table_data = frappe.get_all(
            "LMS Quiz Result",  # Replace with actual child doctype name
            filters={"parent": submit["name"]},
            fields=["question","question_name","answer","parent","name","custom_others","custom_remarks"] 
        )

        response.append({
            "quiz_submission": submit,
            "child_table": child_table_data,
            "success": True,
        })

    return response

@frappe.whitelist(allow_guest=False)  
def get_kyc_status_counts():
    user = frappe.session.user

    if "KYC Verifier" not in frappe.get_roles(user):
        frappe.throw(_("You are not authorized to view this data"), frappe.PermissionError)

    statuses = ["Requested", "Visit Completed", "Verified", "Reject"]
    counts = {}

    for status in statuses:
        key = status.replace(" ", "_").lower()  # Replace spaces with underscores and convert to lowercase
        count = frappe.db.count("KYC Verification", filters={"status": status})
        counts[key] = count

    return counts





#KYC User
@frappe.whitelist()
def kyc_request_list(sales_person_id, status=None):
    filters = {"request_from": sales_person_id}
    if status:
        filters["status"] = status

    kyc_records = frappe.get_list(
        "KYC Verification",
        filters=filters,
        fields=[
            "name", "address", "verifier", "contact_no", "request_from",
            "status", "request_from_name", "reference_type", "reference_name", "name1"
        ]
    )

    transformed_records = []
    for record in kyc_records:
        transformed_records.append({
            "id": record.name,
            "address": record.address,
            "verifier": record.verifier,
            "contact_no": record.contact_no,
            "request_from": record.request_from,
            "status": record.status,
            "request_from_name": record.name1,  
            "reference_type": record.reference_type,
            "cus_id": record.reference_name  
        })

    return transformed_records

@frappe.whitelist()
def kyc_status_count(sales_person_id=None):
    user = frappe.session.user
    user_roles = frappe.get_roles(user)

    status_list = ["Requested", "Verified", "Reject", "VisitCompleted"]
    status_count = {status: 0 for status in status_list}

    filters = {}

    if "KYC Verifier" not in user_roles:
        if not sales_person_id:
            frappe.throw(_("Missing sales_person_id for non-verifier users"), frappe.ValidationError)
        filters["request_from"] = sales_person_id

    result = frappe.db.get_all(
        "KYC Verification",
        filters=filters,
        fields=["status", "COUNT(name) as count"],
        group_by="status"
    )
    print(result)

    for row in result:
        if row.status in status_count:
            status_count[row.status] = row.count

    # Optional: normalize keys (e.g., return snake_case)
    # formatted_result = {
    #     status.replace(" ", "_").lower(): count
    #     for status, count in status_count.items()
    # }
    formatted_result = {
        status: count
        for status, count in status_count.items()
    }

    return formatted_result
