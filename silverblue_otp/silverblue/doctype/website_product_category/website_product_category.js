frappe.ui.form.on("Website Product Category", {
    onload: function(frm) {
        // Apply a filter on the item_group field
        frm.set_query("item_group", function() {
            return {
                filters: {
                    "is_group": 0  // Only show Item Groups where is_group is 0 (not a parent)
                }
            };
        });
    },
    
    item_group: function(frm) {
        if (frm.doc.item_group) {
            // Fetch the name of the Item Group when it is selected and set it in the item_group_name field
            frappe.model.get_value("Item Group", frm.doc.item_group, "name", (r) => {
                if (r && r.name) {
                    frm.set_value('item_group_name', r.name);  // Set the name in item_group_name field
                }
            });
        }
    }
});
