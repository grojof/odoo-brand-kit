# Copyright 2026 Guillermo Rojo
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import json
from unittest.mock import patch

from odoo import Command
from odoo.api import Environment
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged

DISCUSS_MENU = "mail.menu_root_discuss"


class ChatVisibilityCommon:
    @classmethod
    def _setup_users(cls):
        """Discuss is shown only to a group: ``restricted`` lacks it,
        ``control`` has it."""
        cls.group = cls.env["res.groups"].create({"name": "Chat visibility test"})
        cls.env.ref(DISCUSS_MENU).groups_id = [Command.set(cls.group.ids)]
        cls.restricted = new_test_user(
            cls.env, login="chat_restricted", groups="base.group_user"
        )
        cls.control = new_test_user(
            cls.env, login="chat_control", groups="base.group_user"
        )
        cls.control.groups_id = [Command.link(cls.group.id)]


@tagged("post_install", "-at_install")
class TestChatHiddenFlag(ChatVisibilityCommon, TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_users()

    def _hidden(self, user):
        return self.env["ir.http"].with_user(user)._chat_hidden()

    def test_flag_follows_the_discuss_menu(self):
        self.assertTrue(self._hidden(self.restricted))
        self.assertFalse(self._hidden(self.control))
        # Discuss visible again for everybody: nobody is affected.
        self.env.ref(DISCUSS_MENU).groups_id = [Command.clear()]
        self.assertFalse(self._hidden(self.restricted))

    def test_portal_users_are_never_flagged(self):
        portal = new_test_user(
            self.env, login="chat_portal", groups="base.group_portal"
        )
        self.assertFalse(self._hidden(portal))

    def test_no_flag_without_the_discuss_menu(self):
        ref = Environment.ref

        def ref_without_discuss(env, xml_id, raise_if_not_found=True):
            if xml_id == DISCUSS_MENU:
                return None
            return ref(env, xml_id, raise_if_not_found=raise_if_not_found)

        with patch.object(Environment, "ref", ref_without_discuss):
            self.assertFalse(self._hidden(self.restricted))


# Run in the browser as each user: the chat is opened with the other user, then
# the page is inspected. Selectors only, no translated texts.
CHECK_CHAT = """
(async () => {
    const env = odoo.__WOWL_DEBUG__.root.env;
    const {registry} = odoo.loader.modules.get("@web/core/registry");
    const store = env.services["mail.store"];
    if (store.discuss.isActive) {
        console.error("Discuss is open: chat windows are not used there");
        return;
    }
    await store.openChat({partnerId: %(partner)s});
    const shown = () => !!document.querySelector(".o-mail-ChatWindow");
    // Wait for the window when it is expected, otherwise give it time to appear.
    for (let i = 0; i < 50 && %(expected)s && !shown(); i++) {
        await new Promise((resolve) => setTimeout(resolve, 100));
    }
    if (!%(expected)s) {
        await new Promise((resolve) => setTimeout(resolve, 1000));
    }
    const found = {
        messaging: !!document.querySelector(".o_menu_systray i.fa-comments"),
        hub: !!document.querySelector(".o-mail-ChatHub"),
        window: !!document.querySelector(".o-mail-ChatWindow"),
        palette: registry.category("command_setup").contains("@"),
    };
    const wrong = Object.entries(found)
        .filter(([, shown]) => shown !== %(expected)s)
        .map(([key]) => key);
    if (wrong.length) {
        console.error(`Chat ${%(expected)s ? "missing" : "shown"}: ${wrong}`);
    } else {
        console.log("test successful");
    }
})();
"""

READY = (
    "!!document.querySelector('.o_menu_systray .o_user_menu')"
    " && !!document.querySelector('.o_menu_systray i.fa-clock-o')"
    " && !!odoo.__WOWL_DEBUG__"
)
# Not /odoo: the first app of a user who sees Discuss is Discuss itself, which
# shows conversations in place of chat windows.
URL = "/odoo/action-base.action_partner_form"


@tagged("post_install", "-at_install")
class TestChatVisibilityUi(ChatVisibilityCommon, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls._setup_users()

    def test_chat_hidden_without_discuss(self):
        """No messaging menu, chat hub, chat window nor "@" search (Chrome)."""
        code = CHECK_CHAT % {"partner": self.control.partner_id.id, "expected": "false"}
        self.browser_js(URL, code, ready=READY, login=self.restricted.login)

    def test_chat_kept_with_discuss(self):
        """The same checks find the chat for a user who sees Discuss (Chrome)."""
        code = CHECK_CHAT % {
            "partner": self.restricted.partner_id.id,
            "expected": "true",
        }
        self.browser_js(URL, code, ready=READY, login=self.control.login)

    def _session_info(self, user):
        self.authenticate(user.login, user.login)
        response = self.url_open(
            "/web/session/get_session_info",
            data=json.dumps({"jsonrpc": "2.0", "method": "call", "params": {}}),
            headers={"Content-Type": "application/json"},
        )
        return response.json()["result"]

    def test_session_info(self):
        """The flag reaches the web client only for users without Discuss."""
        self.assertTrue(self._session_info(self.restricted).get("chat_hidden"))
        self.assertNotIn("chat_hidden", self._session_info(self.control))
