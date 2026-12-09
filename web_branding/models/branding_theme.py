# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import base64
import json

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

from odoo.addons.base_branding.models import image_utils
from odoo.addons.base_branding.models.color_utils import (
    AA_LARGE,
    AA_NORMAL,
    contrast_ratio,
    normalize_hex,
)

from . import compatibility, tokens

ACTIVE_THEME_PARAM = "web_branding.active_theme_id"
JSON_SCHEMA_VERSION = 1


def _token(key, scheme):
    token = next(t for t in tokens.TOKENS if t.key == key)
    label = f"{token.label} ({'dark' if scheme == 'dark' else 'light'})"
    if scheme == "light":
        return fields.Char(string=label, size=7, help=token.help)
    # Dark values follow the light ones in automatic mode, per token, and stay
    # editable: a manual change is kept until the light value changes again.
    return fields.Char(
        string=label,
        size=7,
        help=token.help,
        compute=f"_compute_{key}_dark",
        store=True,
        readonly=False,
    )


def _dark_compute(key):
    light_name = tokens.field_name(key, "light")
    dark_name = tokens.field_name(key, "dark")

    @api.depends(light_name, "dark_mode")
    def compute(self):
        for theme in self:
            if theme.dark_mode != "auto":
                theme[dark_name] = theme[dark_name]
                continue
            try:
                theme[dark_name] = tokens.derive_dark(key, theme[light_name])
            except ValueError:
                # Invalid light value: the constraint reports it on save.
                theme[dark_name] = theme[dark_name]

    compute.__name__ = f"_compute_{key}_dark"
    return compute


