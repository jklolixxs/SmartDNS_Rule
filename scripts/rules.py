"""Convert upstream domain rules to SmartDNS domain-set list entries."""

from collections.abc import Iterable
import re

import yaml


LABEL = re.compile(r"[a-z0-9_](?:[a-z0-9_-]{0,61}[a-z0-9_])?")


def domain_entry(value: str, exact: bool) -> str:
    domain = value.strip().lower().removesuffix(".")
    if not domain.isascii():
        domain = domain.encode("idna").decode("ascii")
    labels = domain.split(".")
    if (len(domain) > 253 or labels[-1].isdigit()
            or not all(LABEL.fullmatch(label) for label in labels)):
        return ""
    return "-." + domain if exact else domain


def normalize(entries: Iterable[str]) -> set[str]:
    # A suffix already covers an exact match for the same host.
    result = set(entries)
    result.discard("")
    return {entry for entry in result if not entry.startswith("-.") or entry[2:] not in result}


def clash_rules(text: str) -> set[str]:
    entries = set()
    for line in text.splitlines():
        kind, _, value = line.partition(",")
        if kind in ("DOMAIN", "DOMAIN-SUFFIX"):
            entries.add(domain_entry(value, exact=kind == "DOMAIN"))
    return normalize(entries)


def text_rules(lines: Iterable[str], *, exclude_cn: bool = False) -> set[str]:
    entries = set()
    for line in lines:
        rule, _, attributes = line.partition(":@")
        tags = attributes.split(",@")
        if "ads" in tags or (exclude_cn and "cn" in tags):
            continue
        kind, separator, value = rule.partition(":")
        if not separator:  # Plain lines in direct-list.txt and proxy-list.txt
            value, kind = rule, "domain"
        if kind in ("domain", "full"):
            entries.add(domain_entry(value, exact=kind == "full"))
    return normalize(entries)


def read_categories(data: bytes, selected: set[str]) -> dict[str, set[str]]:
    categories = {}
    for group in yaml.load(data, Loader=yaml.CSafeLoader)["lists"]:
        name = group["name"]
        if name not in selected:
            continue
        if len(group["rules"]) != group["length"]:
            raise ValueError(f"Incomplete category: {name}")
        categories[name] = text_rules(group["rules"], exclude_cn=name not in {"geolocation-cn", "tld-cn"})
    missing = selected - categories.keys()
    if missing:
        raise ValueError(f"Missing categories: {sorted(missing)}")
    return categories
