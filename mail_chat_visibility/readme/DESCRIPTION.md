Hides the chat from internal users who cannot see the *Discuss* app, so that a
"restricted interface" given to some users also removes the chat. It follows the
visibility of the *Discuss* app menu, whatever hides it: groups set on the menu, or the
menu exclusions of the OCA module `base_menu_visibility_restriction`.

For those users:

- no conversations icon in the top bar (the call item stays: it only appears during a
  call and holds the hang-up button);
- no chat windows, also on small screens;
- no chat notifications, sounds or unread counter in the browser tab for conversations;
- no call invitations and no ringing (unanswered calls are declined after 30 seconds);
- no *Send message* button on user cards;
- no `@` (users) and `#` (channels) searches in the command palette (Ctrl+K).

What stays: messages, notes and activities on records (the history of each document),
and notifications of records. Users who see the *Discuss* app, portal and public users
are not affected.
