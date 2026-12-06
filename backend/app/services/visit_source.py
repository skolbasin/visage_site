import re
from typing import Optional, Tuple
from urllib.parse import urlparse

from app.core.config import settings

_TOKEN_RE = re.compile(r"[^a-z0-9._-]+")
_BOT_MARKERS = (
    "bot",
    "spider",
    "crawler",
    "slurp",
    "preview",
    "facebookexternalhit",
    "embedly",
    "whatsapp",
    "telegrambot",
    "headless",
    "wget",
    "curl/",
    "python-requests",
    "go-http-client",
    "scrapy",
)

_INSTAGRAM_HOSTS = ("instagram.com", "instagr.am")
_PINTEREST_HOSTS = ("pinterest.com", "pinterest.ru", "pin.it")
_TELEGRAM_HOSTS = ("t.me", "telegram.org", "telegram.me")
_VK_HOSTS = ("vk.com", "vk.ru", "vkontakte.ru")


def is_bot(user_agent: Optional[str]) -> bool:
    if not user_agent:
        return False
    lowered = user_agent.lower()
    return any(marker in lowered for marker in _BOT_MARKERS)


def clean_landing_path(path: Optional[str]) -> str:
    if not path:
        return "/"
    raw = path.strip().split("?", 1)[0].split("#", 1)[0]
    if not raw.startswith("/") or raw.startswith("//") or "\\" in raw or ".." in raw:
        return "/"
    return raw[:200]


def classify_source(
    referrer: Optional[str],
    utm_source: Optional[str],
    utm_campaign: Optional[str],
) -> Tuple[str, str]:
    source = _clean_token(utm_source)
    if source:
        return _utm_source(source, _clean_token(utm_campaign))
    host = _host(referrer)
    if not host or _is_own_host(host):
        return "direct", "Прямой заход"
    known = _known_referrer(host)
    if known:
        return known
    short_host = host[:120]
    return f"other:{short_host}"[:128], f"Другое · {short_host}"[:160]


def _utm_source(source: str, campaign: Optional[str]) -> Tuple[str, str]:
    if not campaign:
        return f"utm:{source}"[:128], source[:160]
    label = f"{source} · {campaign}"
    return f"utm:{source}:{campaign}"[:128], label[:160]


def _known_referrer(host: str) -> Optional[Tuple[str, str]]:
    if _host_is(host, _INSTAGRAM_HOSTS):
        return "instagram", "Instagram"
    if host == "ya.ru" or host.endswith(".ya.ru") or host.startswith("yandex.") or ".yandex." in host:
        return "yandex", "Яндекс"
    if host == "google.com" or host.startswith("google.") or ".google." in host:
        return "google", "Google"
    if _host_is(host, _PINTEREST_HOSTS):
        return "pinterest", "Pinterest"
    if _host_is(host, _TELEGRAM_HOSTS):
        return "telegram", "Telegram"
    if _host_is(host, _VK_HOSTS):
        return "vk", "ВКонтакте"
    return None


def _host_is(host: str, suffixes: tuple) -> bool:
    return any(host == suffix or host.endswith("." + suffix) for suffix in suffixes)


def _clean_token(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    compact = re.sub(r"\s+", "-", value.strip().lower())
    cleaned = _TOKEN_RE.sub("", compact)[:64]
    return cleaned or None


def _host(value: Optional[str]) -> Optional[str]:
    if not value or not value.strip():
        return None
    raw = value.strip()
    if "://" not in raw:
        raw = "http://" + raw
    try:
        host = urlparse(raw).hostname
    except ValueError:
        return None
    if not host:
        return None
    return host.lower().rstrip(".")


def _is_own_host(host: str) -> bool:
    own = {_host(settings.SITE_URL), "localhost", "127.0.0.1"}
    own.discard(None)
    www = {f"www.{item}" for item in own if item and "." in item}
    return host in own or host in www
