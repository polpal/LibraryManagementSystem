from flask import current_app, session


def get_locale():

    supported_languages = current_app.config["LANGUAGES"]

    default_language = current_app.config["BABEL_DEFAULT_LOCALE"]

    selected_language = session.get("language", default_language)

    if selected_language in supported_languages:
        return selected_language

    return default_language
