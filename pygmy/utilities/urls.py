import re

from marshmallow import ValidationError
from pygmy.config import config
from urllib.parse import urljoin, urlparse

filtered_urls = [
    'pygy.co',
    'bit.ly',
    'rb.gy',
    'tinyurl.com',
    'ow.ly',
    'is.gd'
]


def is_safe_redirect_url(url):
    """Allow only absolute http/https URLs without control characters."""
    if not isinstance(url, str) or not url or any(c in url for c in ('\r', '\n', '\x00')):
        return False
    parsed = urlparse(url)
    return parsed.scheme.lower() in ('http', 'https') and bool(parsed.netloc)


def validate_url(url):
    """Simple URL validator."""
    if not isinstance(url, str) or not url or any(c in url for c in ('\r', '\n', '\x00')):
        return False
    regex = re.compile(
        r'^https?://'  # http:// or https:// only
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|'  # domain
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}|'  # ...or ipv4
        r'\[?[A-F0-9]*:[A-F0-9:]+\]?)'  # ...or ipv6
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    is_valid = regex.match(url) is not None
    if not is_valid:
        return False
    parsed = urlparse(url)
    allowed_path = ['contact', 'about', 'shorten', 'dashboard']
    if parsed.netloc == 'pygy.co' and parsed.path.strip('/') in allowed_path:
        return True
    if parsed.netloc in filtered_urls and parsed.path.strip('/') not in allowed_path:
        raise ValidationError('Already shortened links are not supported')
    return True


def make_short_url(short_path):
    short_url = urljoin('{}{}'.format(config.pygmy['short_url_schema'], config.pygmy['short_url']), short_path)
    return short_url


def get_short_path(short_url):
    parts = urlparse(short_url)
    short_path = parts.path.lstrip('/')
    return short_path
