"""Pipeline stage 8a: the listing images for one product.

Output: <product folder>/02 Listing Images/01_Main_Thumbnail.png ... (3000x3000, one
standalone image per file). Intermediate renders and a manifest with the
measured headline metrics go to <product folder>/_work/ for QA.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from pathlib import Path

from bot.config import PROJECT_ROOT, AppConfig
from bot.generators.package import SourceFiles
from bot.generators.xlsx_gen import Variant, make_context
from bot.layout import IMAGE_PATTERN, ProductFolder
from bot.images.content import ListingContent
from bot.images.plan import plan_images
from bot.images.render import RenderedImage, TemplateRenderer
from bot.images.renders import Render, make_renders
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

MANIFEST_NAME = "listing_images.json"
FONTS_DIR = PROJECT_ROOT / "assets" / "fonts"


@dataclass(frozen=True)
class ListingImages:
    folder: Path
    images: tuple[RenderedImage, ...]
    manifest: Path
    renders: dict[str, Render]          # real sheet renders (also used by the video)

    @property
    def paths(self) -> list[Path]:
        return [image.path for image in self.images]


def build_listing_images(content: ListingContent, source: SourceFiles, config: AppConfig,
                         office: LibreOffice, only: int | None = None) -> ListingImages:
    """All listing images, or with `only` the first N (the preview the owner approves first)."""
    layout = ProductFolder(source.folder)
    work, images_dir = layout.work, layout.images_dir
    extras = {p.stem: p for p in source.extras}                    # e.g. the A4 or Monday-start PDFs
    renders = make_renders({Variant.SAMPLE: source.sample, Variant.BLANK: source.blank, **extras,
                            **source.previews},
                           content.renders, office, work / "renders")
    renders.update(make_screen_renders(content, renders, config, work / "screens"))
    renders.update(make_photo_renders(content, renders, config.resolve(config.paths.assets_dir), work / "photos"))
    specs = plan_images(content, renders, config.images.count)
    if only is not None:
        specs = specs[:only]

    images_dir.mkdir(parents=True, exist_ok=True)
    for stale in images_dir.glob(IMAGE_PATTERN):                  # re-runs never leave old images
        stale.unlink()
    with TemplateRenderer(config, FONTS_DIR, work / "html") as renderer:
        rendered = tuple(renderer.render(spec, content, renders, images_dir) for spec in specs)

    manifest = work / MANIFEST_NAME
    manifest.write_text(json.dumps([image.as_dict() for image in rendered], indent=2), encoding="utf-8")
    return ListingImages(images_dir, rendered, manifest, renders)


def make_screen_renders(content, renders: dict[str, Render], config: AppConfig, out_dir: Path) -> dict[str, Render]:
    """App screens drawn in HTML with our real renders inside (for laptop or phone photos)."""
    screens = getattr(content, "screens", ())
    if not screens:
        return {}
    from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
    from bot.templating import BrandEnvironment
    from playwright.sync_api import sync_playwright

    from bot.images.render import TEMPLATES_DIR
    env = BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                      autoescape=select_autoescape(["html"]))
    out_dir.mkdir(parents=True, exist_ok=True)
    out: dict[str, Render] = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            for screen in screens:
                html = env.get_template(f"{screen.template}.html").render(
                    d=screen.values, fonts=FONTS_DIR.resolve().as_uri(), brand=config.brand,
                    r={name: {"src": r.path.resolve().as_uri(), "aspect": r.aspect} for name, r in renders.items()})
                html_path = out_dir / f"{screen.name}.html"
                html_path.write_text(html, encoding="utf-8")
                page = browser.new_page(viewport={"width": screen.width, "height": screen.height}, device_scale_factor=2)
                try:
                    page.goto(html_path.resolve().as_uri(), wait_until="load")
                    page.evaluate("document.fonts.ready")
                    path = out_dir / f"{screen.name}.png"
                    page.screenshot(path=str(path), full_page=False)
                finally:
                    page.close()
                out[screen.name] = Render(screen.name, path, screen.width * 2, screen.height * 2, {})
                log.info("Screen %s", screen.name)
        finally:
            browser.close()
    return out


def make_photo_renders(content, renders: dict[str, Render], assets_dir: Path, out_dir: Path) -> dict[str, Render]:
    """The listing's photo scenes: our real card renders printed onto the owner's photos (photo_mockup)."""
    import numpy as np
    from PIL import Image

    from bot.images.photo_mockup import compose
    scenes = getattr(content, "photos", ())
    if not scenes:
        return {}
    needed = {p.render for scene in scenes for p in scene.placements}
    missing = needed - set(renders)
    if missing:
        raise ValueError(f"Photo scenes need renders: {', '.join(sorted(missing))}")
    designs = {name: np.asarray(Image.open(renders[name].path).convert("RGB")) for name in needed}
    out: dict[str, Render] = {}
    for scene in scenes:
        path = compose(scene, assets_dir / scene.photo, designs, out_dir / f"{scene.name}.png",
                       debug_dir=out_dir / "detected")
        out[scene.name] = Render(scene.name, path, scene.size, scene.size, {})
        log.info("Photo scene %s", scene.name)
    return out


def listing_year(config: AppConfig) -> int:
    """Year shown in the Sample file (month-tab titles are found by it)."""
    return make_context(config, Variant.SAMPLE).year
