import frappe
import datetime 

@frappe.whitelist(allow_guest=True)
def fetch_items(ParentGroupName=None, SubParentGroupName=None):
    sub_parent_item_groups = []
    
    parent_item_groups = frappe.get_list("Item Group", filters={"is_group": 1, "name": ["!=", "All Item Groups"]}, fields=["name", "image"])
    
    for group in parent_item_groups:
        sub_groups = frappe.get_list("Item Group", filters={"parent_item_group": group.get("name")}, fields=["name", "image"])
        sub_parent_group_list = []
        
        for sub_group in sub_groups:
            items = frappe.get_list("Item", filters={"variant_of": sub_group.get("name")}, fields=["name"])
            sub_parent_group_list.append({
                "name": sub_group.get("name"),
                "image": sub_group.get("image"),  
                "Variants": [item.get("name") for item in items]
            })
        
        sub_parent_item_groups.append({
            "ParentGroup": group.get("name"),
            "image": group.get("image"), 
            "SubParentGroup": sub_parent_group_list
        })

    if ParentGroupName and not SubParentGroupName:
        for group in sub_parent_item_groups:
            if group.get("ParentGroup") == ParentGroupName:
                return group.get("SubParentGroup")
        return "Not Available"
    
    if ParentGroupName and SubParentGroupName:
        for group in sub_parent_item_groups:
            if group.get("ParentGroup") == ParentGroupName:
                for sub_group in group.get("SubParentGroup"):
                    if sub_group.get("name") == SubParentGroupName:
                        return {
                            "Variants": sub_group.get("Variants"),
                            "image": sub_group.get("image")
                        }
        return "Not Available"
    
    return sub_parent_item_groups




#item details for item group with price 
@frappe.whitelist(allow_guest=True)
def fetch_variants_by_sub_parent_group(SubParentGroupName, price_list="Standard Selling"):
    sub_group = frappe.get_value("Item Group", {"name": SubParentGroupName}, "name")
    
    if sub_group:
        variants = frappe.get_list("Item", filters={"variant_of": sub_group}, fields=["name","stock_uom"])
        variant_list = []

        for variant in variants:
            price = frappe.get_value("Item Price", 
                                     {"item_code": variant.get("name"), "price_list": price_list}, 
                                     "price_list_rate")
            
            variant_list.append({
                "name": variant.get("name"),
               "uom": variant.get("stock_uom"),
                "price": price if price else "Price not available"
            })
        
        return variant_list
    
    return "Sub Parent Group Not Found"







@frappe.whitelist(allow_guest=True)
def fetch_item_price(item_code, price_list="Standard Buying"):
    if not price_list:
        return {"message": "Please specify a price list."}
    
    item_price = frappe.get_value("Item Price", 
                                  {"item_code": item_code, "price_list": price_list}, 
                                  ["price_list_rate"])
    if item_price:
        return {"item_code": item_code, "price_list": price_list, "price": item_price}
    else:
        return {"message": f"Price not available for this item in the {price_list} price list"}
