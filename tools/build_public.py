"""Build the static Cloudflare Pages output from an explicit allowlist."""
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
ROOT_FILES = (
    "index.html", "404.html", "CNAME", "_headers", "robots.txt", "humans.txt",
    "sitemap.xml", "llms.txt", "feed.xml", "site.webmanifest", "favicon.svg",
    "favicon-32.png", "favicon-180.png", "apple-touch-icon.png",
    "RPi-Midi-Controller.html", "RSS-reader.html", "assembling-a-3d-printer.html",
    "home-assistant-nanoclaw.html", "plotclock.html",
)
ASSETS = {
    "projects": {".html"}, "css": {".css"}, "js": {".js"},
    "img": {".png", ".jpg", ".jpeg", ".svg", ".webp", ".gif"},
    "videos": {".mp4", ".webm"},
}


def public_paths(root):
    for name in ROOT_FILES:
        path = root / name
        if path.is_file() and not path.is_symlink():
            yield path
    for folder, suffixes in ASSETS.items():
        directory = root / folder
        if directory.is_symlink():
            raise ValueError(f"Symlink directory: {folder}")
        for path in sorted(directory.rglob("*")):
            relative = path.relative_to(root)
            if any(part.startswith(".") for part in relative.parts):
                continue
            if path.is_symlink():
                raise ValueError(f"Symlink asset: {relative}")
            if path.is_file() and path.suffix.lower() in suffixes:
                yield path


def build(root, output):
    if output.is_symlink():
        raise ValueError("Output must not be a symlink")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    for source in public_paths(root):
        target = output / source.relative_to(root)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


if __name__ == "__main__":
    build(ROOT, ROOT / "public")
