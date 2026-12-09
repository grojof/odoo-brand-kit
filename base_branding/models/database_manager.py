# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Status of the instance's database manager, for Settings > Brand Kit.

The database selector and manager run without a database: they are configured in
the server configuration file, never here. This reads that configuration (no
value of the filter, no database name, path or password is ever returned) and
the state of the optional ``web_database_manager_branding`` module, without
importing it (it may not be on the addons path).
"""

import sys

from odoo import conf
from odoo.modules.module import get_module_path
from odoo.tools import config

MODULE = "web_database_manager_branding"
# Same key and truth values as the module (a test compares them).
ENABLED_KEY = f"{MODULE}_enabled"
TRUE_VALUES = ("1", "true", "yes", "on")

# Master password check per stored value: PBKDF2 takes about 0.4 s.
_insecure_cache = {}


def manager_enabled():
    return bool(config["list_db"])


def restriction():
    """How the instance restricts its databases: ``filter``, ``name`` or
    ``none`` (never the values)."""
    if config.get("dbfilter"):
        return "filter"
    if config.get("db_name"):
        return "name"
    return "none"


def proxy_mode():
    return bool(config.get("proxy_mode"))


def default_master_password():
    """Whether the master password is still Odoo's default (``admin``), as the
    database manager itself warns publicly while it is enabled."""
    stored = config.get("admin_passwd")
    if stored not in _insecure_cache:
        _insecure_cache[stored] = bool(config.verify_admin_password("admin"))
    return _insecure_cache[stored]


def server_wide_modules():
    """Single place to change for 19.0 (``config["server_wide_modules"]``)."""
    return list(conf.server_wide_modules or [])


def module_state():
    """State of the branding module for this worker process."""
    if not get_module_path(MODULE, display_warning=False):
        return "missing"
    if MODULE not in server_wide_modules():
        return "available"
    if f"odoo.addons.{MODULE}" not in sys.modules:
        return "not_loaded"
    enabled = config.get(ENABLED_KEY)
    if not isinstance(enabled, bool):
        enabled = str(enabled or "").strip().lower() in TRUE_VALUES
    return "enabled" if enabled else "disabled"


def snippet(values):
    """Lines for ``odoo.conf`` from the applied theme's ``values`` (name,
    primary colour); no inline comments (Odoo would read them as values)."""
    lines = [
        "[options]",
        "; add web_database_manager_branding to any server_wide_modules you have",
        f"server_wide_modules = base,web,{MODULE}",
        f"{ENABLED_KEY} = True",
    ]
    name = " ".join(str(values.get("name") or "").split())
    # 18.0 reads True/False as booleans, which the module ignores as a name.
    if name and name.lower() not in ("true", "false"):
        lines.append(f"{MODULE}_name = {name}")
    if values.get("primary_color"):
        lines.append(f"{MODULE}_primary_color = {values['primary_color']}")
    lines += [
        f"; {MODULE}_logo = /absolute/path/to/logo.png",
        f"; {MODULE}_message = A line under the logo",
        f"; {MODULE}_support_url = mailto:support@example.com",
    ]
    return "\n".join(lines)
