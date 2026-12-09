// Copyright 2026 Guillermo Rojo
// License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

/**
 * Hide the chat from users who cannot see the Discuss app.
 *
 * The server sets ``chat_hidden`` in the session of internal users whose
 * Discuss app menu is not visible. For them: no messaging item in the top bar
 * (the call item stays: it only shows during a call and holds the hang-up
 * button), no chat windows (also on small screens), no chat toasts or
 * sounds, no call invitations or ringing, no "Send message" on user cards and
 * no "@" (users) and "#" (channels) searches in the command palette. Messages,
 * notes and activities on records are not affected. Without the flag nothing
 * is changed.
 */

// Dependencies only, so that the entries and patches below apply on top of
// theirs (the loader runs a module after all its imports).
import "@mail/core/public_web/chat_hub_patch";
import "@mail/core/public_web/messaging_menu";
import "@mail/core/public_web/thread_model_patch";
import "@mail/discuss/core/web/command_palette";
import {AvatarCardPopover} from "@mail/discuss/web/avatar_card/avatar_card_popover";
import {CallInvitations} from "@mail/discuss/call/common/call_invitations";
import {ChatHub} from "@mail/core/common/chat_hub";
import {SoundEffects} from "@mail/core/common/sound_effects_service";
import {Thread} from "@mail/core/common/thread_model";
import {patch} from "@web/core/utils/patch";
import {registry} from "@web/core/registry";
import {session} from "@web/session";

export function isChatHidden() {
    return Boolean(session.chat_hidden);
}

const SYSTRAY_ITEMS = ["mail.messaging_menu"];
const PALETTE_NAMESPACES = ["@", "#"];
const PALETTE_PROVIDERS = ["mail.partner", "discuss.channel"];

if (isChatHidden()) {
    // Top bar: the items stay registered (component, sequence) but are not
    // displayed; the navbar honours ``isDisplayed``.
    const systray = registry.category("systray");
    for (const key of SYSTRAY_ITEMS) {
        if (systray.contains(key)) {
            systray.add(
                key,
                {...systray.get(key), isDisplayed: () => false},
                {force: true}
            );
        }
    }
    // Command palette: without its setup and providers, "@" and "#" are no
    // longer namespaces (no footer hint, plain search text instead).
    const setup = registry.category("command_setup");
    for (const key of PALETTE_NAMESPACES) {
        if (setup.contains(key)) {
            setup.remove(key);
        }
    }
    const providers = registry.category("command_provider");
    for (const key of PALETTE_PROVIDERS) {
        if (providers.contains(key)) {
            providers.remove(key);
        }
    }
}

patch(ChatHub.prototype, {
    get chatHidden() {
        return isChatHidden();
    },
    get isShown() {
        return !isChatHidden() && super.isShown;
    },
});

patch(Thread.prototype, {
    get inChathubOnNewMessage() {
        return !isChatHidden() && super.inChathubOnNewMessage;
    },
    notifyMessageToUser() {
        // No chat window, toast, sound nor title counter for conversations.
        // Notifications of records (inbox) take another path.
        if (isChatHidden() && this.model === "discuss.channel") {
            return;
        }
        return super.notifyMessageToUser(...arguments);
    },
});

patch(CallInvitations.prototype, {
    get chatHidden() {
        return isChatHidden();
    },
});

patch(SoundEffects.prototype, {
    play(soundEffectName) {
        // Ringing of incoming calls is played by the store, without any
        // component: silence it here. Unanswered invitations are declined by
        // Odoo after 30 seconds.
        if (isChatHidden() && soundEffectName === "incoming-call") {
            return;
        }
        return super.play(...arguments);
    },
});

patch(AvatarCardPopover.prototype, {
    get chatHidden() {
        return isChatHidden();
    },
    onSendClick() {
        // Some cards rewrite the button's condition (resource_mail): the click
        // itself does nothing then.
        if (isChatHidden()) {
            return;
        }
        return super.onSendClick(...arguments);
    },
});