class BrandKitTheme(models.Model):
    _name = "web.branding.theme"
    _description = "Brand Kit Theme"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    description = fields.Text(translate=True)
    is_preset = fields.Boolean(
        string="Preset",
        readonly=True,
        copy=False,
        help="Shipped with the module. Duplicate it to customise.",
    )
    is_applied = fields.Boolean(
        string="Applied", compute="_compute_is_applied", search="_search_is_applied"
    )
    dark_mode = fields.Selection(
        [("auto", "Derived automatically"), ("manual", "Custom")],
        string="Dark colours",
        default="auto",
        required=True,
        help="Automatic: dark colours are derived from the light ones and stay "
        "editable. Custom: dark colours are only changed by hand.",
    )
    font_family = fields.Selection(
        tokens.FONT_SELECTION, string="Font", default="system", required=True
    )
    border_radius = fields.Selection(
        tokens.RADIUS_SELECTION, string="Corners", default="default", required=True
    )
    contrast_report = fields.Html(
        compute="_compute_contrast_report", sanitize=False, readonly=True
    )
    revision_ids = fields.One2many("web.branding.theme.revision", "theme_id")
    app_name = fields.Char(
        string="Application name",
        size=64,
        help="Shown in the browser tab and when the web client is installed as an "
        "app. Empty: Odoo's default.",
    )
    logo = fields.Binary(
        attachment=True,
        help="SVG, PNG, JPEG or WebP. Used on the login page and the database "
        "manager. Empty: the company logo.",
    )
    logo_filename = fields.Char()
    favicon = fields.Binary(
        attachment=True,
        help="ICO, PNG or SVG, ideally square. Also used to generate the icons "
        "of the installed app.",
    )
    favicon_filename = fields.Char()
    dark_mode_available = fields.Boolean(
        compute="_compute_dark_mode_available",
        help="A dark mode module is installed, so users can see the dark colours.",
    )
    compatibility = fields.Text(compute="_compute_compatibility")
    website_rules_public_pages = fields.Boolean(
        compute="_compute_website_rules_public_pages",
        help="The Website app is installed: public pages follow the website theme.",
    )

    # Colour tokens: one field per token and scheme (see tokens.TOKENS).
    brand_light = _token("brand", "light")
    brand_dark = _token("brand", "dark")
    primary_light = _token("primary", "light")
    primary_dark = _token("primary", "dark")
    success_light = _token("success", "light")
    success_dark = _token("success", "dark")
    info_light = _token("info", "light")
    info_dark = _token("info", "dark")
    warning_light = _token("warning", "light")
    warning_dark = _token("warning", "dark")
    danger_light = _token("danger", "light")
    danger_dark = _token("danger", "dark")
    navbar_bg_light = _token("navbar_bg", "light")
    navbar_bg_dark = _token("navbar_bg", "dark")
    navbar_text_light = _token("navbar_text", "light")
    navbar_text_dark = _token("navbar_text", "dark")
    body_bg_light = _token("body_bg", "light")
    body_bg_dark = _token("body_bg", "dark")
    view_bg_light = _token("view_bg", "light")
    view_bg_dark = _token("view_bg", "dark")
    text_light = _token("text", "light")
    text_dark = _token("text", "dark")
    link_light = _token("link", "light")
    link_dark = _token("link", "dark")

    _compute_brand_dark = _dark_compute("brand")
    _compute_primary_dark = _dark_compute("primary")
    _compute_success_dark = _dark_compute("success")
    _compute_info_dark = _dark_compute("info")
    _compute_warning_dark = _dark_compute("warning")
    _compute_danger_dark = _dark_compute("danger")
    _compute_navbar_bg_dark = _dark_compute("navbar_bg")
    _compute_navbar_text_dark = _dark_compute("navbar_text")
    _compute_body_bg_dark = _dark_compute("body_bg")
    _compute_view_bg_dark = _dark_compute("view_bg")
    _compute_text_dark = _dark_compute("text")
    _compute_link_dark = _dark_compute("link")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @api.model
    def _token_fields(self, scheme=None):
        schemes = (scheme,) if scheme else tokens.SCHEMES
        return [tokens.field_name(k, s) for k in tokens.TOKEN_KEYS for s in schemes]

    @api.model
    def _value_fields(self):
        return self._token_fields() + ["font_family", "border_radius"]

    def _get_values(self):
        self.ensure_one()
        return {name: self[name] or False for name in self._value_fields()}

    @api.model
    def _get_active_theme(self):
        """Applied theme (possibly empty), whatever records ``self`` holds."""
        theme_id = self.env["ir.config_parameter"].sudo().get_param(ACTIVE_THEME_PARAM)
        if not (theme_id and theme_id.isdigit()):
            return self.browse()
        return self.browse(int(theme_id)).exists()

    @api.model
    def _get_active_theme_colors(self):
        """(primary, secondary) of the applied theme, for "Theme colours"
        buttons of other editors; (False, False) without an applied theme."""
        theme = self._get_active_theme()
        primary = theme and (theme.brand_light or theme.primary_light)
        if not primary:
            return False, False
        return primary, theme.primary_light or primary

    # ------------------------------------------------------------------
    # Computes
    # ------------------------------------------------------------------

    @api.depends("navbar_bg_light", "navbar_text_light")
    def _compute_compatibility(self):
        for theme in self:
            theme.compatibility = "\n".join(compatibility.theme_warnings(theme))

    def _compute_website_rules_public_pages(self):
        skip = self.env["ir.asset"]._branding_skip_frontend_variables()
        for theme in self:
            theme.website_rules_public_pages = skip

    def _compute_dark_mode_available(self):
        available = bool(
            self.env["ir.module.module"]
            .sudo()
            .search_count([("name", "=", "web_dark_mode"), ("state", "=", "installed")])
        )
        for theme in self:
            theme.dark_mode_available = available

    def _compute_is_applied(self):
        active = self._get_active_theme()
        for theme in self:
            theme.is_applied = bool(active) and theme.id == active.id

    def _search_is_applied(self, operator, value):
        if operator not in ("=", "!="):
            raise UserError(_("Unsupported search on 'Applied'."))
        active = self._get_active_theme()
        positive = (operator == "=") == bool(value)
        return [("id", "in" if positive else "not in", active.ids)]

    def _contrast_checks(self):
        """List of ``(label, ratio, minimum, blocking)`` for the light scheme."""
        self.ensure_one()
        defaults = tokens.ODOO_LIGHT_DEFAULTS

        def value(key):
            return self[tokens.field_name(key, "light")] or defaults.get(key)

        navbar = value("navbar_bg") or value("brand")
        link = self.link_light or value("primary")
        checks = [
            (_("Text on views"), value("text"), value("view_bg"), AA_NORMAL, True),
            (_("Text on page"), value("text"), value("body_bg"), AA_NORMAL, False),
            (_("Links on views"), link, value("view_bg"), AA_NORMAL, False),
            (_("Navigation bar text"), value("navbar_text"), navbar, AA_LARGE, False),
        ]
        return [
            (label, contrast_ratio(fg, bg), minimum, blocking)
            for label, fg, bg, minimum, blocking in checks
        ]

    @api.depends(lambda self: self._value_fields())
    def _compute_contrast_report(self):
        for theme in self:
            rows = []
            for label, ratio, minimum, _blocking in theme._contrast_checks():
                ok = ratio >= minimum
                badge = "text-bg-success" if ok else "text-bg-warning"
                rows.append(
                    f"<tr><td>{label}</td><td class='text-end'>{ratio:.2f}:1</td>"
                    f"<td><span class='badge {badge}'>"
                    f"{_('OK') if ok else _('Below %s:1', minimum)}</span></td></tr>"
                )
            theme.contrast_report = (
                "<table class='table table-sm mb-0'><tbody>"
                + "".join(rows)
                + "</tbody></table>"
            )

    # ------------------------------------------------------------------
    # Validation and dark derivation
    # ------------------------------------------------------------------

    @api.model
    def _normalize_vals(self, vals):
        for name in self._token_fields():
            if name in vals:
                try:
                    vals[name] = normalize_hex(vals[name])
                except ValueError as error:
                    raise ValidationError(str(error)) from error
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self._normalize_vals(vals)
        return super().create(vals_list)

    def _protected_fields(self):
        """Fields that presets do not allow to change; extended by modules."""
        return set(self._value_fields()) | {"app_name", "logo", "favicon"}

    def write(self, vals):
        self._normalize_vals(vals)
        touched = set(vals) & self._protected_fields()
        if touched and not self.env.su and any(self.mapped("is_preset")):
            raise UserError(
                _("Presets cannot be modified. Duplicate the theme to customise it.")
            )
        return super().write(vals)

    @api.constrains("logo", "favicon")
    def _check_images(self):
        checks = (
            ("logo", image_utils.LOGO_TYPES, image_utils.MAX_LOGO_SIZE),
            ("favicon", image_utils.FAVICON_TYPES, image_utils.MAX_FAVICON_SIZE),
        )
        for theme in self:
            for name, allowed, max_size in checks:
                raw = theme.with_context(bin_size=False)[name]
                if not raw:
                    continue
                try:
                    image_utils.check_image(base64.b64decode(raw), allowed, max_size)
                except ValueError as error:
                    label = self._fields[name].get_description(self.env)["string"]
                    raise ValidationError(f"{label}: {error}") from error

    @api.constrains(lambda self: self._token_fields())
    def _check_tokens(self):
        for theme in self:
            for name in self._token_fields():
                try:
                    normalize_hex(theme[name])
                except ValueError as error:
                    raise ValidationError(str(error)) from error

    def unlink(self):
        if any(self.mapped("is_applied")):
            raise UserError(
                _("The applied theme cannot be deleted. Apply another one first.")
            )
        if not self.env.su and any(self.mapped("is_preset")):
            raise UserError(_("Presets cannot be deleted; archive them instead."))
        return super().unlink()

    def copy_data(self, default=None):
        vals_list = super().copy_data(default=default)
        for theme, vals in zip(self, vals_list, strict=True):
            if "name" not in (default or {}):
                vals["name"] = _("%s (copy)", theme.name)
        return vals_list

    # ------------------------------------------------------------------
    # Apply, revert, reset
    # ------------------------------------------------------------------

    def _check_applicable(self):
        self.ensure_one()
        for label, ratio, _minimum, blocking in self._contrast_checks():
            if blocking and ratio < AA_LARGE:
                raise UserError(
                    _(
                        "%(check)s contrast is %(ratio).2f:1, below the minimum "
                        "of %(minimum)s:1: the interface would be unreadable.",
                        check=label,
                        ratio=ratio,
                        minimum=AA_LARGE,
                    )
                )

    def _get_publish_values(self):
        """Simple values published with the theme (JSON); extended by modules."""
        self.ensure_one()
        return {
            "app_name": self.app_name or False,
            "theme_color": self.navbar_bg_light or self.brand_light or False,
        }

    def _get_preview_extra(self):
        """Saved non-colour values used by previews; extended by modules."""
        self.ensure_one()
        return {}

    def _get_publish_images(self):
        """Images published with the theme (base64), keyed by revision field."""
        self.ensure_one()
        record = self.with_context(bin_size=False)
        return {"logo": record.logo or False, "favicon": record.favicon or False}

    @api.model
    def _publish(self, sources, theme=False, kind="apply", values=None, images=None):
        """Compile-check ``sources``, then make everything live for every user.

        The new revision becomes the published state (ADR-0009).
        """
        assets = self.env["web.branding.assets"]
        errors = assets._preflight(sources)
        if errors:
            raise UserError(
                _("The theme was not applied because it does not compile:\n%s")
                % "\n".join(errors)
            )
        if values is None:
            values = theme._get_publish_values() if theme else {}
        if images is None:
            images = theme._get_publish_images() if theme else {}
        Revision = self.env["web.branding.theme.revision"]
        image_fields = Revision._published_image_fields()
        assets._write_sources(sources)
        params = self.env["ir.config_parameter"].sudo()
        params.set_param(ACTIVE_THEME_PARAM, str(theme.id) if theme else False)
        # Revisions are an append-only audit trail: administrators may read and
        # delete them but never create or edit them by hand, hence sudo().
        Revision.sudo().create(
            {
                "theme_id": theme.id if theme else False,
                "kind": kind,
                "snapshot": json.dumps(theme._export_dict()) if theme else False,
                "scss_light": sources["light"],
                "scss_dark": sources["dark"],
                "scss_frontend": sources["frontend"],
                "values_json": json.dumps(values, sort_keys=True),
                **{name: images.get(name) or False for name in image_fields},
            }
        )
        # Published values and images are cached by web.branding.identity.
        self.env.registry.clear_cache()

    def action_apply(self):
        self.ensure_one()
        self._check_applicable()
        self._publish(tokens.generate_sources(self._get_values()), theme=self)
        return {"type": "ir.actions.client", "tag": "reload"}

    def action_preview_session(self):
        """Try the saved theme in the real web client, for this browser only."""
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "url": f"/web_branding/preview/session/{self.id}",
            "target": "self",
        }

    @api.model
    def action_reset_default(self):
        empty = {key: tokens.EMPTY_SOURCE for key in ("light", "dark", "frontend")}
        self._publish(empty, kind="reset")
        return {"type": "ir.actions.client", "tag": "reload"}

    # ------------------------------------------------------------------
    # JSON export / import
    # ------------------------------------------------------------------

    def _export_dict(self):
        self.ensure_one()
        return {
            "schema": JSON_SCHEMA_VERSION,
            "name": self.name,
            "dark_mode": self.dark_mode,
            "app_name": self.app_name or False,
            "values": self._get_values(),
        }

    def action_export(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "url": f"/web_branding/theme/{self.id}/export",
            "target": "download",
        }

    @api.model
    def _import_dict(self, data):
        """Create a draft theme from an exported dictionary."""
        if not isinstance(data, dict) or data.get("schema") != JSON_SCHEMA_VERSION:
            raise UserError(_("Unsupported theme file."))
        unknown = set(data) - {"schema", "name", "dark_mode", "app_name", "values"}
        if unknown:
            raise UserError(_("Unknown keys in theme file: %s", ", ".join(unknown)))
        try:
            values = tokens.clean_values(data.get("values") or {})
        except ValueError as error:
            raise UserError(str(error)) from error
        dark_mode = data.get("dark_mode") or "manual"
        if dark_mode not in ("auto", "manual"):
            raise UserError(_("Unknown dark mode %s.", dark_mode))
        name = str(data.get("name") or _("Imported theme"))[:128]
        app_name = str(data.get("app_name") or "")[:64] or False
        # Dark values given by the file are kept; missing ones are derived.
        return self.create(
            dict(values, name=name, dark_mode=dark_mode, app_name=app_name)
        )
