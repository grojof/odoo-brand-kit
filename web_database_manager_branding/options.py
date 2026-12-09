# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
"""Options of the database manager branding, read from the server configuration.

These pages run without a database, so nothing can come from a database: the
options are keys of ``[options]`` in ``odoo.conf`` (a restart applies changes).
Each option is validated on its own: an invalid one is ignored and logged, the
others still apply. Nothing here may come from the request.
"""

import base64
import functools
import logging
import os
import re
import stat
import unicodedata
from urllib.parse import urlsplit

from odoo import http
from odoo.tools import config
from odoo.tools.mimetypes import guess_mimetype

_logger = logging.getLogger(__name__)

PREFIX = "web_database_manager_branding_"
KEYS = (
    "enabled",
    "name",
    "logo",
    "favicon",
    "primary_color",
    "message",
    "support_url",
)
NAME_MAX = 64
MESSAGE_MAX = 300
URL_MAX = 300
IMAGE_MAX = 100 * 1024
LOGO_TYPES = ("image/png", "image/jpeg", "image/gif", "image/webp")
FAVICON_TYPES = (*LOGO_TYPES, "image/x-icon")
# libmagic (when python-magic is installed) and Odoo's own table name ICO
# differently.
MIMETYPE_ALIASES = {"image/vnd.microsoft.icon": "image/x-icon"}
TRUE_VALUES = ("1", "true", "yes", "on")

_RX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")
_RX_SUPPORT_URL = re.compile(r"^(https://|mailto:)[^\s<>\"']+$")

_warned = set()


def warn_once(message, *args, key=None, **kwargs):
    """Log a warning once per process and ``key`` (default: the message): a
    page is rendered often."""
    key = key or (message % args if args else message)
    if key in _warned:
        return
    _warned.add(key)
    _logger.warning(message, *args, **kwargs)


def reset_warnings():
    """Forget the warnings already logged (tests)."""
    _warned.clear()


def raw_options():
    """The raw values of the keys (single place tests patch). On 18.0 unknown
    keys are kept as strings, ``True``/``False`` converted to booleans; on 19.0
    they stay strings."""
    return {key: config.get(PREFIX + key) for key in KEYS}


def get_options():
    """Validated options (``{}`` values for missing or invalid ones)."""
    return _parse(raw_options())


def _parse(raw):
    # Cheap: short texts, and image files are cached on (path, mtime, size),
    # failures included; invalid values are logged once. Nothing is read while
    # branding is disabled.
    options = {"enabled": _parse_bool(raw.get("enabled"))}
    if not options["enabled"]:
        return options
    for key, parser in (
        ("name", _parse_name),
        ("logo", functools.partial(_parse_image, types=LOGO_TYPES)),
        ("favicon", functools.partial(_parse_image, types=FAVICON_TYPES)),
        ("primary_color", _parse_color),
        ("message", _parse_message),
        ("support_url", _parse_support_url),
    ):
        value = raw.get(key)
        if value in (None, ""):
            continue
        try:
            options[key] = parser(value)
        except ValueError as error:
            warn_once(
                "Database manager branding: %s%s ignored: %s",
                PREFIX,
                key,
                error,
                key=(key, repr(value), str(error)),
            )
    return options


def _parse_bool(value):
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in TRUE_VALUES


def _text(value):
    if not isinstance(value, str):
        # 18.0 reads ``True``/``False`` as booleans.
        raise ValueError("not a text")
    text = " ".join(value.split())
    if any(unicodedata.category(char) == "Cc" for char in text):
        # lxml refuses control characters: the whole page would fall back.
        raise ValueError("control characters")
    return text


def _parse_name(value):
    name = _text(value)
    if not name or len(name) > NAME_MAX:
        raise ValueError(f"1 to {NAME_MAX} characters")
    return name


def _parse_message(value):
    message = _text(value)
    if len(message) > MESSAGE_MAX:
        raise ValueError(f"at most {MESSAGE_MAX} characters")
    return message


def _parse_color(value):
    color = _text(value)
    if not _RX_COLOR.match(color):
        raise ValueError("a #rrggbb colour")
    return color.lower()


def _parse_support_url(value):
    url = _text(value)
    if len(url) > URL_MAX or not _RX_SUPPORT_URL.match(url):
        raise ValueError("an https:// or mailto: address")
    return url


def _parse_image(value, types):
    """URL usable as ``src``/``href``: an addon static URL as is, or an
    absolute file path embedded as a ``data:`` URI."""
    source = _text(value)
    if _is_static_url(source):
        return source
    if not os.path.isabs(source):
        raise ValueError("an addon static URL or an absolute file path")
    try:
        info = os.stat(source)
    except OSError as error:
        raise ValueError(f"cannot read the file ({error.strerror})") from None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("not a regular file")
    if info.st_size > IMAGE_MAX:
        raise ValueError(f"larger than {IMAGE_MAX // 1024} KiB")
    uri, error = _data_uri(source, info.st_mtime_ns, info.st_size, types)
    if error:
        raise ValueError(error)
    return uri


def _is_static_url(source):
    """An addon static URL (``/<module>/static/...``) of an existing file:
    no scheme, host, query or fragment."""
    parts = urlsplit(source)
    if (
        not source.startswith("/")
        or source.startswith("//")
        or "\\" in source
        or parts.scheme
        or parts.netloc
        or parts.query
        or parts.fragment
    ):
        return False
    path = http.root.get_static_file(source)
    return bool(path) and os.path.isfile(path)


@functools.lru_cache(maxsize=8)
def _data_uri(path, mtime, size, types):
    """``(data URI, None)`` or ``(None, error)``, cached on the file's
    modification time and size (failures too: these pages are public)."""
    # One descriptor: the file checked is the file read (a FIFO swapped in
    # does not block, O_NONBLOCK).
    try:
        descriptor = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
    except OSError as error:
        return None, f"cannot read the file ({error.strerror})"
    with os.fdopen(descriptor, "rb") as image:
        info = os.fstat(image.fileno())
        if not stat.S_ISREG(info.st_mode):
            return None, "not a regular file"
        raw = image.read(IMAGE_MAX + 1)
    if len(raw) > IMAGE_MAX:
        return None, f"larger than {IMAGE_MAX // 1024} KiB"
    mimetype = guess_mimetype(raw, default="")
    mimetype = MIMETYPE_ALIASES.get(mimetype, mimetype)
    if mimetype not in types:
        return None, f"not an image of type {', '.join(types)}"
    return f"data:{mimetype};base64,{base64.b64encode(raw).decode()}", None
