# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Constants and helpers of the email options (no models)."""

from urllib.parse import urlparse

# Odoo serves the email logo (``/logo.png``) 180 pixels wide at most.
LOGO_HEIGHT_RANGE = (16, 96)
# Email banner: PNG or JPEG, small enough for every recipient.
MAX_BANNER_SIZE = 512 * 1024
MAX_BANNER_WIDTH = 1800
# Height of the logo in Odoo's light email layout.
DEFAULT_LOGO_HEIGHT = 48
# Email options of the company, edited in the email editor (the logo is the
# company's, also in documents).
MAIL_FIELDS = (
    "logo",
    "email_primary_color",
    "branding_mail_header_color",
    "email_secondary_color",
    "branding_mail_header_style",
    "branding_mail_footer_logo",
    "branding_mail_logo_height",
    "branding_mail_footer",
    "branding_mail_footer_scope",
    "branding_mail_powered_by",
    "branding_mail_social_links",
    "branding_mail_banner",
    "branding_mail_banner_url",
    "social_facebook",
    "social_linkedin",
    "social_instagram",
    "social_twitter",
    "social_youtube",
    "social_tiktok",
    "social_github",
)
# Odoo's social media accounts of the company (social_media), as text links.
SOCIAL_FIELDS = (
    ("social_facebook", "Facebook"),
    ("social_linkedin", "LinkedIn"),
    ("social_instagram", "Instagram"),
    ("social_twitter", "X"),
    ("social_youtube", "YouTube"),
    ("social_tiktok", "TikTok"),
    ("social_github", "GitHub"),
)
# Recipient groups of Odoo's notifications that are not internal users
# (mail.thread and portal ``_notify_get_recipients_groups``).
EXTERNAL_GROUPS = ("portal", "portal_customer", "follower", "customer")


def _web_url(value):
    """``value`` stripped when it is an http(s) web address, else False."""
    value = (value or "").strip()
    parsed = urlparse(value)
    return value if parsed.scheme in ("http", "https") and parsed.netloc else False
