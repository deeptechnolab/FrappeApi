import frappe
from frappe.utils import strip_html_tags


def create_contact_if_not_exists(full_name, email, phone):
    # Check if contact already exists
    if not email:
        return  # Can't create without an email


    # Create new Contact
    contact = frappe.new_doc("Contact")
    contact.first_name = full_name or "Unknown"
    contact.email_ids = [{"email_id": email, "is_primary": 1}]
    if phone:
        contact.phone_nos = [{"phone": phone, "is_primary_mobile_no": 1}]
    contact.insert(ignore_permissions=True)
    frappe.db.commit()



@frappe.whitelist(allow_guest=True)
def get_survey_question_list(use_for, reference_type=None, group=None, cus_id=None, survey_type=None, parent=None):

    filters = {
        "custom_use_for": {
            "Survey Form": "Survey Form",
            "KYC Verification": "Kyc verification",
            "Lead": "Lead",
            "Opportunity": "Opportunity"
        }.get(use_for, "Other")
    }

    if reference_type:
        filters["custom_reference_type"] = reference_type
    if group:
        filters["custom_reference_group"] = group
    if survey_type:
        filters["custom_type_of_survey"] = survey_type

    kyc_quizzes = frappe.get_all("LMS Quiz", filters=filters, pluck="name")
    response = []

    for quiz_name in kyc_quizzes:
        quiz_doc = frappe.get_doc("LMS Quiz", quiz_name)

        # Get submitted answers from Survey Form
        form_doc = frappe.get_doc("Survey Form", parent)
        submitted_data = []
        submitted_question_names = set()

        result_data = []
        for result in form_doc.questions:
            result_data.append({
                "result_id": result.name,
                "question": strip_html_tags(result.question or ""),
                "question_name": result.question_name,
                "answer": result.answer,
                "custom_others": result.custom_others,
                "custom_remarks": result.custom_remarks
            })
            if result.question_name and result.answer:
                submitted_question_names.add(result.question_name)

        if result_data:
            submitted_data.append({
                "submission_id": form_doc.name,
                "full_name": form_doc.first_name,
                "contact_number": form_doc.contact_no,
                "email": form_doc.email,
                "result": result_data
            })

        # Get quiz questions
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
            })

        # ✅ Check if all questions are answered
        all_answered = all(q.question in submitted_question_names for q in quiz_doc.questions)

        response.append({
            "quiz_id": quiz_doc.name,
            "quiz_title": quiz_doc.title,
            "questions": questions,
            "submitted": all_answered,   # ✅ true only if every question is answered
            "submitted_data": submitted_data
        })

    return response


# @frappe.whitelist(allow_guest=True)
# def get_survey_list(request_from_name=None, status=None, limit=None):
#     filters = {}

#     if request_from_name:
#         filters["user"] = frappe.session.user

#     try:
#         limit = int(limit) if limit else 20 
#     except ValueError:
#         frappe.throw(_("Invalid limit value"))

#     submissions = frappe.get_all(
#         "Survey Form",
#         filters=filters,
#         fields=["user", "email", "first_name","contact_no","address_for_installation"], 
#         limit_page_length=limit
#     )
#     print(submissions)
#     results = []
#     for submission in submissions:
#         child_results = frappe.get_all(
#             "LMS Quiz Result", 
#             filters={"parent": submission["name"]},
#             fields=["question",  "answer"] 
#         )
#         submission["results"] = child_results
#         results.append(submission)
#         # results.append({
#         #     "name": submission,
#         #     # "quiz": submission.quiz,
#         #     # "member": submission.member,
#         #     "full_name": full_name,
#         #     "contact_number": contact_number,
#         #     "email": email
#         # })

#     return results
@frappe.whitelist(allow_guest=True)
def get_survey_list(request_from_name=None, name=None, status=None, limit=None, search=None):
    filters = {}

    if request_from_name:
        filters["user"] = frappe.session.user
    if name:
        filters["name"] = name

    # ✅ Map status string to docstatus integer
    status_map = {
        "Draft": 0,
        "Submitted": 1,
        "Cancelled": 2
    }
    if status:
        # Convert if string matches map, else assume it's already int
        filters["docstatus"] = status_map.get(status, status)

    if limit:
        limit = int(limit) if limit else 20
   

    # ✅ Search with OR filters
    or_filters = []
    if search:
        or_filters = [
            ["first_name", "like", f"%{search}%"],
            ["email", "like", f"%{search}%"],
            ["contact_no", "like", f"%{search}%"],
        ]

    submissions = frappe.get_all(
        "Survey Form",
        filters=filters,
        or_filters=or_filters,
        fields=[
            "name", "user", "email", "first_name", "contact_no",
            "customer_group", "survey_type",
            "reference_doctype", "reference_docname", "sample_qty",
            "docstatus", "whatsapp_no"
        ],
        limit_page_length=limit,
        order_by="creation desc"
    )

    results = []
    for submission in submissions:
        # ✅ Quiz Results
        child_results = frappe.get_all(
            "LMS Quiz Result",
            filters={"parent": submission["name"]},
            fields=["question", "answer", "custom_others", "custom_remarks", "custom_add_attachments"]
        )
        submission["results"] = child_results

        # ✅ Attachments
        attachments = frappe.get_all(
            "File",
            filters={
                "attached_to_doctype": "Survey Form",
                "attached_to_name": submission["name"]
            },
            fields=["file_name", "file_url", "file_type"]
        )
        submission["attachments"] = attachments

        results.append(submission)

    return results

