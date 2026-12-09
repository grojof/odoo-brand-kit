# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from contextlib import contextmanager
from unittest.mock import patch

from odoo.tools import config

from odoo.addons.web.controllers.database import Database as WebDatabase

from .. import options

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
ICO = b"\x00\x00\x01\x00" + b"\x00" * 64
SVG = b'<svg xmlns="http://www.w3.org/2000/svg"></svg>'
STATIC_LOGO = "/web/static/img/logo.png"
PRIVACY = (
    "To enhance your experience, some data may be sent to Odoo online services."
    " See our"
)
# Every text of Odoo's templates naming Odoo: the title, the "not protected"
# warning of the list, the master password warning (included in each form),
# the privacy sentence (kept) and the moved-or-copied help.
ODOO_TEXTS = {
    "Odoo",
    "Warning, your Odoo database manager is not protected.",
    "Warning, your Odoo database manager is not protected. To secure it, we have"
    " generated the following master password for it:",
    PRIVACY,
    "In order to avoid conflicts between databases, Odoo needs to know if this"
    " database was moved or copied.",
}


def raw(**values):
    """Raw options as read from the configuration file."""
    return {key: values.get(key) for key in options.KEYS}


@contextmanager
def configured(**values):
    with patch.object(options, "raw_options", return_value=raw(**values)):
        yield


@contextmanager
def instance(databases=("devlab_test",), list_db=True, insecure=False):
    """What Odoo's page reads about the instance, without touching any real
    database: the list, its compatibility, ``list_db`` and the master password."""
    with (
        patch("odoo.http.db_list", return_value=list(databases)),
        patch("odoo.service.db.list_db_incompatible", return_value=[]),
        patch.dict(config.options, {"list_db": list_db}),
        patch.object(config, "verify_admin_password", return_value=insecure),
    ):
        yield


def render_stock(databases=("devlab_test",), list_db=True, insecure=False, **values):
    """Odoo's own page (core controller), as rendered for a request."""
    with instance(databases, list_db, insecure):
        return WebDatabase()._render_template(**values)


def odoo_texts(root):
    """Normalised texts of ``root`` that name Odoo."""
    return {
        " ".join(text.split())
        for text in root.xpath("//text()")
        if "Odoo" in text and text.strip()
    }
