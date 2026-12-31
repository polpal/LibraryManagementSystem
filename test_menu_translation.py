from flask_babel import force_locale

from app import create_app
from app.utils.menu_translation import translate_menu_name

app = create_app({"TESTING": True})


EXPECTED_TRANSLATIONS = {
    "Dashboard": ("ড্যাশবোর্ড", "डैशबोर्ड"),
    "Books": ("বইসমূহ", "पुस्तकें"),
    "Members": ("সদস্যবৃন্দ", "सदस्य"),
    "Issued Books": ("ইস্যু করা বই", "जारी पुस्तकें"),
    "Issue Book": ("বই ইস্যু করুন", "पुस्तक जारी करें"),
    "Users": ("ব্যবহারকারীগণ", "उपयोगकर्ता"),
    "Categories": ("বিভাগসমূহ", "श्रेणियाँ"),
    "My Books": ("আমার বই", "मेरी पुस्तकें"),
    "Settings": ("সেটিংস", "सेटिंग्स"),
    "Reports": ("প্রতিবেদন", "रिपोर्ट"),
    "Discard Requests": (
        "বই বাতিলের আবেদন",
        "पुस्तक निरस्तीकरण अनुरोध",
    ),
}


def test_english():

    with app.test_request_context():

        with force_locale("en"):

            for menu_name in EXPECTED_TRANSLATIONS:

                assert translate_menu_name(menu_name) == menu_name

    print("PASS: All 11 English menu translations")


def test_bengali():

    with app.test_request_context():

        with force_locale("bn"):

            for menu_name, translations in EXPECTED_TRANSLATIONS.items():

                assert translate_menu_name(menu_name) == translations[0], menu_name

    print("PASS: All 11 Bengali menu translations")


def test_hindi():

    with app.test_request_context():

        with force_locale("hi"):

            for menu_name, translations in EXPECTED_TRANSLATIONS.items():

                assert translate_menu_name(menu_name) == translations[1], menu_name

    print("PASS: All 11 Hindi menu translations")


def test_unknown_menu():

    unknown_menu = "Future Menu"

    for language in ("en", "bn", "hi"):

        with app.test_request_context():

            with force_locale(language):

                assert translate_menu_name(unknown_menu) == unknown_menu

    print("PASS: Unknown menu fallback")


def test_repeated_language_switching():

    expected = {
        "en": "Books",
        "bn": "বইসমূহ",
        "hi": "पुस्तकें",
    }

    with app.test_request_context():

        for language in ("en", "bn", "hi", "bn", "en", "hi"):

            with force_locale(language):

                assert translate_menu_name("Books") == expected[language]

    print("PASS: Repeated language switching")


def test_request_isolation():

    with app.test_request_context():

        with force_locale("bn"):

            assert translate_menu_name("Books") == "বইসমূহ"

    with app.test_request_context():

        with force_locale("hi"):

            assert translate_menu_name("Books") == "पुस्तकें"

    with app.test_request_context():

        with force_locale("en"):

            assert translate_menu_name("Books") == "Books"

    print("PASS: Independent request translation isolation")


def test_jinja_integration():

    with app.test_request_context():

        with force_locale("bn"):

            template = app.jinja_env.from_string('{{ translate_menu_name("Books") }}')

            assert template.render() == "বইসমূহ"

        with force_locale("hi"):

            template = app.jinja_env.from_string('{{ translate_menu_name("Books") }}')

            assert template.render() == "पुस्तकें"

    print("PASS: Jinja2 menu translation integration")


def main():

    print("\nMENU TRANSLATION TESTS")
    print("=" * 50)

    test_english()
    test_bengali()
    test_hindi()
    test_unknown_menu()
    test_repeated_language_switching()
    test_request_isolation()
    test_jinja_integration()

    print("=" * 50)
    print("ALL MENU TRANSLATION TESTS PASSED")


if __name__ == "__main__":
    main()
