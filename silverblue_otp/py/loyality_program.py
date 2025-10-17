import frappe


@frappe.whitelist(allow_guest=True)
def get_loyalty_programs(
    name=None,
    limit=None,
    status=None,
    customer_group=None,
    customer_territory=None,
    from_date=None,
    to_date=None,
):
    filters = {}

    if name:
        filters["name"] = name

    if status:
        filters["custom_status"] = status

    if customer_territory:
        filters["customer_territory"] = customer_territory

    if customer_group:
        filters["customer_group"] = customer_group

    if from_date and to_date:
        filters["from_date"] = [">=", from_date]
        filters["to_date"] = ["<=", to_date]
    elif from_date:
        filters["from_date"] = [">=", from_date]
    elif to_date:
        filters["to_date"] = ["<=", to_date]

    programs = frappe.get_all(
        "Loyalty Program",
        filters=filters,
        fields=["*"],
        limit=limit,
    )

    for prog in programs:
        doc = frappe.get_doc("Loyalty Program", prog["name"]).as_dict()
        _attach_gift_products(doc)
        prog.update(doc)

    return programs


def _attach_gift_products(program_dict):
    """Attach gift product details to child table"""
    for row in program_dict.get("collection_rules", []):
        if row.get("custom_gift_product"):
            gift_doc = frappe.get_doc("Gift Product", row["custom_gift_product"])
            row["gift_product_details"] = gift_doc.as_dict()



@frappe.whitelist(allow_guest=True)
def get_gift_product(
    name=None,
    limit=None,
    enabled=None,
):
    filters = {}

    if name:
        filters["name"] = name

    if enabled:
        filters["enabled"] = enabled

    programs = frappe.get_all(
        "Gift Product",
        filters=filters,
        fields=["*"],
        limit=limit,
    )
    
    return programs
