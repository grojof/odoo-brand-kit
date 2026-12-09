# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Other modules that change the same parts of emails.

Checks of installed modules (OCA and Odoo) whose behaviour the editor cannot
show or override, written as plain sentences for the editor.
"""

KNOWN_MODULES = (
    "mail_debrand",
    "mail_brand",
    "mail_layout_force",
    "mail_show_follower",
    "account_peppol",
)


def _installed(env, names):
    modules = (
        env["ir.module.module"]
        .sudo()
        .search([("name", "in", list(names)), ("state", "=", "installed")])
    )
    return set(modules.mapped("name"))


ROOT_LAYOUTS = ("mail.mail_notification_layout", "mail.mail_notification_light")
# Modules whose extensions of the layouts are known (warned about by name, or
# harmless with Brand Kit's options).
KNOWN_EXTENSION_MODULES = {
    "mail_branding",
    "mail_branding_brand",
    "mail_brand",
    "hr_recruitment",
    "mail_notification_with_history",
}


def _layout_views(env):
    """Odoo's two email layouts and every variant built on them."""
    View = env["ir.ui.view"].sudo()
    roots = View
    for xmlid in ROOT_LAYOUTS:
        roots |= env.ref(xmlid, raise_if_not_found=False) or View
    family = todo = roots
    while todo:
        children = View.search(
            [("inherit_id", "in", todo.ids), ("mode", "=", "primary")]
        )
        todo = children - family
        family |= children
    return family


def layout_warnings(env):
    """Customisations of the email layouts the options may not account for."""
    warnings = []
    family = _layout_views(env)
    names = family.get_external_id()
    extensions = (
        env["ir.ui.view"]
        .sudo()
        .search([("inherit_id", "in", family.ids), ("mode", "=", "extension")])
    )
    extension_ids = extensions.get_external_id()
    unknown = []
    for view in extensions:
        xmlid = extension_ids.get(view.id)
        if not xmlid:
            unknown.append(env._("%s (created in the database)", view.name))
        elif xmlid.split(".")[0] not in KNOWN_EXTENSION_MODULES:
            unknown.append(xmlid)
        elif xmlid.startswith("hr_recruitment."):
            warnings.append(
                env._(
                    "Recruitment (hr_recruitment) makes the background around light "
                    "emails white."
                )
            )
    if unknown:
        warnings.append(
            env._(
                "Other modules change Odoo's email layouts and may change how these "
                "options look: %s.",
                ", ".join(sorted(unknown)),
            )
        )
    for view in family.filtered("arch_updated"):
        xmlid = names.get(view.id) or view.name
        module, _dot, name = xmlid.partition(".")
        data = (
            env["ir.model.data"]
            .sudo()
            .search([("module", "=", module), ("name", "=", name)], limit=1)
        )
        if data.noupdate:
            warnings.append(
                env._(
                    "The email layout %s was edited in the database and Odoo's "
                    "updates no longer reach it: Brand Kit's options depend on its "
                    "structure.",
                    xmlid,
                )
            )
        else:
            warnings.append(
                env._(
                    "The email layout %s was edited in the database: the edit is lost "
                    "the next time its module is updated.",
                    xmlid,
                )
            )
    return warnings


def mail_warnings(editor):
    """Warnings about installed modules for the email ``editor``."""
    env = editor.env
    installed = _installed(env, KNOWN_MODULES)
    warnings = []
    if "mail_debrand" in installed:
        warnings.append(
            env._(
                '"Debrand emails" (mail_debrand) removes "Powered by Odoo" and every '
                "link to odoo.com when emails are sent, whatever the option here."
            )
        )
        own_links = [
            str(editor.branding_mail_footer or ""),
            editor.company_id.website or "",
            editor.branding_mail_banner_url or "",
            *(
                url
                for _label, url in (
                    editor._branding_social_links()
                    if editor.branding_mail_social_links
                    else []
                )
            ),
        ]
        if any("odoo.com" in link for link in own_links):
            warnings.append(
                env._(
                    "Links to an odoo.com address (footer text, banner, social links "
                    "or company website) are removed by mail_debrand too, the "
                    "banner with its link."
                )
            )
    if "mail_brand" in installed:
        warnings.append(
            env._(
                '"Mail brand" (mail_brand) replaces the logo of light emails: the '
                "logo height does not apply to them."
            )
        )
    if "mail_layout_force" in installed:
        mappings = env["email.layout.mapping"].sudo().search([])
        if mappings:
            warnings.append(
                env._(
                    '"Force email layout" (mail_layout_force) sends some emails with '
                    "another layout (%s): only Odoo's layouts get these options.",
                    ", ".join(
                        sorted(
                            set(mappings.substitute_layout_id.mapped("display_name"))
                        )
                    ),
                )
            )
    if "mail_show_follower" in installed:
        warnings.append(
            env._(
                '"Show followers" (mail_show_follower) adds a box with the recipients '
                "at the top of emails, not shown in the preview."
            )
        )
    if "account_peppol" in installed and not editor.branding_mail_powered_by:
        warnings.append(
            env._(
                "Invoices sent through Peppol keep the Peppol notice of Odoo under "
                "the signature."
            )
        )
    warnings += layout_warnings(env)
    return warnings
