// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import {Component, onMounted} from "@odoo/owl";
import {registry} from "@web/core/registry";
import {standardWidgetProps} from "@web/views/widgets/standard_widget_props";
import {useService} from "@web/core/utils/hooks";

/**
 * Keep an editor of company settings on the active company.
 *
 * Switching company in the top bar reloads the current action with the same
 * record, which belongs to the previous company: the editor is then opened
 * again for the active company (``action``, the xml id of an action that
 * opens the editor), in place of the current breadcrumb.
 *
 *     <widget name="branding_follow_company" action="module.open_action"/>
 */
export class BrandKitFollowCompany extends Component {
    static template = "base_branding.FollowCompany";
    static props = {...standardWidgetProps, action: String};

    setup() {
        this.action = useService("action");
        this.company = useService("company");
        onMounted(() => {
            const recordCompany = this.props.record.data.company_id;
            const recordCompanyId =
                recordCompany && (recordCompany.id ?? recordCompany[0]);
            if (recordCompanyId && recordCompanyId !== this.company.currentCompany.id) {
                this.action.doAction(this.props.action, {
                    stackPosition: "replaceCurrentAction",
                });
            }
        });
    }
}

registry.category("view_widgets").add("branding_follow_company", {
    component: BrandKitFollowCompany,
    extractProps: ({attrs}) => ({action: attrs.action}),
});
