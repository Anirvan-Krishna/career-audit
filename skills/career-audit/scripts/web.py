"""Small HTTP helpers shared by the other scripts."""
import html
import ipaddress
import json
import re
import socket
import time
import urllib.error
import urllib.parse
import urllib.request

MAX_BYTES = 40_000_000


def check_public(url):
    """Only public http(s) hosts: URLs may come from untrusted pages."""
    p = urllib.parse.urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError(f"not a web address: {url}")
    for info in socket.getaddrinfo(p.hostname, p.port or 443):
        if not ipaddress.ip_address(info[4][0].split("%")[0]).is_global:
            raise ValueError(f"refusing non-public address: {p.hostname}")


class _Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_public(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_opener = urllib.request.build_opener(_Redirect)


def request(url, body=None, accept="*/*"):
    """Return (final_url, text). Retries once on timeouts, 429 and 5xx."""
    check_public(url)
    headers = {"User-Agent": "Mozilla/5.0 (compatible; career-audit)", "Accept": accept}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    for attempt in (0, 1):
        try:
            with _opener.open(urllib.request.Request(url, data=data, headers=headers), timeout=40) as r:
                raw = r.read(MAX_BYTES + 1)
                if len(raw) > MAX_BYTES:
                    raise ValueError("response too large")
                return r.geturl(), raw.decode(r.headers.get_content_charset() or "utf-8", "replace")
        except urllib.error.HTTPError as e:
            if attempt or (e.code != 429 and e.code < 500):
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt:
                raise
        time.sleep(2)


def get_json(url, body=None):
    return json.loads(request(url, body, "application/json")[1])


def strip_html(s):
    s = s or ""
    if "&lt;" in s and "<" not in s:
        s = html.unescape(s)
    s = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", s)
    s = re.sub(r"(?i)<(br|/p|/li|/div|/h\d|/tr)\b[^>]*>", "\n", s)
    s = re.sub(r"(?i)<li\b[^>]*>", "- ", s)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s)).replace("\xa0", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return re.sub(r"\s*\n\s*", "\n", s).strip()
