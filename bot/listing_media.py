"""Pipeline stage 8: listing images + listing video for one keyword.

Uses the stage-5 source files (Blank, Sample) as the only source of product
visuals, so every image shows the real file.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from bot.config import AppConfig
from bot.generators.package import SourceFiles, product_root
from bot.layout import ProductFolder
from bot.generators.products import find_entry
from bot.generators.xlsx_gen import GeneratorError
from bot.images.content import VideoDetail
from bot.images.package import ListingImages, build_listing_images, listing_year
from bot.libreoffice import LibreOffice
from bot.video import ShotSource, VideoError, build_video, find_ffmpeg

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class ListingMedia:
    images: ListingImages
    video: Path


def existing_source_files(keyword: str, config: AppConfig, output_root: Path | None = None) -> SourceFiles:
    """Source files from an earlier run (for --stage media/drive); error if any is missing."""
    folder = product_root(keyword, config, output_root)
    files = find_entry(keyword).expected(folder)
    missing = [p.name for p in (*files.deliverables, files.hero, files.hero_full) if not p.is_file()]
    if missing:
        raise GeneratorError(f"Source files missing in {folder}: {', '.join(missing)}. "
                             "Run without --stage media first.")
    return files


def video_sources(config: AppConfig, images: ListingImages,
                  details: tuple[VideoDetail, ...]) -> list[ShotSource]:
    """The configured shot list, resolved to listing images and the product's close-ups."""
    by_number = {image_number(p): p for p in images.paths}
    sources = []
    for shot in config.video.shots:
        if shot.image is not None:
            if shot.image not in by_number:
                raise VideoError(f"Video shot uses image {shot.image}, but only images "
                                 f"{sorted(by_number)} were made (images.count).")
            sources.append(ShotSource(by_number[shot.image]))
        else:
            detail = details[shot.detail - 1]
            if detail.render not in images.renders:
                raise VideoError(f"Video close-up uses render '{detail.render}', which the listing step did not make.")
            sources.append(ShotSource(images.renders[detail.render].path, detail.motion, detail.focus))
    return sources


def build_listing_media(keyword: str, config: AppConfig, source: SourceFiles) -> ListingMedia:
    ffmpeg = find_ffmpeg()                                    # fail fast before rendering
    office = LibreOffice.from_config(config)
    content = find_entry(keyword).listing_content(listing_year(config))
    images = build_listing_images(content, source, config, office)

    video_path = ProductFolder(source.folder).create().video
    video = build_video(video_sources(config, images, content.video_details), video_path,
                        config.video, background=video_background(content, config), ffmpeg=ffmpeg,
                        backdrop=getattr(content, "video_backdrop", None))
    return ListingMedia(images, video)


def build_preview_images(keyword: str, config: AppConfig, count: int = 3) -> ListingImages:
    """Preview stage: only the first `count` listing images, from the existing source files (no video)."""
    if not 1 <= count <= 10:
        raise ValueError("Preview count must be 1-10.")
    source = existing_source_files(keyword, config)
    content = find_entry(keyword).listing_content(listing_year(config))
    return build_listing_images(content, source, config, LibreOffice.from_config(config), only=count)


def video_background(content, config: AppConfig) -> str:
    """The product's own video backdrop (its identity), else the brand's primary color."""
    identity = getattr(content, "identity", None)
    return getattr(identity, "video_background", None) or config.brand.primary


def image_number(path: Path) -> int:
    """'04_Lifestyle_Mockup.png' -> 4."""
    return int(path.name.split("_")[0])


def main(argv: list[str] | None = None) -> int:
    """python -m bot.listing_media preview "<keyword>" [--count 3]"""
    import argparse

    from bot.config import load_config
    from bot.logging_setup import setup_logging
    parser = argparse.ArgumentParser(prog="python -m bot.listing_media")
    parser.add_argument("cmd", choices=("preview",))
    parser.add_argument("keyword")
    parser.add_argument("--count", type=int, default=3)
    args = parser.parse_args(argv)
    config = load_config()
    setup_logging(config.resolve(config.paths.logs_dir))
    for path in build_preview_images(args.keyword, config, args.count).paths:
        print(path)
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())
