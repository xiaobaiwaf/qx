#!/usr/bin/env python3
"""Daily rule-set synchronizer and per-app bundle builder for xiaobaiwaf/qx."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CUSTOM = ROOT / "custom"
BUNDLES = ROOT / "bundles"

UNIVERSAL_TYPES = {"DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD", "IP-CIDR", "IP-CIDR6"}
TIMEOUT = 20

URLS = {
    "meta_google": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/google.list",
    "meta_gemini": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/google-gemini.list",
    "meta_openai": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/openai.list",
    "meta_anthropic": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/anthropic.list",
    "meta_xai": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/xai.list",
    "meta_perplexity": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/perplexity.list",
    "meta_cursor": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/cursor.list",
    "meta_windsurf": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/windsurf.list",
    "meta_youtube": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/youtube.list",
    "meta_spotify": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/spotify.list",
    "meta_netflix": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/netflix.list",
    "meta_telegram": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/telegram.list",
    "meta_twitter": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/twitter.list",
    "meta_paypal": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/paypal.list",
    "meta_steamcn": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/steam@cn.list",
    "meta_crypto": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/category-cryptocurrency.list",
    "meta_pikpak": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/pikpak.list",
    "meta_github": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/github.list",
    "meta_douyin": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/douyin.list",
    "meta_ctrip": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/ctrip.list",
    "meta_apple": "https://raw.githubusercontent.com/MetaCubeX/meta-rules-dat/meta/geo/geosite/apple.list",
    "666_openai": "https://raw.githubusercontent.com/666OS/rules/release/surge/OpenAI.txt",
    "666_netflix": "https://raw.githubusercontent.com/666OS/rules/release/surge/Netflix.txt",
    "666_instagram": "https://raw.githubusercontent.com/666OS/rules/release/surge/Instagram.txt",
    "qh_crypto": "https://raw.githubusercontent.com/QuixoticHeart/rule-set/refs/heads/ruleset/surge/crypto.list",
    "qh_youtube": "https://raw.githubusercontent.com/QuixoticHeart/rule-set/ruleset/surge/youtube.list",
    "qh_twitch": "https://raw.githubusercontent.com/QuixoticHeart/rule-set/ruleset/surge/twitch.list",
    "bm7_google": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Google/Google.list",
    "bm7_emby": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Emby/Emby.list",
    "bm7_spotify": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Spotify/Spotify.list",
    "bm7_telegram": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Telegram/Telegram.list",
    "bm7_twitter": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Twitter/Twitter.list",
    "bm7_paypal": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/PayPal/PayPal.list",
    "bm7_steamcn": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/SteamCN/SteamCN.list",
    "bm7_douyin": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/DouYin/DouYin.list",
    "bm7_xiecheng": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/XieCheng/XieCheng.list",
    "bm7_apple": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Surge/Apple/Apple_All_No_Resolve.list",
    "bm7_cn": "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Loon/China/China_Domain.list",
}

GOOGLE_EXCLUDE_SUBSTR = ("googlevideo", "ggpht", "youtube", "ytimg", "doubleclick.cn", "googleads-cn", "googleadsserving.cn")
GOOGLE_NOISY_EXACT = {"haplorrhini.com", "hey.boo", "new.day"}
ANTHROPIC_NOISY_EXACT = {"http-intake.logs.us5.datadoghq.com", "o1158394.ingest.us.sentry.io"}
OPENAI_NOISY_EXACT = {"browser-intake-datadoghq.com"}
TWITTER_AI_EXCLUDE = {"grok.com", "x.ai"}
TELEGRAM_EXTRA_CIDRS = [
    ("IP-CIDR", "91.105.192.0/23", "IP-CIDR,91.105.192.0/23,no-resolve"),
    ("IP-CIDR", "95.161.64.0/20", "IP-CIDR,95.161.64.0/20,no-resolve"),
    ("IP-CIDR", "185.76.151.0/24", "IP-CIDR,185.76.151.0/24,no-resolve"),
]


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "qx-rules-sync/1.0"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status} for {url}")
        text = resp.read().decode("utf-8", errors="replace")
    if len(text.strip()) < 20:
        raise RuntimeError(f"Empty or suspiciously short payload from {url}")
    return text


def parse_classical(text: str, allowed_types: set[str] | None = None) -> list[tuple[str, str, str]]:
    allowed = allowed_types or UNIVERSAL_TYPES
    items: list[tuple[str, str, str]] = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(";"):
            continue
        if "," not in s:
            continue
        parts = [p.strip() for p in s.split(",")]
        rtype = parts[0].upper()
        if rtype not in allowed or len(parts) < 2 or not parts[1]:
            continue
        val = parts[1].lower() if rtype in ("DOMAIN", "DOMAIN-SUFFIX", "DOMAIN-KEYWORD") else parts[1]
        extra = "," + ",".join(parts[2:]) if len(parts) > 2 else ""
        items.append((rtype, val, f"{rtype},{val}{extra}"))
    return items


def parse_geosite_domains(text: str) -> list[str]:
    doms: list[str] = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(";") or s.startswith("regexp:"):
            continue
        if "," in s:
            parts = [p.strip() for p in s.split(",")]
            if parts[0].upper() in ("DOMAIN", "DOMAIN-SUFFIX"):
                doms.append(parts[1].lower())
        else:
            d = s.removeprefix("full:").lstrip("+.").lower()
            if "." in d and " " not in d and ":" not in d:
                doms.append(d)
    return doms


def parse_geosite_rules(text: str, exclude_cn: bool = True) -> list[tuple[str, str, str]]:
    rules: list[tuple[str, str, str]] = []
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("#") or s.startswith(";") or s.startswith("regexp:"):
            continue
        if "," in s:
            for t, v, raw in parse_classical(s):
                if exclude_cn and t in ("DOMAIN", "DOMAIN-SUFFIX") and v.endswith(".cn"):
                    continue
                rules.append((t, v, raw))
        elif s.startswith("+."):
            d = s[2:].strip().lower()
            if "." in d and " " not in d and ":" not in d and not (exclude_cn and d.endswith(".cn")):
                rules.append(("DOMAIN-SUFFIX", d, f"DOMAIN-SUFFIX,{d}"))
        else:
            d = s.removeprefix("full:").strip().lower()
            if "." in d and " " not in d and ":" not in d and not (exclude_cn and d.endswith(".cn")):
                rules.append(("DOMAIN", d, f"DOMAIN,{d}"))
    return rules


def filter_rules(
    rules: list[tuple[str, str, str]],
    exclude_cn: bool = False,
    exclude_domains: set[str] | None = None,
) -> list[tuple[str, str, str]]:
    excl = exclude_domains or set()
    out: list[tuple[str, str, str]] = []
    for t, v, raw in rules:
        if t in ("DOMAIN", "DOMAIN-SUFFIX"):
            if exclude_cn and v.endswith(".cn"):
                continue
            if v in excl or any(v.endswith("." + e) for e in excl):
                continue
        out.append((t, v, raw))
    return out


def is_covered(domain: str, suffixes: set[str], exacts: set[str], keywords: set[str]) -> bool:
    if domain in exacts:
        return True
    parts = domain.split(".")
    if any(".".join(parts[i:]) in suffixes for i in range(len(parts))):
        return True
    return any(k in domain for k in keywords)


def coverage_sets(rules: list[tuple[str, str, str]]) -> tuple[set[str], set[str], set[str]]:
    exacts = {v for t, v, _ in rules if t == "DOMAIN"}
    suffixes = {v for t, v, _ in rules if t == "DOMAIN-SUFFIX"}
    keywords = {v for t, v, _ in rules if t == "DOMAIN-KEYWORD"}
    return suffixes, exacts, keywords


def dedup_rules(rules: list[tuple[str, str, str]], keep_exact_under_keyword: bool = True) -> list[str]:
    suffixes = {v for t, v, _ in rules if t == "DOMAIN-SUFFIX"}
    keywords = {v for t, v, _ in rules if t == "DOMAIN-KEYWORD"}
    seen: set[tuple[str, str]] = set()
    out: list[str] = []
    for t, v, raw in rules:
        if (t, v) in seen:
            continue
        if t in ("DOMAIN", "DOMAIN-SUFFIX"):
            parts = v.split(".")
            start = 1 if t == "DOMAIN-SUFFIX" else 0
            if any(".".join(parts[i:]) in suffixes for i in range(start, len(parts))):
                continue
            if not keep_exact_under_keyword and any(k in v for k in keywords):
                continue
        seen.add((t, v))
        out.append(raw)
    return out


def render_with_custom_header(
    custom_path: Path,
    extra_section_title: str,
    extra_lines: list[str],
    extra_rules: list[tuple[str, str, str]] | None = None,
) -> str:
    custom_text = custom_path.read_text(encoding="utf-8")
    custom_rules = parse_classical(custom_text)
    suf, exa, kw = coverage_sets(custom_rules)
    if extra_rules:
        s2, e2, k2 = coverage_sets(extra_rules)
        suf |= s2
        exa |= e2
        kw |= k2

    cleaned_custom: list[str] = []
    own_suffixes = {v for t, v, _ in custom_rules if t == "DOMAIN-SUFFIX"}
    seen_own: set[tuple[str, str]] = set()
    for line in custom_text.splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            cleaned_custom.append(line.rstrip())
            continue
        parsed = parse_classical(s)
        if not parsed:
            cleaned_custom.append(line.rstrip())
            continue
        t, v, raw = parsed[0]
        if (t, v) in seen_own:
            continue
        if t in ("DOMAIN", "DOMAIN-SUFFIX"):
            parts = v.split(".")
            start = 1 if t == "DOMAIN-SUFFIX" else 0
            if any(".".join(parts[i:]) in own_suffixes for i in range(start, len(parts))):
                continue
        seen_own.add((t, v))
        cleaned_custom.append(raw)

    new_additions: list[str] = []
    added_seen: set[str] = set()
    for item in extra_lines:
        if "," in item:
            t, v, raw = parse_classical(item)[0]
            if (t == "DOMAIN" and is_covered(v, suf, exa, kw)) or (t == "DOMAIN-SUFFIX" and is_covered(v, suf, set(), kw)):
                continue
            if raw not in added_seen:
                added_seen.add(raw)
                new_additions.append(raw)
                if t == "DOMAIN-SUFFIX":
                    suf.add(v)
                elif t == "DOMAIN":
                    exa.add(v)
        else:
            d = item.lower()
            if not is_covered(d, suf, exa, kw):
                raw = f"DOMAIN-SUFFIX,{d}"
                if raw not in added_seen:
                    added_seen.add(raw)
                    new_additions.append(raw)
                    suf.add(d)

    out_lines = cleaned_custom
    if new_additions:
        if out_lines and out_lines[-1] != "":
            out_lines.append("")
        out_lines.append(f"# {extra_section_title}")
        out_lines.extend(new_additions)
    return "\n".join(out_lines).rstrip() + "\n"


def write_if_changed(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and path.read_text(encoding="utf-8") == content:
        return
    path.write_text(content, encoding="utf-8")


def main() -> int:
    with ThreadPoolExecutor(max_workers=8) as pool:
        keys = list(URLS.keys())
        vals = list(pool.map(fetch, URLS.values()))
        data = dict(zip(keys, vals))

    # 1. google-extra.list (custom + missing google/google-gemini not in bm7_google and not youtube/cn-ads)
    bm7_google = parse_classical(data["bm7_google"])
    yt_rules = [("DOMAIN", "jnn-pa.googleapis.com", "DOMAIN,jnn-pa.googleapis.com")] + filter_rules(
        parse_classical(data["qh_youtube"]), exclude_cn=True
    )
    yt_s, yt_e, yt_k = coverage_sets(yt_rules)
    google_candidates = []
    for d in sorted(set(parse_geosite_domains(data["meta_gemini"]) + parse_geosite_domains(data["meta_google"]))):
        if d.endswith(".cn") or any(sub in d for sub in GOOGLE_EXCLUDE_SUBSTR) or d in GOOGLE_NOISY_EXACT:
            continue
        if is_covered(d, yt_s, yt_e, yt_k):
            continue
        google_candidates.append(d)
    google_extra_text = render_with_custom_header(
        CUSTOM / "google-extra.list",
        "每日同步补充（Google / Gemini 上游新增）",
        google_candidates,
        extra_rules=bm7_google,
    )
    write_if_changed(ROOT / "google-extra.list", google_extra_text)

    # 2. ai-extra.list (custom + missing openai/anthropic/xai/perplexity/cursor/windsurf not in 666_openai)
    o666 = filter_rules(parse_classical(data["666_openai"]), exclude_cn=True, exclude_domains={"sentry.io"})
    ai_candidates = []
    for src, noisy in (
        ("meta_openai", OPENAI_NOISY_EXACT),
        ("meta_anthropic", ANTHROPIC_NOISY_EXACT),
        ("meta_xai", set()),
        ("meta_perplexity", set()),
        ("meta_cursor", set()),
        ("meta_windsurf", set()),
    ):
        for d in sorted(set(parse_geosite_domains(data[src]))):
            if d in noisy or d.endswith(".cn"):
                continue
            ai_candidates.append(d)
    ai_extra_text = render_with_custom_header(
        CUSTOM / "ai-extra.list",
        "每日同步补充（OpenAI / Claude / xAI / Perplexity / AI 编程上游新增）",
        ai_candidates,
        extra_rules=o666,
    )
    write_if_changed(ROOT / "ai-extra.list", ai_extra_text)

    # 3. crypto-extra.list (custom + MetaCubeX crypto not in qh_crypto)
    qh_crypto = parse_classical(data["qh_crypto"])
    crypto_extra_text = render_with_custom_header(
        CUSTOM / "crypto-extra.list",
        "每日同步补充（Crypto 上游新增）",
        [d for d in sorted(set(parse_geosite_domains(data["meta_crypto"]))) if not d.endswith(".cn")],
        extra_rules=qh_crypto,
    )
    write_if_changed(ROOT / "crypto-extra.list", crypto_extra_text)

    # 4. pikpak.list
    pikpak_text = render_with_custom_header(
        CUSTOM / "pikpak.list",
        "每日同步补充（PikPak 上游新增）",
        [d for d in sorted(set(parse_geosite_domains(data["meta_pikpak"]))) if not d.endswith(".cn")],
    )
    write_if_changed(ROOT / "pikpak.list", pikpak_text)

    # 5. proxy-extra.list (custom + GitHub + real Twitch/Instagram production domains routed to default proxy)
    proxy_candidates = [
        d for d in sorted(set(
            parse_geosite_domains(data["meta_github"])
            + parse_geosite_domains(data["qh_twitch"])
            + parse_geosite_domains(data["666_instagram"])
        ))
        if not d.endswith(".cn")
    ]
    proxy_extra_text = render_with_custom_header(
        CUSTOM / "proxy-extra.list",
        "每日同步补充（GitHub / Twitch / Instagram 等默认代理上游新增）",
        proxy_candidates,
    )
    write_if_changed(ROOT / "proxy-extra.list", proxy_extra_text)

    # 6. direct-extra.list (custom + MetaCubeX douyin/ctrip/apple/steam@cn not in bm7_cn/douyin/xiecheng/apple)
    bm7_direct_cov = (
        parse_classical(data["bm7_cn"])
        + parse_classical(data["bm7_douyin"])
        + parse_classical(data["bm7_xiecheng"])
        + parse_classical(data["bm7_apple"])
    )
    direct_candidates = sorted(set(
        parse_geosite_domains(data["meta_douyin"])
        + parse_geosite_domains(data["meta_ctrip"])
        + parse_geosite_domains(data["meta_apple"])
        + parse_geosite_domains(data["meta_steamcn"])
    ))
    direct_extra_text = render_with_custom_header(
        CUSTOM / "direct-extra.list",
        "每日同步补充（抖音 / 携程 / Apple / SteamCN 国内直连上游新增）",
        direct_candidates,
        extra_rules=bm7_direct_cov,
    )
    write_if_changed(ROOT / "direct-extra.list", direct_extra_text)

    # 7. Keep custom-only files mirrored cleanly at repo root
    for name in ("emby.list", "googlevoice.list", "pt.list", "steamcdn.text", "Tracker.text", "xueshu.text"):
        content = (CUSTOM / name).read_text(encoding="utf-8")
        write_if_changed(ROOT / name, content)
    write_if_changed(ROOT / "PT.text", (CUSTOM / "pt.list").read_text(encoding="utf-8"))
    write_if_changed(ROOT / "emby.text", (CUSTOM / "emby.list").read_text(encoding="utf-8"))

    # 8. Build dedicated per-app bundles (universal rules only: DOMAIN, DOMAIN-SUFFIX, DOMAIN-KEYWORD, IP-CIDR, IP-CIDR6)
    bundle_specs = {
        "ai.list": (
            "# 独立规则集：AI 服务（OpenAI / Claude / Grok / Perplexity / AI 编程）",
            parse_classical(ai_extra_text) + o666,
        ),
        "youtube.list": (
            "# 独立规则集：YouTube（仅含 YouTube / YouTube Music / 播放鉴权域名）",
            yt_rules + parse_geosite_rules(data["meta_youtube"]),
        ),
        "spotify.list": (
            "# 独立规则集：Spotify（blackmatrix7/Spotify + MetaCubeX/spotify）",
            filter_rules(parse_classical(data["bm7_spotify"]), exclude_cn=True)
            + parse_geosite_rules(data["meta_spotify"]),
        ),
        "netflix.list": (
            "# 独立规则集：Netflix（666OS/Netflix + MetaCubeX/netflix，排除 fast.com 测速）",
            filter_rules(
                parse_classical(data["666_netflix"]) + parse_geosite_rules(data["meta_netflix"]),
                exclude_cn=True,
                exclude_domains={"fast.com"},
            ),
        ),
        "telegram.list": (
            "# 独立规则集：Telegram（blackmatrix7/Telegram + MetaCubeX/telegram + 官方网段）",
            parse_classical(data["bm7_telegram"])
            + parse_geosite_rules(data["meta_telegram"])
            + TELEGRAM_EXTRA_CIDRS,
        ),
        "twitter.list": (
            "# 独立规则集：Twitter / X（blackmatrix7/Twitter + MetaCubeX/twitter，排除 Grok/xAI）",
            filter_rules(
                parse_classical(data["bm7_twitter"]) + parse_geosite_rules(data["meta_twitter"]),
                exclude_cn=True,
                exclude_domains=TWITTER_AI_EXCLUDE,
            ),
        ),
        "paypal.list": (
            "# 独立规则集：PayPal（blackmatrix7/PayPal + MetaCubeX/paypal）",
            filter_rules(
                parse_classical(data["bm7_paypal"]) + parse_geosite_rules(data["meta_paypal"]),
                exclude_cn=True,
            ),
        ),
        "emby.list": (
            "# 独立规则集：Emby（自定义 Emby + blackmatrix7/Emby）",
            parse_classical((CUSTOM / "emby.list").read_text(encoding="utf-8"))
            + parse_classical(data["bm7_emby"]),
        ),
        "crypto.list": (
            "# 独立规则集：加密货币（crypto-extra + QuixoticHeart/crypto + MetaCubeX 新增）",
            parse_classical(crypto_extra_text) + qh_crypto,
        ),
        "pt.list": (
            "# 独立规则集：PT 站点与 Tracker",
            parse_classical((CUSTOM / "pt.list").read_text(encoding="utf-8"))
            + parse_classical((CUSTOM / "Tracker.text").read_text(encoding="utf-8")),
        ),
        "direct.list": (
            "# 国内补充直连规则集（direct-extra + 学术 + SteamCN + 抖音 + 携程）",
            parse_classical(direct_extra_text)
            + parse_classical((CUSTOM / "xueshu.text").read_text(encoding="utf-8"))
            + parse_classical(data["bm7_steamcn"])
            + parse_classical(data["bm7_douyin"])
            + parse_classical(data["bm7_xiecheng"]),
        ),
    }
    for bname, (hdr, rules) in bundle_specs.items():
        deduped = dedup_rules(rules)
        content = hdr + "\n" + "\n".join(deduped) + "\n"
        write_if_changed(BUNDLES / bname, content)
        print(f"bundle {bname}: {len(deduped)} rules")

    return 0


if __name__ == "__main__":
    sys.exit(main())
