"""Build a ZIP-ready Chrome extension release package."""

from __future__ import annotations

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[2]
EXTENSION_DIR = ROOT / "extension"
DIST_DIR = ROOT / "platform" / "dist"


def package_extension(version: str = "1.0.0") -> Path:
    """Zip the extension directory into a release artifact."""

    DIST_DIR.mkdir(parents=True, exist_ok=True)
    archive_path = DIST_DIR / f"email-summarizer-extension-{version}.zip"
    with ZipFile(archive_path, "w", compression=ZIP_DEFLATED) as archive:
        for file_path in EXTENSION_DIR.rglob("*"):
            if file_path.is_file():
                archive.write(file_path, file_path.relative_to(ROOT))
    return archive_path


if __name__ == "__main__":
    print(package_extension())
