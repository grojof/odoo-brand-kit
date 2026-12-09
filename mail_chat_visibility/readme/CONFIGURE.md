Nothing to configure: the module acts on the users who cannot see the *Discuss* app.
To hide it from a group of users, either exclude the group on the *Discuss* menu with
the OCA module `base_menu_visibility_restriction` (*Settings > Brand Kit > Restricted
interface* explains the steps), or set groups on that menu.

Keep the notification preference of these users on *Handle by Emails* (*Preferences*
tab of the user): with *Handle in Odoo* their notifications go to the Discuss inbox,
which they cannot open.
