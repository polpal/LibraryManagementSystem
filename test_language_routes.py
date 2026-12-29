from flask_babel import get_locale
from flask_wtf.csrf import generate_csrf

from app import create_app


def create_test_app(csrf_enabled=True):

    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "language-test-secret-key",
            "WTF_CSRF_ENABLED": csrf_enabled,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        }
    )

    # Test-only endpoint to inspect the active locale
    @app.route("/_test/locale")
    def test_locale():
        return str(get_locale())

    # Test-only endpoint to generate a valid CSRF token
    @app.route("/_test/csrf-token")
    def test_csrf_token():
        return generate_csrf()

    return app


def test_language_routes():

    app = create_test_app(csrf_enabled=False)

    with app.test_client() as client:

        # 1. Default language
        response = client.get("/_test/locale")
        assert response.get_data(as_text=True) == "en"
        print("PASS: Default language is English")

        # 2-4. Supported languages
        for language in ["bn", "hi", "en"]:

            response = client.post(
                "/set-language",
                data={
                    "language": language,
                    "next_url": "/_test/locale",
                },
            )

            assert response.status_code == 303

            with client.session_transaction() as session:
                assert session["language"] == language

            response = client.get("/_test/locale")

            assert response.get_data(as_text=True) == language

            print(f"PASS: Language switched to {language}")

        # 5. Set Bengali before testing invalid submissions
        client.post(
            "/set-language",
            data={"language": "bn", "next_url": "/"},
        )

        # 6-9. Invalid language submissions
        for invalid_language in ["fr", "", "BN", "xyz"]:

            response = client.post(
                "/set-language",
                data={
                    "language": invalid_language,
                    "next_url": "/",
                },
            )

            assert response.status_code == 400

            with client.session_transaction() as session:
                assert session["language"] == "bn"

            print(f"PASS: Invalid language rejected: " f"{invalid_language!r}")

        # 10. Missing language
        response = client.post(
            "/set-language",
            data={"next_url": "/"},
        )

        assert response.status_code == 400

        with client.session_transaction() as session:
            assert session["language"] == "bn"

        print("PASS: Missing language rejected")

        # 11. Safe local redirect
        response = client.post(
            "/set-language",
            data={
                "language": "hi",
                "next_url": "/public-books?page=2",
            },
        )

        assert response.status_code == 303
        assert response.headers["Location"] == "/public-books?page=2"

        print("PASS: Safe local redirect preserved")

        # 12-16. Unsafe redirects
        unsafe_urls = [
            "https://example.com",
            "//example.com",
            "///example.com",
            "/\\example.com",
            "javascript:alert(1)",
        ]

        for unsafe_url in unsafe_urls:

            response = client.post(
                "/set-language",
                data={
                    "language": "bn",
                    "next_url": unsafe_url,
                },
            )

            assert response.status_code == 303
            assert response.headers["Location"] == "/"

            print(f"PASS: Unsafe redirect blocked: {unsafe_url!r}")

        # 17. Missing redirect destination
        response = client.post(
            "/set-language",
            data={"language": "en"},
        )

        assert response.status_code == 303
        assert response.headers["Location"] == "/"

        print("PASS: Missing redirect uses homepage")

        # 18. GET request rejected
        response = client.get("/set-language")

        assert response.status_code == 405

        print("PASS: GET request rejected")

        # 19. Public accessibility
        response = client.post(
            "/set-language",
            data={"language": "hi", "next_url": "/"},
        )

        assert response.status_code == 303

        with client.session_transaction() as session:
            assert "_user_id" not in session
            assert session["language"] == "hi"

        print("PASS: Language switching works without login")

        # 20. Independent browser session
        another_client = app.test_client()

        response = another_client.get("/_test/locale")

        assert response.get_data(as_text=True) == "en"

        print("PASS: Independent session uses default language")


def test_language_csrf():

    app = create_test_app(csrf_enabled=True)

    with app.test_client() as client:

        # Missing CSRF token
        response = client.post(
            "/set-language",
            data={"language": "bn", "next_url": "/"},
        )

        assert response.status_code == 400

        with client.session_transaction() as session:
            assert "language" not in session

        print("PASS: Missing CSRF token rejected")

        # Invalid CSRF token
        response = client.post(
            "/set-language",
            data={
                "language": "bn",
                "next_url": "/",
                "csrf_token": "invalid-token",
            },
        )

        assert response.status_code == 400

        with client.session_transaction() as session:
            assert "language" not in session

        print("PASS: Invalid CSRF token rejected")

        # Generate a valid CSRF token
        response = client.get("/_test/csrf-token")
        csrf_token = response.get_data(as_text=True)

        response = client.post(
            "/set-language",
            data={
                "language": "bn",
                "next_url": "/_test/locale",
                "csrf_token": csrf_token,
            },
        )

        assert response.status_code == 303

        with client.session_transaction() as session:
            assert session["language"] == "bn"

        response = client.get("/_test/locale")

        assert response.get_data(as_text=True) == "bn"

        print("PASS: Valid CSRF token accepted")


if __name__ == "__main__":

    print("\n--- Testing language routes ---\n")

    test_language_routes()

    print("\n--- Testing CSRF protection ---\n")

    test_language_csrf()

    print("\nAll language route tests passed successfully.")
