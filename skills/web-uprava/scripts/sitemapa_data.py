"""Pomocné funkce pro čtení W3C Datetime a `dateModified` z JSON-LD."""

from __future__ import annotations

import json
import re
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

W3C_DT = re.compile(
    r"^(\d{4}-\d{2}-\d{2})"
    r"(?:T(\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:\d{2}))?$"
)
LD_JSON = re.compile(
    r"<script\b[^>]*type=[\"']application/ld\+json[\"'][^>]*>(.*?)</script>",
    re.DOTALL | re.IGNORECASE,
)
PAGE_TYPES = frozenset({
    "Article", "BlogPosting", "NewsArticle", "TechArticle",
    "WebPage", "ProfilePage", "AboutPage", "ContactPage", "FAQPage", "ItemPage",
})


@dataclass(frozen=True)
class ParsedDate:
    """Rozebrané datum nebo čas ve formátu W3C Datetime."""

    raw: str
    has_time: bool
    dt_utc: datetime | None
    local_date: date


def tag_name(element: ET.Element) -> str:
    """Název prvku XML bez jmenného prostoru."""
    return element.tag.rsplit("}", 1)[-1]


def parse_w3c_datetime(raw: str) -> ParsedDate | None:
    """Rozebere W3C Datetime (`YYYY-MM-DD` nebo plný čas s `Z`/`±hh:mm`)."""
    text = raw.strip()
    match = W3C_DT.match(text)
    if not match:
        return None
    day_s, time_s, tz_s = match.groups()
    try:
        if time_s is None:
            return ParsedDate(text, False, None, date.fromisoformat(day_s))
        tz_norm = "+00:00" if tz_s == "Z" else tz_s
        parsed = datetime.fromisoformat(f"{day_s}T{time_s}{tz_norm}")
        return ParsedDate(text, True, parsed.astimezone(UTC), parsed.date())
    except ValueError:
        return None


def as_utc_sort_key(parsed: ParsedDate) -> datetime:
    """Časový klíč pro porovnání a řazení `ParsedDate`."""
    if parsed.dt_utc is not None:
        return parsed.dt_utc
    day = parsed.local_date
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def is_future(parsed: ParsedDate, now_utc: datetime, today_local: date) -> bool:
    """Vrátí True, pokud je datum novější než referenční okamžik."""
    if parsed.dt_utc is not None:
        return parsed.dt_utc > now_utc + timedelta(minutes=5)
    return parsed.local_date > today_local


def dates_match(first: ParsedDate, second: ParsedDate) -> bool:
    """Ověří shodu kalendářního data s ohledem na časovou zónu."""
    if first.dt_utc is not None and second.dt_utc is not None:
        return first.dt_utc.date() == second.dt_utc.date() or first.local_date == second.local_date
    if first.dt_utc is not None:
        return second.local_date in {first.local_date, first.dt_utc.date()}
    if second.dt_utc is not None:
        return first.local_date in {second.local_date, second.dt_utc.date()}
    return first.local_date == second.local_date


def _iter_page_nodes(obj: Any) -> list[dict[str, Any]]:
    nodes: list[dict[str, Any]] = []
    if isinstance(obj, list):
        for item in obj:
            nodes.extend(_iter_page_nodes(item))
    elif isinstance(obj, dict):
        graph = obj.get("@graph")
        if isinstance(graph, list):
            nodes.extend(_iter_page_nodes(graph))
        kind = obj.get("@type")
        kinds = kind if isinstance(kind, list) else [kind]
        if any(isinstance(k, str) and k in PAGE_TYPES for k in kinds):
            nodes.append(obj)
    return nodes


@dataclass
class CheckContext:
    """Sdílený stav kontroly jednoho sestaveného webu."""

    dist: Path
    now_utc: datetime
    today_local: date
    chyby: list[str]
    varovani: list[str]


def _is_date_only_precision(parsed: ParsedDate) -> bool:
    if not parsed.has_time or parsed.dt_utc is None:
        return True
    ts = parsed.dt_utc
    return ts.hour == 0 and ts.minute == 0 and ts.second == 0 and ts.microsecond == 0


def check_clusters(entries: list[ParsedDate], ctx: CheckContext) -> None:
    """Odhalí hromadný čas buildu/checkoutu nebo podezřelé dnešní datum."""
    total = len(entries)
    if total < 5:
        return
    times = sorted(
        p.dt_utc for p in entries if p.dt_utc is not None and not _is_date_only_precision(p)
    )
    if len(times) >= 5:
        left = best = 0
        for right, ts in enumerate(times):
            while (ts - times[left]).total_seconds() > 60:
                left += 1
            best = max(best, right - left + 1)
        if best / total >= 0.8:
            ctx.chyby.append(
                f"hromadné časové razítko v okně 60 s u {best}/{total} URL "
                "(pravděpodobný čas buildu nebo mtime)"
            )
    if total >= 10:
        day_only = Counter(p.local_date for p in entries if _is_date_only_precision(p))
        today_cnt = day_only.get(ctx.today_local, 0)
        if today_cnt / total >= 0.8:
            ctx.varovani.append(
                f"{today_cnt}/{total} URL má dnešní datum {ctx.today_local} bez času "
                "(ověř, že nejde o hromadný přepis)"
            )


def jsonld_date_modified(html_path: Path) -> list[str]:
    """Vytáhne hodnoty `dateModified` z bloků JSON-LD reprezentujících stránku."""
    text = html_path.read_text("utf-8", errors="replace")
    found: list[str] = []
    for raw_json in LD_JSON.findall(text):
        try:
            data = json.loads(raw_json)
        except json.JSONDecodeError:
            continue
        for node in _iter_page_nodes(data):
            val = node.get("dateModified")
            if isinstance(val, str) and val.strip():
                found.append(val.strip())
    return found
