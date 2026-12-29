from flask import session
from flask_babel import get_locale

from app import create_app

app = create_app({"TESTING": True})


def test_locale_selection():

    test_cases = [
        ("Default language", None, "en"),
        ("English language", "en", "en"),
        ("Bengali language", "bn", "bn"),
        ("Hindi language", "hi", "hi"),
        ("Unsupported language", "fr", "en"),
        ("Empty language", "", "en"),
        ("Invalid language code", "xyz", "en"),
        ("Case-sensitive validation", "BN", "en"),
    ]

    for description, selected_language, expected in test_cases:

        with app.test_request_context("/"):

            if selected_language is not None:
                session["language"] = selected_language

            actual = str(get_locale())

            assert (
                actual == expected
            ), f"{description}: Expected {expected}, got {actual}"

            print(f"PASS: {description} -> {actual}")


if __name__ == "__main__":

    test_locale_selection()

    print("\nAll locale selection tests passed successfully.")
