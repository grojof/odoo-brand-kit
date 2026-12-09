# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import io
import re

from lxml import html as lxml_html
from markupsafe import Markup
from PIL import Image

from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase, new_test_user, tagged
from odoo.tools import html2plaintext

from odoo.addons.mail.models.mail_mail import _UNFOLLOW_REGEX

# "Powered by Odoo" link, whatever the language of the email.
POWERED_BY = "utm_source=db&amp;utm_medium=email"
POWERED_BY_AUTH = "utm_medium=auth"
UNFOLLOW = '<span id="mail_unfollow">'
# Layouts with the options, and variants of Odoo built on them.
LAYOUTS = (
    "mail.mail_notification_layout",
    "mail.mail_notification_light",
    "mail.mail_notification_layout_with_responsible_signature",
    "mail.mail_notification_invite",
)


@tagged("post_install", "-at_install")
class TestMailLayout(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, mail_notify_force_send=False))
        cls.company = cls.env.company
        # Odoo shows the logo in emails only when it is not its default one.
        logo = io.BytesIO()
        Image.new("RGB", (90, 30), "red").save(logo, "PNG")
        cls.company.write(
            {
                "email": "info@example.com",
                "phone": "+00 000 000 000",
                "logo": base64.b64encode(logo.getvalue()),
            }
        )
        cls.customer = cls.env["res.partner"].create(
            {"name": "Jane Doe", "email": "jane@example.com"}
        )
        cls.record = cls.env["res.partner"].create(
            {"name": "Sample record", "company_id": cls.company.id}
        )

    # Helpers ----------------------------------------------------------------

    def _post(self, layout, **context):
        """Body of the email of a message posted with ``layout`` (chatter)."""
        message = self.record.with_context(**context).message_post(
            body=Markup("<p>Hello</p>"),
            partner_ids=self.customer.ids,
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
            email_layout_xmlid=layout,
        )
        mail = self.env["mail.mail"].search([("mail_message_id", "=", message.id)])
        self.assertEqual(len(mail), 1)
        return mail.body_html

    def _encapsulate(self, env=None):
        """Body of an encapsulated light email (security alerts, digests…)."""
        env = env or self.env
        return env["mail.render.mixin"]._render_encapsulate(
            "mail.mail_notification_light",
            Markup("<p>Hello</p>"),
            add_context={
                "message": env["mail.message"]
                .sudo()
                .new({"body": "<p>Hello</p>", "record_name": "Account"}),
                "model_description": "Account",
                "company": self.company,
            },
        )

    def _powered_by_line(self, body):
        return re.search(rf"{POWERED_BY}.*?{UNFOLLOW}", body, re.DOTALL)

    # Defaults: Odoo's layouts -----------------------------------------------

    def test_defaults_render_odoo_layouts(self):
        for body in (
            self._post("mail.mail_notification_light"),
            self._post(
                "mail.mail_notification_layout", email_notification_force_footer=True
            ),
        ):
            self.assertTrue(self._powered_by_line(body), "Powered by and unfollow")
            self.assertEqual(body.count(UNFOLLOW), 1)
            self.assertNotIn("bgcolor", body)
        light = self._post("mail.mail_notification_light")
        self.assertIn("height: 48px;", light)

    def test_variants_keep_one_unfollow_link(self):
        """Odoo's unfollow handling expects one link: variants built on the
        layouts (and the moved link) keep exactly one."""
        for xmlid in LAYOUTS:
            arch = self.env.ref(xmlid).get_combined_arch()
            self.assertEqual(arch.count('id="mail_unfollow"'), 1, xmlid)

    # Options ------------------------------------------------------------------

    def test_powered_by_hidden(self):
        self.company.branding_mail_powered_by = False
        for body in (
            self._post("mail.mail_notification_light"),
            self._post(
                "mail.mail_notification_layout", email_notification_force_footer=True
            ),
        ):
            self.assertNotIn(POWERED_BY, body)
            self.assertEqual(body.count(UNFOLLOW), 1)
            unfollow = re.search(r'<span id="mail_unfollow">(.*?)</span>', body, re.S)
            self.assertNotIn("|", unfollow.group(1), "no leading separator")
            # Odoo strips the link for recipients who do not follow the record.
            self.assertNotIn(UNFOLLOW, re.sub(_UNFOLLOW_REGEX, "", body))

    def test_footer_text(self):
        self.company.branding_mail_footer = "<p>Registered in Nowhere, no. 123</p>"
        self.assertIn(
            "Registered in Nowhere", self._post("mail.mail_notification_light")
        )
        self.assertIn(
            "Registered in Nowhere",
            self._post(
                "mail.mail_notification_layout", email_notification_force_footer=True
            ),
        )
        # Like Odoo's footer: none in notifications without it.
        self.assertNotIn(
            "Registered in Nowhere", self._post("mail.mail_notification_layout")
        )

    def test_footer_for_external_recipients(self):
        """Option: the footer in every notification to an external recipient,
        not to internal users; Odoo's behaviour by default."""
        self.company.branding_mail_footer = "<p>Registered in Nowhere</p>"
        self.assertNotIn(
            "Registered in Nowhere", self._post("mail.mail_notification_layout")
        )
        self.company.branding_mail_footer_scope = "external"
        self.assertIn(
            "Registered in Nowhere", self._post("mail.mail_notification_layout")
        )
        colleague = new_test_user(
            self.env, "branding_colleague", email="colleague@example.com"
        )
        colleague.notification_type = "email"
        message = self.record.message_post(
            body=Markup("<p>Hello</p>"),
            partner_ids=colleague.partner_id.ids,
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
        )
        mail = self.env["mail.mail"].search([("mail_message_id", "=", message.id)])
        self.assertEqual(len(mail), 1)
        self.assertNotIn("Registered in Nowhere", mail.body_html)

    def test_social_links(self):
        """Text links to the company's social accounts; web addresses only."""
        self.company.write(
            {
                "social_facebook": "https://facebook.example/acme",
                "social_linkedin": "javascript:alert(1)",
                "social_github": " http://github.example/acme ",
            }
        )
        self.assertNotIn("facebook.example", self._post("mail.mail_notification_light"))
        self.company.branding_mail_social_links = True
        body = self._post("mail.mail_notification_light")
        self.assertIn('href="https://facebook.example/acme"', body)
        self.assertIn('href="http://github.example/acme"', body)
        self.assertNotIn("javascript:", body)
        self.assertLess(body.index(">Facebook<"), body.index(">GitHub<"))

    def _png(self, size=(600, 120), color="navy"):
        raw = io.BytesIO()
        Image.new("RGB", size, color).save(raw, "PNG")
        return base64.b64encode(raw.getvalue())

    def test_banner_validation(self):
        bad = {
            "an SVG": base64.b64encode(b'<svg xmlns="http://www.w3.org/2000/svg"/>'),
            "HTML": base64.b64encode(b"<html><script>alert(1)</script></html>"),
            "too wide": self._png(size=(1900, 100)),
        }
        for what, value in bad.items():
            with self.assertRaises(ValidationError, msg=what):
                self.company.branding_mail_banner = value
        for url in ("javascript:alert(1)", "www.example.com", "ftp://example.com"):
            with self.assertRaises(ValidationError, msg=url):
                self.company.write(
                    {
                        "branding_mail_banner": self._png(),
                        "branding_mail_banner_url": url,
                    }
                )

    def test_banner_in_emails(self):
        self.company.branding_mail_banner = self._png()
        version = self.company.branding_mail_banner_version
        self.assertTrue(version)
        src = f"/mail_branding/banner/{self.company.id}?v={version}"
        light = self._post("mail.mail_notification_light")
        self.assertIn(src, light)
        self.assertLess(light.index("logo.png"), light.index(src), "after the logo")
        # Notifications: only where Odoo shows a header (a button to the record).
        self.assertNotIn(src, self._post("mail.mail_notification_layout"))
        # Linked only with a link.
        self.assertNotIn("&#8203;", light)
        self.company.branding_mail_banner_url = "https://example.com/offer"
        light = self._post("mail.mail_notification_light")
        self.assertIn('href="https://example.com/offer"', light)
        self.company.branding_mail_banner = self._png(color="red")
        self.assertNotEqual(self.company.branding_mail_banner_version, version)

    def test_plain_text_version(self):
        """The plain-text version Odoo sends with every email (built from the
        whole HTML) stays readable with every option on."""
        self.company.write(
            {
                "branding_mail_header_style": "band",
                "branding_mail_banner": self._png(),
                "branding_mail_banner_url": "https://example.com/offer",
                "branding_mail_footer": "<p>Registered in Nowhere</p>",
                "branding_mail_powered_by": False,
                "branding_mail_social_links": True,
                "social_linkedin": "https://linkedin.example/acme",
            }
        )
        message = self.record.message_post(
            body=Markup("<p>Hello</p>"),
            partner_ids=self.customer.ids,
            message_type="comment",
            subtype_xmlid="mail.mt_comment",
            email_layout_xmlid="mail.mail_notification_light",
        )
        mail = self.env["mail.mail"].search([("mail_message_id", "=", message.id)])
        # The steps of mail.mail._prepare_outgoing_list.
        body = mail._personalize_outgoing_body(mail._prepare_outgoing_body())
        text = html2plaintext(body)
        self.assertIn("Registered in Nowhere", text)
        self.assertIn("LinkedIn [", text)
        self.assertNotIn("None [", text, "a link without text")
        self.assertNotIn("odoo.com", text)
        self.assertIn("https://example.com/offer", text)
        self.assertIn("https://linkedin.example/acme", text)

    def test_header_band_light(self):
        self.company.write(
            {
                "branding_mail_header_style": "band",
                "email_primary_color": "#112233",
                "branding_mail_logo_height": 64,
            }
        )
        body = self._post("mail.mail_notification_light")
        self.assertIn('bgcolor="#112233"', body)
        self.assertIn("color: #ffffff;", body, "readable text on a dark band")
        self.assertIn("height: 64px;", body)

    def test_header_logo_keeps_odoo_light_header(self):
        """Logo: light emails keep Odoo's header, which has the logo (emails
        with a button: see the email editor tests)."""
        self.company.write(
            {"branding_mail_header_style": "logo", "email_primary_color": "#112233"}
        )
        light = self._post("mail.mail_notification_light")
        self.assertNotIn("bgcolor", light)
        self.assertIn(f"/logo.png?company={self.company.id}", light)

    def test_footer_logo(self):
        """Logo in the footer: above the contact details, in both layouts."""
        logo = f"/logo.png?company={self.company.id}"
        layout = "mail.mail_notification_layout"
        self.assertNotIn(logo, self._post(layout, email_notification_force_footer=True))
        self.company.branding_mail_footer_logo = True
        body = self._post(layout, email_notification_force_footer=True)
        self.assertIn(logo, body)
        self.assertLess(body.index(logo), body.index("info@example.com"))
        light = self._post("mail.mail_notification_light")
        self.assertEqual(light.count(logo), 2, "header and footer")

    def test_own_header_colour(self):
        self.company.write(
            {
                "branding_mail_header_style": "band",
                "email_primary_color": "#112233",
                "branding_mail_header_color": "#AA0000",
            }
        )
        body = self._post("mail.mail_notification_light")
        self.assertIn('bgcolor="#aa0000"', body)
        with self.assertRaises(ValidationError):
            self.company.branding_mail_header_color = "red; } body {"

    def test_invalid_header_colour_does_not_block_emails(self):
        self.company.write(
            {
                "branding_mail_header_style": "band",
                "email_primary_color": "not a colour",
            }
        )
        with self.assertLogs(
            "odoo.addons.mail_branding.models.mail_branding_mixin", "WARNING"
        ):
            body = self._post("mail.mail_notification_light")
        self.assertIn('bgcolor="#000000"', body)

    def test_logo_height_range(self):
        with self.assertRaises(ValidationError):
            self.company.branding_mail_logo_height = 500

    # Render paths -------------------------------------------------------------

    def test_encapsulated_email_as_portal_user(self):
        """Portal and public users render layouts too (sudo resolver)."""
        self.company.branding_mail_footer = "<p>Legal notice</p>"
        portal = new_test_user(self.env, "branding_portal", groups="base.group_portal")
        body = self._encapsulate(self.env(user=portal))
        self.assertIn("Legal notice", body)

    def test_template_sent_in_recipient_language(self):
        """Templates sent with a layout render in the recipient's language,
        which the company record of the values does not carry."""
        self.env["res.lang"]._activate_lang("fr_FR")
        self.company.branding_mail_footer = "<p>Legal notice</p>"
        self.company.update_field_translations(
            "branding_mail_footer", {"fr_FR": {"Legal notice": "Mention légale"}}
        )
        self.record.lang = "fr_FR"
        template = self.env["mail.template"].create(
            {
                "name": "Brand Kit test",
                "model_id": self.env.ref("base.model_res_partner").id,
                "subject": "Test",
                "body_html": "<p>Bonjour</p>",
                "email_to": "jane@example.com",
                "lang": "{{ object.lang }}",
            }
        )
        mail_id = template.send_mail(
            self.record.id, email_layout_xmlid="mail.mail_notification_light"
        )
        body = self.env["mail.mail"].browse(mail_id).body_html
        self.assertIn("Mention légale", body)
        self.assertNotIn("Legal notice", body)

    def test_record_without_company(self):
        """No company in the values: Odoo's layout unchanged."""
        self.company.branding_mail_powered_by = False
        body = self.env["ir.qweb"]._render(
            "mail.mail_notification_light",
            {
                "company": self.env["res.company"],
                "message": self.env["mail.message"].new({"body": "<p>Hi</p>"}),
                "model_description": "Account",
            },
            minimal_qcontext=True,
        )
        self.assertTrue(self._powered_by_line(body))

    def test_company_value_that_is_not_a_company(self):
        """Modules may pass another record as ``company`` (OCA mail_brand puts
        a brand's partner there): Brand Kit does not ask it for options. (Odoo's
        own layouts read company fields too: the light layout and the footer
        fail with a partner, whatever Brand Kit does.)"""
        body = self.env["ir.qweb"]._render(
            "mail.mail_notification_layout",
            {
                "company": self.customer,
                "message": self.env["mail.message"].new({"body": "<p>Hi</p>"}),
                "is_html_empty": lambda value: not value,
            },
            minimal_qcontext=True,
        )
        self.assertIn("<p>Hi</p>", body)

    def test_options_receive_the_record(self):
        """Bridges (e.g. with OCA brand) read the record the email is about."""
        Company = type(self.env["res.company"])
        original = Company._branding_mail_values
        seen = []

        def values(company, lang=None, record=None):
            seen.append(record)
            return original(company, lang, record)

        self.patch(Company, "_branding_mail_values", values)
        self._post("mail.mail_notification_light")
        self.assertIn(self.record, [r for r in seen if r], "record passed")

    # Account emails (auth_signup) -------------------------------------------

    def test_account_emails_powered_by(self):
        user = new_test_user(self.env, "branding_user", email="user@example.com")

        def render(xmlid):
            return self.env["mail.render.mixin"]._render_template(
                self.env.ref(xmlid) if xmlid.endswith("email") else xmlid,
                "res.users",
                user.ids,
                engine="qweb_view",
                add_context=user._prepare_new_device_notice_values()
                if xmlid.endswith("device")
                else None,
            )[user.id]

        emails = (
            "auth_signup.reset_password_email",
            "auth_signup.alert_login_new_device",
        )
        for xmlid in emails:
            self.assertIn(POWERED_BY_AUTH, render(xmlid), xmlid)
        self.company.branding_mail_powered_by = False
        for xmlid in emails:
            body = render(xmlid)
            self.assertNotIn(POWERED_BY_AUTH, body, xmlid)
            # The rest of the email is still there.
            self.assertTrue(lxml_html.fromstring(body).xpath("//table"), xmlid)
