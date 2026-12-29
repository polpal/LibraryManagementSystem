from urllib.parse import urlsplit


def is_safe_redirect_url(target):

    if not isinstance(target, str) or not target:
        return False

    if any(ord(char) < 32 or ord(char) == 127 for char in target):
        return False

    if "\\" in target:
        return False

    if not target.startswith("/") or target.startswith("//"):
        return False

    try:
        parsed_url = urlsplit(target)

    except ValueError:
        return False

    return not parsed_url.scheme and not parsed_url.netloc
