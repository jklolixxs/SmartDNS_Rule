"""Build a complete release-rules snapshot from the three upstreams."""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
from time import sleep
from urllib.request import urlopen

from .rules import clash_rules, normalize, read_categories, text_rules


BLACKMATRIX = "https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/rule/Clash"
LOYAL = "https://raw.githubusercontent.com/Loyalsoldier/v2ray-rules-dat/release"
V2FLY = "https://github.com/v2fly/domain-list-community/releases/latest/download/dlc.dat_plain.yml"
RELEASE = Path("build/release-rules")
SOURCES = ("blackmatrix7", "Loyalsoldier", "v2fly")


def download(url: str) -> bytes:
    for attempt in range(4):
        try:
            with urlopen(url, timeout=60) as response:
                return response.read()
        except OSError as error:
            if attempt == 3:
                raise RuntimeError(f"Download failed: {url}") from error
            sleep(2 ** attempt)


def load_clash(name: str) -> tuple[str, set[str]]:
    data = download(f"{BLACKMATRIX}/{name}/{name}.list")
    return name, clash_rules(data.decode("utf-8-sig"))


def source_rules(source: str, services: dict) -> dict[str, set[str]]:
    selected = {name for group in services.values() for names in group.values() for name in names}
    if source == "blackmatrix7":
        with ThreadPoolExecutor(max_workers=6) as pool:
            data = dict(pool.map(load_clash, sorted(selected | {"ChinaMax", "Global"})))
        data["china"] = data.pop("ChinaMax")
        data["global"] = data.pop("Global")
    elif source == "Loyalsoldier":
        data = read_categories(download(f"{LOYAL}/geosite.yml"), selected | {"category-ai-!cn"})
        for name, upstream in (("china", "direct"), ("global", "proxy")):
            lines = download(f"{LOYAL}/{upstream}-list.txt").decode("utf-8-sig").splitlines()
            data[name] = text_rules(lines, exclude_cn=name == "global")
    else:
        selected.update({"category-ai-!cn", "geolocation-cn", "tld-cn", "geolocation-!cn", "tld-!cn"})
        data = read_categories(download(V2FLY), selected)
        data["china"] = data["geolocation-cn"] | data["tld-cn"]
        data["global"] = data["geolocation-!cn"] | data["tld-!cn"]
    for name, entries in data.items():
        if not entries:
            raise ValueError(f"No usable domains in {source}/{name}")
    return data


def generate(services: dict, data: dict[str, set[str]]) -> dict[str, set[str]]:
    files = {name: normalize(data[name]) for name in ("china", "global")}
    for group, mapping in services.items():
        combined = set()
        if group == "ai":
            combined.update(data.get("category-ai-!cn", ()))
        for service, names in mapping.items():
            entries = normalize(set().union(*(data[name] for name in names)))
            files[f"{group}/{service}"] = entries
            combined.update(entries)
        files[group] = normalize(combined)
    return files


def write_index(directory: Path, counts: dict[str, dict[str, int]]) -> None:
    repository = os.getenv("GITHUB_REPOSITORY", "jklolixxs/SmartDNS_Rule")
    raw = f"https://raw.githubusercontent.com/{repository}/release-rules"
    lines = ["# SmartDNS 规则索引", "",
             f"[配置示例](https://github.com/{repository}/tree/main#快速使用) · "
             f"[上游分类对照](https://github.com/{repository}/blob/main/configs/categories.json)", "",
             "点击条数下载对应的 domain-set 文件。横线表示此来源未选取该服务。", ""]
    for group, title in (("", "分流与汇总"), ("ai", "AI"), ("media", "流媒体")):
        lines.extend([f"## {title}", "", "| 文件 | blackmatrix7 | Loyalsoldier | v2fly |",
                      "| :--- | ---: | ---: | ---: |"])
        for key, sources in sorted(counts.items()):
            if key.rpartition("/")[0] != group:
                continue
            path = f"{key}-list.conf"
            cells = [f"[{sources[s]:,}]({raw}/{s}/{path})" if s in sources else "—" for s in SOURCES]
            lines.append("| `" + path + "` | " + " | ".join(cells) + " |")
        lines.append("")
    (directory / "README.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


def main() -> None:
    config = json.loads(Path("configs/categories.json").read_text(encoding="utf-8"))
    staging = RELEASE.with_name("staging")
    if staging.exists():
        shutil.rmtree(staging)
    counts = {}
    for source in SOURCES:
        services = config["blackmatrix7" if source == "blackmatrix7" else "community"]
        files = generate(services, source_rules(source, services))
        for key, entries in files.items():
            if not entries:
                raise ValueError(f"Empty domain set: {source}/{key}")
            path = staging / source / f"{key}-list.conf"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("\n".join(sorted(entries)) + "\n", encoding="ascii", newline="\n")
            counts.setdefault(key, {})[source] = len(entries)
        print(f"{source}: {len(files)} files, AI {len(files['ai'])}, media {len(files['media'])}")
    write_index(staging, counts)
    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    staging.rename(RELEASE)


if __name__ == "__main__":
    main()
