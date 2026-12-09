# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from markupsafe import Markup, escape

from odoo import api, fields, models

from . import compatibility
from .mail_options import MAIL_FIELDS

SAMPLES = [
    ("document", "Document sent to a customer"),
    ("notification", "Notification of a record"),
    ("light", "Light email"),
]


class MailEditor(models.TransientModel):
    """Email options of a company, with a preview of fictitious emails.

    The options are the company's (related fields): nothing is written before
    the form is saved. The preview renders Odoo's own layouts, as when an
    email is sent, with an in-memory copy of the company holding the unsaved
    values and fictitious messages: no record is created or changed.
    """

    _name = "mail.branding.editor"
    _description = "Brand Kit email editor"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        readonly=True,
        ondelete="cascade",
        default=lambda self: self.env.company,
    )
    logo = fields.Binary(related="company_id.logo", readonly=False)
    email_primary_color = fields.Char(
        related="company_id.email_primary_color", readonly=False
    )
    branding_mail_header_color = fields.Char(
        related="company_id.branding_mail_header_color", readonly=False
    )
    email_secondary_color = fields.Char(
        related="company_id.email_secondary_color", readonly=False
    )
    branding_mail_header_style = fields.Selection(
        related="company_id.branding_mail_header_style", readonly=False
    )
    branding_mail_footer_logo = fields.Boolean(
        related="company_id.branding_mail_footer_logo", readonly=False
    )
    branding_mail_logo_height = fields.Integer(
        related="company_id.branding_mail_logo_height", readonly=False
    )
    branding_mail_footer = fields.Html(
        related="company_id.branding_mail_footer", readonly=False
    )
    branding_mail_footer_scope = fields.Selection(
        related="company_id.branding_mail_footer_scope", readonly=False
    )
    branding_mail_banner = fields.Binary(
        related="company_id.branding_mail_banner", readonly=False
    )
    branding_mail_banner_url = fields.Char(
        related="company_id.branding_mail_banner_url", readonly=False
    )
    branding_mail_social_links = fields.Boolean(
        related="company_id.branding_mail_social_links", readonly=False
    )
    social_facebook = fields.Char(related="company_id.social_facebook", readonly=False)
    social_linkedin = fields.Char(related="company_id.social_linkedin", readonly=False)
    social_instagram = fields.Char(
        related="company_id.social_instagram", readonly=False
    )
    social_twitter = fields.Char(related="company_id.social_twitter", readonly=False)
    social_youtube = fields.Char(related="company_id.social_youtube", readonly=False)
    social_tiktok = fields.Char(related="company_id.social_tiktok", readonly=False)
    social_github = fields.Char(related="company_id.social_github", readonly=False)
    branding_mail_powered_by = fields.Boolean(
        related="company_id.branding_mail_powered_by", readonly=False
    )
    sample = fields.Selection(
        SAMPLES, string="Example", required=True, default="document"
    )
    preview = fields.Html(compute="_compute_preview", sanitize=False)
    compatibility = fields.Text(compute="_compute_compatibility")
    # Colours of the applied Brand Kit theme, for the "Theme colours" button.
    # Defaults, not computes: see base.document.layout in report_branding.
    branding_theme_primary = fields.Char(
        readonly=True, default=lambda self: self._default_branding_theme_colors()[0]
    )
    branding_theme_secondary = fields.Char(
        readonly=True, default=lambda self: self._default_branding_theme_colors()[1]
    )

    def _compute_display_name(self):
        for editor in self:
            editor.display_name = self.env._("Emails")

    @api.model
    def _default_branding_theme_colors(self):
        return self.env["base.branding"]._theme_colors()

    @api.model
    def action_open_editor(self):
        """Open the editor on the active company, as an existing record.

        The record of this user for this company is reused while it exists, so
        entering the editor again creates nothing new. Wizard records are
        deleted an hour after their last write (Odoo's auto-vacuum): a reused
        record is refreshed, which also restarts that delay.
        """
        company = self.env.company
        editor = self.search(
            [("create_uid", "=", self.env.uid), ("company_id", "=", company.id)],
            order="id desc",
            limit=1,
        )
        if editor:
            editor._branding_refresh_editor()
        else:
            editor = self.create({"company_id": company.id})
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "mail_branding.mail_editor_action"
        )
        action["res_id"] = editor.id
        return action

    def _branding_refresh_editor(self):
        """Refresh the values stored on the wizard (related fields always
        read the company): the colours of the theme applied since."""
        self.ensure_one()
        primary, secondary = self._default_branding_theme_colors()
        self.write(
            {"branding_theme_primary": primary, "branding_theme_secondary": secondary}
        )

    @api.depends("company_id", "sample", *MAIL_FIELDS)
    def _compute_preview(self):
        for editor in self:
            editor.preview = editor._render_sample()

    def _branding_social_links(self):
        """Social links of the editor's (unsaved) values, as in emails."""
        return self._preview_company()._branding_mail_social_links()

    @api.depends("company_id", *MAIL_FIELDS)
    def _compute_compatibility(self):
        for editor in self:
            editor.compatibility = "\n".join(compatibility.mail_warnings(editor))

    # Preview ---------------------------------------------------------------

    def _sample_values(self):
        """Fictitious email of the chosen example (texts in the user's language)."""
        _ = self.env._
        customer = "Jane Doe"
        if self.sample == "notification":
            return {
                "layout": "mail.mail_notification_layout",
                "context": {},
                "model_description": _("Task"),
                "record_name": _("Website redesign"),
                "button": _("View Task"),
                "body": Markup("<p>%s</p>")
                % _("The deadline of this task moved to next Friday."),
            }
        if self.sample == "light":
            return {
                "layout": "mail.mail_notification_light",
                "context": {},
                "model_description": _("Appointment"),
                "record_name": _("Meeting with %s", customer),
                "button": _("View Appointment"),
                "body": Markup("<p>%s</p><p>%s</p>")
                % (
                    _("Hello %s,", customer),
                    _("Your appointment is confirmed for Monday at 10:00."),
                ),
            }
        # Sales, purchase and invoice emails: Odoo's layout with its footer.
        return {
            "layout": "mail.mail_notification_layout",
            "context": {"email_notification_allow_footer": True},
            "model_description": _("Quotation"),
            "record_name": "S00042",
            "button": _("View Quotation"),
            "body": Markup("<p>%s</p><p>%s</p><p>%s</p>")
            % (
                _("Hello %s,", customer),
                _("Your quotation S00042 amounting to $ 1,250.00 is ready for review."),
                _("Do not hesitate to contact us if you have any questions."),
            ),
        }

    def _preview_company(self):
        """In-memory copy of the company with the editor's (unsaved) values."""
        # bin_size: the banner itself, not its size as the web client reads it.
        editor = self.with_context(bin_size=False)
        return self.env["res.company"].new(
            {name: editor[name] for name in MAIL_FIELDS}, origin=self.company_id
        )

    def _render_sample(self, record=None):
        """HTML of the example email, as sent: layout and outgoing processing.

        ``record``: an (in-memory) record the email is about, for bridges
        whose options depend on it (e.g. its brand); none by default.

        Odoo's own steps, without what writes or depends on real records: the
        message, its recipients group and the outgoing email are in-memory
        records, the author's signature is fictitious, and tracking values
        are not searched.
        """
        self.ensure_one()
        if not self.company_id:
            return False
        sample = self._sample_values()
        lang = self.env.lang
        company = self._preview_company()
        thread = self.env["mail.thread"].with_context(lang=lang, **sample["context"])
        msg_vals = {
            # The author must be an internal user for Odoo's footer to show.
            "author_id": self.env.user.partner_id.id,
            "email_add_signature": True,
            "email_layout_xmlid": sample["layout"],
            "record_name": sample["record_name"],
            "subtype_id": self.env["ir.model.data"]._xmlid_to_res_id("mail.mt_comment"),
            "tracking_value_ids": [],
        }
        message = self.env["mail.message"].new(
            {"body": sample["body"], "record_name": sample["record_name"]}
        )
        values = thread._notify_by_email_prepare_rendering_context(
            message,
            msg_vals=msg_vals,
            model_description=sample["model_description"],
            force_email_company=company,
            force_email_lang=lang,
        )
        values["signature"] = Markup("<p>--<br/>Alex Smith</p>")
        if record is not None:
            values["record"] = record
        recipients_group = {
            "active": True,
            "actions": [],
            "button_access": {"url": "#", "title": sample["button"]},
            "has_button_access": True,
            "notification_group_name": "customer",
            "recipients": [],
        }
        body = thread._notify_by_email_render_layout(
            message, recipients_group, msg_vals=msg_vals, render_values=values
        )
        mail = self.env["mail.mail"].new({"body_html": body, "body": sample["body"]})
        body = mail._personalize_outgoing_body(mail._prepare_outgoing_body())
        # Odoo's layouts print ``company.id``: the id of the in-memory copy.
        # An unsaved logo is embedded, as in the header band.
        return Markup(body).replace(
            escape(f"/logo.png?company={company.id}"),
            company._branding_mail_unsaved_image("logo")
            or escape(f"/logo.png?company={self.company_id.id}"),
        )
