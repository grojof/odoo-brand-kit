- Odoo 19.0: chat windows are shown per conversation (`ChatWindow.computeCanShow`)
  instead of `ChatHub.isShown`; chat hub state and menus are kept in the browser
  (`localStorage`). The systray items, `inChathubOnNewMessage` and
  `ir.ui.menu._visible_menu_ids` are unchanged.
- Hidden chat windows are still created (and their fold state saved) when a
  conversation is opened, e.g. by an incoming message: they show up if the restriction
  is lifted. Not prevented because Discuss on small screens uses the returned window.
- Users who allowed browser push notifications before being restricted still get them.
- Small screens and call ringing are checked by hand; the browser tests cover the top
  bar, the chat hub, chat windows and the command palette.
