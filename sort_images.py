"""Watch raw-images and sort files into assets/images by filename keywords."""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw-images"
IMAGE_ROOT = ROOT / "assets" / "images"
FOLDERS = {
    "hero": IMAGE_ROOT / "hero",
    "about": IMAGE_ROOT / "about",
    "portfolio": IMAGE_ROOT / "portfolio",
}
MANIFEST = IMAGE_ROOT / "manifest.json"

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif", ".svg", ".bmp"}
SKIP_SUFFIX = {".crdownload", ".tmp", ".part", ".download"}

HERO_WORDS = ("hero", "banner", "header", "cover", "splash")
ABOUT_WORDS = ("about", "team", "story", "founder")
PORTFOLIO_WORDS = ("portfolio", "gallery", "project", "work")
RESORT_WORDS = {
    "saray-munnar": ("saray",),
    "nature-green": ("nature-green", "naturegreen", "nature"),
    "lake-view": ("lake",),
    "ice-mist": ("ice-mist", "icemist", "ice", "mist"),
    "grand-valley": ("grand-valley", "grandvalley", "grand", "valley"),
    "rosa-mystica": ("rosa", "mystica"),
}


def ensure_dirs() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    for path in FOLDERS.values():
        path.mkdir(parents=True, exist_ok=True)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def unique_path(dest_dir: Path, filename: str) -> Path:
    stem = Path(filename).stem
    suffix = Path(filename).suffix.lower()
    candidate = dest_dir / f"{stem}{suffix}"
    n = 2
    while candidate.exists():
        candidate = dest_dir / f"{stem}-{n}{suffix}"
        n += 1
    return candidate


def wait_until_stable(path: Path, tries: int = 8) -> bool:
    last = -1
    for _ in range(tries):
        try:
            size = path.stat().st_size
        except OSError:
            return False
        if size == last and size > 0:
            return True
        last = size
        time.sleep(0.2)
    return path.exists()


def classify(filename: str) -> tuple[str, list[str]]:
    name = slug(Path(filename).stem)
    resorts = [
        resort_id
        for resort_id, words in RESORT_WORDS.items()
        if any(word in name for word in words)
    ]

    if any(word in name for word in HERO_WORDS):
        return "hero", resorts
    if any(word in name for word in ABOUT_WORDS):
        return "about", resorts
    return "portfolio", resorts


def list_folder(folder: str) -> list[dict[str, str]]:
    path = FOLDERS[folder]
    items = []
    for file in sorted(path.iterdir()):
        if file.name.startswith(".") or file.suffix.lower() not in IMAGE_EXT:
            continue
        rel = file.relative_to(ROOT).as_posix()
        items.append({"file": file.name, "url": rel, "resorts": []})
    return items


def rebuild_manifest() -> dict:
    ensure_dirs()
    data = {
        "hero": list_folder("hero"),
        "about": list_folder("about"),
        "portfolio": list_folder("portfolio"),
        "resorts": {key: [] for key in RESORT_WORDS},
    }

    for bucket in ("hero", "about", "portfolio"):
        for item in data[bucket]:
            _, resorts = classify(item["file"])
            item["resorts"] = resorts
            for resort_id in resorts:
                data["resorts"][resort_id].append(item)

    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return data


def process_raw() -> int:
    ensure_dirs()
    moved = 0
    for path in list(RAW.iterdir()):
        if not path.is_file() or path.name.startswith("."):
            continue
        if path.suffix.lower() in SKIP_SUFFIX:
            continue
        if path.suffix.lower() not in IMAGE_EXT:
            continue
        if not wait_until_stable(path):
            continue

        folder, _resorts = classify(path.name)
        dest = unique_path(FOLDERS[folder], path.name)
        shutil.move(str(path), str(dest))
        print(f"sorted: {path.name} -> assets/images/{folder}/{dest.name}", flush=True)
        moved += 1

    if moved or not MANIFEST.exists():
        rebuild_manifest()
    else:
        rebuild_manifest()
    return moved


def watch(poll_seconds: float = 1.0) -> None:
    ensure_dirs()
    rebuild_manifest()
    print(f"Watching {RAW} — drop files named with hero, about, portfolio, or a resort.", flush=True)
    while True:
        process_raw()
        time.sleep(poll_seconds)


if __name__ == "__main__":
    watch()