@frappe.whitelist(allow_guest=True)
def submit_survey_form(survey_form_name,sample_qty):
    if not survey_form_name:
        frappe.throw("Survey Form ID is required")

    if not frappe.db.exists("Survey Form", survey_form_name):
        frappe.throw(f"Survey Form {survey_form_name} not found")

    doc = frappe.get_doc("Survey Form", survey_form_name)
    doc.sample_qty = sample_qty
    doc.save(ignore_permissions=True)
    doc.submit()
    frappe.db.commit()
    return {"status": "submitted","message":"Survey submitted successfully","survey_form": doc.name}

# from frappe.utils.html_utils import strip_html_tags
# @frappe.whitelist(allow_guest=True)
# def add_response(full_name=None,employee_id=None,quiz_id=None, email=None, contact=None, address=None, results=None, parent=None):
#     if not contact and not parent:
#         frappe.throw("Contact number or parent Survey Form ID is required")

#     if parent:
#         doc = frappe.get_doc("Survey Form", parent)
#         if results:
#             for res in results:
#                 doc.append("questions", {
#                     "question_name": res.get("question_name"),
#                     "question": res.get("question"),
#                     "answer": res.get("answer"),
#                     "marks": res.get("marks", 0),
#                     "is_correct": res.get("is_correct", 0)
#                 })
#             doc.save(ignore_permissions=True)
#             frappe.db.commit()
#         return doc.name

#     contact_doc = frappe.get_value("Contact", {"phone": ["like", f"%{contact}%"]}, "name")
#     if contact_doc:
#         contact_name = contact_doc
#     else:
#         contact_doc = frappe.new_doc("Contact")
#         contact_doc.first_name = full_name or "Unknown"
#         contact_doc.email_id = email
#         contact_doc.append("phone_nos", {"phone": contact})
#         contact_doc.insert(ignore_permissions=True)
#         contact_name = contact_doc.name

#     address_name = frappe.get_value("Address", {
#         "address_line1": address.get("addressLine1"),
#         "pincode": address.get("pinCode")
#     }, "name") if address else None

#     if not address_name and address:
#         address_doc = frappe.new_doc("Address")
#         address_doc.address_title = full_name or "Unknown"
#         address_doc.address_line1 = address.get("addressLine1")
#         address_doc.address_line2 = address.get("addressLine2")
#         address_doc.city = address.get("city")
#         address_doc.state = address.get("state")
#         address_doc.pincode = address.get("pinCode")
#         # address_doc.append("phone_nos", {"phone": contact})
#         address_doc.insert(ignore_permissions=True)
#         address_name = address_doc.name

#     survey_form = frappe.get_value("Survey Form", {"contact_no": contact}, "name")
#     if survey_form:
#         doc = frappe.get_doc("Survey Form", survey_form)
#     else:
#         doc = frappe.new_doc("Survey Form")
#         doc.contact_no = contact
#         doc.first_name = full_name or "Unknown"
#         doc.email = email
#         doc.contact = contact_name
#         doc.employee=employee_id
#         doc.address = address_name
#     # Replace quz_id with quiz_id throughout your function
#     # if doc.answered_quiz_list:
#     #     existing_ids = set(doc.answered_quiz_list.split(","))
#     #     existing_ids.add(str(quiz_id))
#     #     doc.answered_quiz_list = ",".join(existing_ids)
#     # else:
#     #     doc.answered_quiz_list = str(quiz_id)


#         if address:
#             doc.address_for_installation = f"{address.get('addressLine1')}, {address.get('addressLine2')}, {address.get('city')}, {address.get('state')} - {address.get('pinCode')}"

#     if results:
#         for res in results:
#             doc.append("questions", {
#                 "question_name": res.get("question_name"),
#                 "question": res.get("question"),
#                 "answer": res.get("answer"),
#                 "marks": res.get("marks", 0),
#                 "is_correct": res.get("is_correct", 0)
#             })



#     doc.save(ignore_permissions=True)
#     frappe.db.commit()
#     return doc.name
import frappe

