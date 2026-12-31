from flask_babel import gettext


def translate_menu_name(menu_name):
    """
    Translate a database menu name using the current request's language.

    Explicit gettext calls allow Babel to extract all known menu names.
    """

    menu_translations = {
        "Dashboard": gettext("Dashboard"),
        "Books": gettext("Books"),
        "Members": gettext("Members"),
        "Issued Books": gettext("Issued Books"),
        "Issue Book": gettext("Issue Book"),
        "Users": gettext("Users"),
        "Categories": gettext("Categories"),
        "My Books": gettext("My Books"),
        "Settings": gettext("Settings"),
        "Reports": gettext("Reports"),
        "Discard Requests": gettext("Discard Requests"),
    }

    return menu_translations.get(menu_name, menu_name)
