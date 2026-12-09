# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import fields, models

from .mail_options import EXTERNAL_GROUPS, SOCIAL_FIELDS, _web_url


class ResCompany(models.Model):
    _name = "res.company"
    _inherit = ["res.company", "mail.branding.mixin"]

    branding_mail_footer_scope = fields.Selection(
        [
            ("odoo", "As Odoo: quotations, orders and invoices sent by email"),
            ("external", "Every email to customers and other external recipients"),
        ],
        string="Email footer in",
        default="odoo",
        required=True,
        help="Light emails always have the footer. In other emails Odoo shows it "
        "only in documents sent by email; this option adds it to every "
        "notification sent by a user of the company to an external recipient "
        "(not to emails sent from email templates by automated actions).",
    )
    branding_mail_social_links = fields.Boolean(
        "Social links in emails",
        help="Links to the company's social media accounts in the footer of "
        "emails, as text (they read well in every email client).",
    )
    branding_mail_powered_by = fields.Boolean(
        '"Powered by Odoo" in emails',
        default=True,
        help='Show "Powered by Odoo" at the bottom of emails, as Odoo does.',
    )

    def _branding_mail_values(self, lang=None, record=None):
        """Brand Kit options of the email layouts, or False.

        Layouts call it on ``company``, the only value every email render path
        passes (notifications, templates sent with a layout, encapsulated
        emails), with the ``record`` the email is about when the path has one
        (bridges, e.g. with OCA brand, use it); False (no company) renders
        Odoo's layout unchanged. ``lang`` is the
        language of the render (the recipient's), which the company record
        does not carry.

        sudo: portal and public users render email layouts too (e.g. a
        message posted from the portal) and may not read the company; these
        are display options of the company's own emails.
        """
        if len(self) != 1:
            return False
        company = self.sudo()
        if lang:
            company = company.with_context(lang=lang)
        return company._branding_mail_style_values()

    def _branding_mail_style_values(self):
        """Options of the email layouts of this company."""
        self.ensure_one()
        return {
            **self._branding_mail_owner_values(),
            "footer_external": self.branding_mail_footer_scope == "external",
            "external_groups": EXTERNAL_GROUPS,
            "powered_by": self.branding_mail_powered_by,
            "social": self._branding_mail_social_links()
            if self.branding_mail_social_links
            else [],
        }

    def _branding_mail_identity(self):
        # Odoo's layouts print the company details themselves (``details``
        # False); previews of an unsaved logo embed it.
        return {
            "name": self.name,
            "has_logo": not self.uses_default_logo,
            "logo_url": self._branding_mail_unsaved_image("logo")
            or f"/logo.png?company={self._origin.id or 0}",
            "details": False,
        }

    def _branding_mail_default_header_color(self):
        # Odoo's email header colour (18.0; a button text colour from 19.0).
        return self.email_primary_color

    def _branding_mail_banner_route(self):
        return f"/mail_branding/banner/{self.id}"

    def _branding_mail_social_links(self):
        """(label, url) of the company's social accounts with a web address
        (http or https only: the fields are free text)."""
        self.ensure_one()
        links = []
        for name, label in SOCIAL_FIELDS:
            url = _web_url(self[name])
            if url:
                links.append((label, url))
        return links

    def _branding_mail_powered_by(self):
        """Whether emails of this company show "Powered by Odoo" (Odoo's
        default without a company). sudo: see ``_branding_mail_values``."""
        return not self or self[:1].sudo().branding_mail_powered_by
