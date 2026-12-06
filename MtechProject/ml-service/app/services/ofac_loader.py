from dataclasses import dataclass
from pathlib import Path
import csv
import urllib.request
import xml.etree.ElementTree as ET


@dataclass(frozen=True)
class OfacEntry:
    name: str
    program: str
    country: str
    aliases: list[str]


def _tag_endswith(element: ET.Element, expected: str) -> bool:
    return element.tag.lower().endswith(expected.lower())


def _text_or_empty(element: ET.Element | None) -> str:
    if element is None or element.text is None:
        return ""
    return element.text.strip()


def parse_ofac_xml(content: bytes) -> list[OfacEntry]:
    root = ET.fromstring(content)
    entries: list[OfacEntry] = []

    for node in root.iter():
        if not _tag_endswith(node, "sdnEntry"):
            continue

        first_name = ""
        last_name = ""
        programs: list[str] = []
        countries: list[str] = []
        aliases: list[str] = []

        for child in node.iter():
            if _tag_endswith(child, "firstName"):
                first_name = _text_or_empty(child)
            elif _tag_endswith(child, "lastName"):
                last_name = _text_or_empty(child)
            elif _tag_endswith(child, "program"):
                text = _text_or_empty(child)
                if text:
                    programs.append(text)
            elif _tag_endswith(child, "country"):
                text = _text_or_empty(child)
                if text:
                    countries.append(text)
            elif "aka" in child.tag.lower() or _tag_endswith(child, "alias"):
                text = _text_or_empty(child)
                if text:
                    aliases.append(text)

        candidate_name = " ".join(part for part in [first_name, last_name] if part).strip()
        if not candidate_name:
            candidate_name = _text_or_empty(next((x for x in node.iter() if _tag_endswith(x, "lastName")), None))

        if not candidate_name:
            continue

        entries.append(
            OfacEntry(
                name=candidate_name,
                program=programs[0] if programs else "UNKNOWN",
                country=countries[0] if countries else "UNKNOWN",
                aliases=sorted(set(aliases)),
            )
        )

    return entries


def load_ofac_from_url(source_url: str, timeout_seconds: int = 12) -> list[OfacEntry]:
    request = urllib.request.Request(source_url, headers={"User-Agent": "OFAC-ML-Service/0.1"})
    with urllib.request.urlopen(request, timeout=timeout_seconds) as response:
        content = response.read()
    return parse_ofac_xml(content)


def load_ofac_seed(seed_path: Path) -> list[OfacEntry]:
    if not seed_path.exists():
        return []

    entries: list[OfacEntry] = []
    with seed_path.open(mode="r", encoding="utf-8") as csv_file:
        reader = csv.DictReader(csv_file)
        for row in reader:
            name = (row.get("name") or "").strip()
            if not name:
                continue
            entries.append(
                OfacEntry(
                    name=name,
                    program=(row.get("program") or "UNKNOWN").strip(),
                    country=(row.get("country") or "UNKNOWN").strip(),
                    aliases=[
                        alias.strip()
                        for alias in (row.get("aliases") or "").split("|")
                        if alias.strip()
                    ],
                )
            )

    return entries
