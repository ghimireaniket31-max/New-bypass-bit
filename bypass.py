"""
bypass.py — Zenus (izen.lol) bypass engine.
No API key required. Used internally by the Discord bot.
"""

import time
import urllib.parse
from urllib.parse import urlparse, parse_qs

import requests

IZEN_ENDPOINT = "https://izen.lol/userscript"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Referer": "https://izen.lol/",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

SUPPORTED_DOMAINS = {
    "pandadevelopment.net", "new.pandadevelopment.net",
    "trigonevo.com", "violated.lol",
    "blox-script.com", "boblox-script.com", "hydrogen.lat",
    "linkvertise.com", "link-to.net", "link-hub.net",
    "link-target.org", "link-target.net", "link-center.net",
    "direct-link.net", "loot-link.com", "lootdest.org",
    "free-content.pro", "lootdest.com",
    "bleleadersto.com", "daughablelea.com",
    "fast-links.org", "best-links.org", "free-leaks.com",
    "discordlink.cc", "rapid-links.net", "onlylinksmegas.xyz",
    "lootlinks.co", "redeem-nitro.com", "lootdest.net",
    "tonordersitye.com", "mega-redirect.com",
    "butthedshookh.org", "certainlywhenev.org", "aywithmehesa.org",
    "loot-links.com", "onlyshare.info", "mega-guy.com",
    "megadropz.com", "depravityweb.co", "missleakz.com",
    "godxnationds.com", "direct-links.net", "of-leaks.xyz",
    "direct-links.org", "ofhub-leaks.com", "linksloot.net",
    "worldpacks.co", "links.lootlabs.gg", "links-loot.com",
    "lootdest.info", "lootlink.org", "pkofs.com",
    "mdlinkshub.com", "nswfbox.com", "thhaven.net",
    "onlymega.co", "goldmega.online", "onlyfunlink.com",
    "rbxdrops.org", "leaksmix.com", "darkmodz-links.com",
    "megaplugleaks.com", "best-leaks.com", "risquemega.com",
    "of-area.com", "gateway-links.com", "tbv-hub.com",
    "attiktok22.com", "megalinks.one", "cemendemons.com",
    "content-hub.club", "oui-chu.com", "thotshaven.online",
    "nsfw-paradise.club", "megadumpz.com", "allbestonlyfans.com",
    "megaspremium.com", "hotstars-leaks.com", "secret-packs.com",
    "crip-hub.com", "holedonly.store", "luvsquad-links.com",
    "of4lm-links.com", "rapid-links.com", "nitroclaim.com",
    "op-packs.com", "streamergirls.org", "bizzarestorage.com",
    "onlyfriends.club", "milky-center.com", "leaksfreeday.com",
    "bigassleak.com", "mega-leaked.com", "watchnsfw.co",
    "leaks-heaven.com", "folderscontent.com", "onlyfanscloud.com",
    "megazinnex.club", "nsfwparadise.com", "lewd-leaks.com",
    "dailyofleaks.com", "oflinkshub.com", "herplace.online",
    "free-leaks.online", "work.ink", "workink.net",
    "rinku.pro", "7mb.io", "mobile.codex.lol",
    "stfly.vip", "shrtslug.biz", "lockr.so", "lockr.net",
    "linkunlocker.com", "link-unlock.com", "arolinks.com",
    "tpi.li", "socialwolvez.com", "go.linkify.ru",
    "mboost.me", "social-unlock.com", "rekonise.com",
    "rekonise.org", "rkns.link", "pastebin.com",
    "paste-drop.com", "pastefy.app",
    "sub2unlock.com", "sub2unlock.me", "sub2unlock.io",
    "sub4unlock.com", "sub4unlock.me", "sub4unlock.io",
    "sub4unlock.pro", "bstlar.com", "scriptpastebins.com",
    "paster.so", "sfl.gl", "go.yorurl.com", "yorurl.com",
    "www.robloxscripts.gg", "lnbz.la", "linkzy.space",
    "ez4short.com",
}


def _get_domain(url: str) -> str:
    try:
        return urlparse(url).netloc.lower().lstrip("www.")
    except Exception:
        return ""


def _extract_redirect(url: str) -> str | None:
    if not url:
        return None
    try:
        params = parse_qs(urlparse(url).query)
        raw = params.get("redirect", [None])[0]
        return urllib.parse.unquote(raw) if raw else None
    except Exception:
        return None


def is_supported(url: str) -> bool:
    domain = _get_domain(url)
    return any(domain == s or domain.endswith("." + s) for s in SUPPORTED_DOMAINS)


def bypass(url: str, apikey: str = "", wait_time: int = 0, timeout: int = 30) -> dict:
    """
    Bypass a single link-shortener URL via izen.lol.

    Returns:
        {
          "success": bool,
          "result":  str | None,   # the real destination URL
          "error":   str | None,
        }
    """
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    if not is_supported(url):
        domain = _get_domain(url)
        return {
            "success": False,
            "result": None,
            "error": f"Domain `{domain}` is not supported.",
        }

    encoded  = urllib.parse.quote(url, safe="")
    endpoint = f"{IZEN_ENDPOINT}?url={encoded}&apikey={apikey}&time={wait_time}"
    session  = requests.Session()
    session.headers.update(HEADERS)

    try:
        resp = session.get(endpoint, allow_redirects=True, timeout=timeout)

        # Check final URL
        result = _extract_redirect(resp.url)
        if result:
            return {"success": True, "result": result, "error": None}

        # Scan redirect chain
        for r in resp.history:
            result = _extract_redirect(r.headers.get("Location", ""))
            if result:
                return {"success": True, "result": result, "error": None}

        # Fallback — wherever requests landed
        if resp.url and resp.url not in (endpoint, url):
            return {"success": True, "result": resp.url, "error": None}

        return {"success": False, "result": None, "error": "izen.lol did not return a bypass URL."}

    except requests.exceptions.Timeout:
        return {"success": False, "result": None, "error": "Request timed out (30 s)."}
    except requests.exceptions.ConnectionError as exc:
        return {"success": False, "result": None, "error": f"Connection error: {exc}"}
    except Exception as exc:
        return {"success": False, "result": None, "error": str(exc)}
