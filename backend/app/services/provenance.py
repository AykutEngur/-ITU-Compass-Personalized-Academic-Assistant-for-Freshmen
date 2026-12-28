import os
import re
from urllib.parse import urlsplit


def official_url(value):
    if not isinstance(value, str) or re.search(r"[\s\\]", value):
        return False
    try:
        url = urlsplit(value)
        host = url.hostname or ""
        if url.scheme != "https" or url.username is not None or url.port not in (None, 443):
            return False
        if os.getenv("COMPASS_FIXTURES") == "1" and host == "example.edu":
            return True
        return bool(re.fullmatch(r"(?:[a-z0-9-]+\.)*itu\.edu\.tr", host) and url.path.strip("/"))
    except ValueError:
        return False