@frappe.whitelist(allow_guest=True)
def add_response(full_name=None, employee_id=None, email=None, contact=None,whatsapp_no=None, results=None, parent=None, sample_qty=None,survey_type=None):
    # Parse results if it's a JSON string
    if results and isinstance(results, str):
        results = frappe.parse_json(results)

    if parent:
        # Update existing Survey Form
        if not frappe.db.exists("Survey Form", parent):
            frappe.throw(f"Survey Form {parent} not found")

        doc = frappe.get_doc("Survey Form", parent)

        if results:
            for res in results:
                doc.append("questions", {
                    "question_name": res.get("question_name"),
                    "question": res.get("question"),
                    "answer": res.get("answer"),
                    "marks": res.get("marks", 0),
                    "is_correct": res.get("is_correct", 0)
                })

        doc.save(ignore_permissions=True)
        frappe.db.commit()
        return {"status": "updated", "survey_form": doc.name}

    # Create new Survey Form
    doc = frappe.new_doc("Survey Form")
    doc.contact_no = contact
    doc.whatsapp_no=whatsapp_no
    doc.first_name = full_name or "Unknown"
    doc.email = email
    doc.employee = employee_id
    doc.sample_qty = sample_qty
    doc.survey_type = survey_type

    if results:
        for res in results:
            print( "\n\n\n\n\n",res.get("question"))
            doc.append("questions", {
                "question_name": res.get("question_name"),
                "question": res.get("question"),
                "answer": res.get("answer"),
                "marks": res.get("marks", 0),
                "is_correct": res.get("is_correct", 0)
            })

    doc.insert(ignore_permissions=True)
    frappe.db.commit()
    return {"status": "created","message":"your answered is submited", "survey_form": doc.name}

    
   
    

    # Replace quz_id with quiz_id throughout your function
    # if doc.answered_quiz_list:
    #     existing_ids = set(doc.answered_quiz_list.split(","))
    #     existing_ids.add(str(quiz_id))
    #     doc.answered_quiz_list = ",".join(existing_ids)
    # else:
    #     doc.answered_quiz_list = str(quiz_id)


    # if results:
    #     for res in results:
    #         doc.append("questions", {
    #             "question_name": res.get("question_name"),
    #             "question": res.get("question"),
    #             "answer": res.get("answer"),
    #             "marks": res.get("marks", 0),
    #             "is_correct": res.get("is_correct", 0)
    #         })



    # doc.save(ignore_permissions=True)
    # frappe.db.commit()
    # return doc.name

#survey form
@frappe.whitelist(allow_guest=True)  # change to True if external without login
def survey_type_list():
    survey_types = frappe.get_all("Survey Type", fields=["name","is_sample_type"])
    return survey_types


@frappe.whitelist(allow_guest=False)  # change to True if external without login
def create_survey_form(survey_type, reference_doctype, reference_docname,
                       customer_group=None, first_name=None, contact_no=None,
                       contact=None,whatsapp_no=None, email=None, sample_qty=None,parent=None,results=None):
    """
    API to create Survey Form
    """
    # ✅ Validate Survey Type
    if not frappe.db.exists("Survey Type", survey_type):
        frappe.throw(f"Survey Type {survey_type} does not exist")

    # ✅ Create document
    doc = frappe.get_doc({
        "doctype": "Survey Form",
        "survey_type": survey_type,
        "reference_doctype": reference_doctype,
        "reference_docname": reference_docname,
        "customer_group": customer_group,
        "first_name": first_name,
        # "contact_no": contact_no,
        "contact_no": contact,
        "whatsapp_no":whatsapp_no,
        "email": email,
        "sample_qty": sample_qty
    })
    if parent:
        doc = frappe.get_doc("Survey Form", parent)
        if results:
            for res in results:
                doc.append("questions", {
                    "question_name": res.get("question_name"),
                    "question": res.get("question"),
                    "answer": res.get("answer"),
                    "marks": res.get("marks", 0),
                    "is_correct": res.get("is_correct", 0)
                })
            doc.save(ignore_permissions=True)
            frappe.db.commit()
        return doc.name

    doc.insert(ignore_permissions=True)   # insert even if API user has no perms
    frappe.db.commit()

    return {
        "status": "success",
        "message": "Survey Form created successfully",
        "survey_form_id": doc.name
    }
    
    

import frappe
from frappe.utils import getdate, add_days


 
@frappe.whitelist()
def get_survey_form_status_counts(from_date=None, to_date=None):
    """Return counts of Survey Forms by status for the logged-in user, with optional date filter"""
    user = frappe.session.user
 
    conditions = ["owner = %(user)s"]
    params = {"user": user}
 
    # Normalize inputs to dates
    if from_date:
        from_date = str(getdate(from_date))
        conditions.append("creation >= %(from_date)s")
        params["from_date"] = from_date
 
    if to_date:
        to_date = str(getdate(to_date))
        # End-exclusive upper bound => include the full to_date day
        to_date_end = str(add_days(to_date, 1))
        conditions.append("creation < %(to_date_end)s")
        params["to_date_end"] = to_date_end
 
    # Validate range if both provided
    if from_date and to_date and getdate(from_date) > getdate(to_date):
        frappe.throw(_("from_date cannot be after to_date"))
 
    where_clause = " AND ".join(conditions)
 
    counts = frappe.db.sql(f"""
        SELECT docstatus, COUNT(*) AS total
        FROM `tabSurvey Form`
        WHERE {where_clause}
        GROUP BY docstatus
    """, params, as_dict=True)
 
    status_map = {0: "Draft", 1: "Submitted"}  # 2: "Cancelled" if needed
    result = {status_map.get(row.docstatus, row.docstatus): row.total for row in counts}
 
    for s in ["Draft", "Submitted"]:
        result.setdefault(s, 0)
 
    return result