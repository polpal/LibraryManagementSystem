from app.utils.redirect_manager import is_safe_redirect_url


def test_safe_redirect_urls():

    valid_urls = [
        "/",
        "/dashboard",
        "/books",
        "/members",
        "/public-books?page=2",
        "/reports/?report_type=issued",
        "/reports/#summary",
        "/public-books?search=Python",
        "/public-books?search=বাংলা",
        "/public-books?search=हिन्दी",
    ]

    for url in valid_urls:

        assert is_safe_redirect_url(url) is True, f"Valid URL rejected: {url!r}"

        print(f"PASS: Allowed {url!r}")


def test_unsafe_redirect_urls():

    invalid_urls = [
        None,
        "",
        123,
        [],
        {},
        "dashboard",
        "https://example.com",
        "http://example.com",
        "//example.com",
        "///example.com",
        "////example.com",
        "/\\example.com",
        "\\example.com",
        "javascript:alert(1)",
        "data:text/html,test",
        " /dashboard",
        "\t/dashboard",
        "/\n/example.com",
        "/\r/example.com",
        "/\t/example.com",
        "/\x00example.com",
        "/\x7fexample.com",
    ]

    for url in invalid_urls:

        assert is_safe_redirect_url(url) is False, f"Unsafe URL accepted: {url!r}"

        print(f"PASS: Rejected {url!r}")


if __name__ == "__main__":

    print("\n--- Testing valid redirect URLs ---\n")

    test_safe_redirect_urls()

    print("\n--- Testing unsafe redirect URLs ---\n")

    test_unsafe_redirect_urls()

    print("\nAll safe redirect validation tests passed successfully.")
