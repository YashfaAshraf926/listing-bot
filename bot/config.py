"""Load and validate config.yaml plus environment variables from .env.

Everything the bot needs at runtime goes through `load_config()`, so a bad
value fails early with one clear message instead of deep inside a generator.
"""
from __future__ import annotations

import os
import re
from pathlib import Path

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, ValidationError, field_validator, model_validator

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"

_HEX_COLOUR = re.compile(r"^[0-9A-Fa-f]{6}$")


class ConfigError(Exception):
    """Raised when config.yaml is missing or invalid."""


def _check_hex(value: str) -> str:
    if not isinstance(value, str) or not _HEX_COLOUR.match(value):
        raise ValueError(f"'{value}' is not a 6-digit hex color like '1F3D2B'")
    return value.upper()


class BrandConfig(BaseModel):
    shop_name: str = Field(min_length=1)
    primary: str
    accent: str
    background: str
    soft_accent: str
    ink: str
    muted: str
    border: str
    surface: str
    canvas: str
    input_fill: str
    primary_tint: str
    accent_tint: str
    positive: str
    negative: str
    muted_series: str
    chart_palette: list[str] = Field(min_length=4)

    @field_validator(
        "primary", "accent", "background", "soft_accent", "ink", "muted", "border",
        "surface", "canvas", "input_fill", "primary_tint", "accent_tint", "positive", "negative", "muted_series",
    )
    @classmethod
    def _colour(cls, value: str) -> str:
        return _check_hex(value)

    @field_validator("chart_palette")
    @classmethod
    def _palette(cls, values: list[str]) -> list[str]:
        return [_check_hex(v) for v in values]


class TypographyConfig(BaseModel):
    font: str = Field(min_length=1)


class SpreadsheetConfig(BaseModel):
    default_currency: str = Field(min_length=1, max_length=4)
    currency_choices: list[str] = Field(min_length=1)
    default_year: int | None = Field(default=None, ge=2000, le=2100)

    @field_validator("currency_choices")
    @classmethod
    def _choices(cls, values: list[str]) -> list[str]:
        for v in values:
            # Commas would break the Excel list-validation formula
            if not v or "," in v or len(v) > 4:
                raise ValueError(f"invalid currency choice '{v}'")
        return values


class HeroConfig(BaseModel):
    width_px: int = Field(ge=3000, le=10000)
    aspect_ratio: str = "16:10"
    full_width_px: int = Field(ge=3000, le=10000)

    @field_validator("aspect_ratio")
    @classmethod
    def _ratio(cls, value: str) -> str:
        match = re.fullmatch(r"\s*(\d{1,2})\s*:\s*(\d{1,2})\s*", value)
        if not match or int(match.group(1)) == 0 or int(match.group(2)) == 0:
            raise ValueError(f"'{value}' is not a ratio like '16:10'")
        return f"{int(match.group(1))}:{int(match.group(2))}"

    @property
    def aspect(self) -> float:
        width, height = self.aspect_ratio.split(":")
        return int(width) / int(height)


class ImagesConfig(BaseModel):
    count: int = 10
    size_px: int = Field(default=3000, ge=2000, le=6000)

    @field_validator("count")
    @classmethod
    def _count(cls, value: int) -> int:
        if value not in (5, 10):
            raise ValueError("images.count must be 5 or 10")
        return value


class VideoShotConfig(BaseModel):
    image: int | None = Field(default=None, ge=1, le=10)
    detail: int | None = Field(default=None, ge=1, le=2)

    @model_validator(mode="after")
    def _one_source(self) -> "VideoShotConfig":
        if (self.image is None) == (self.detail is None):
            raise ValueError("each video shot needs exactly one of 'image' or 'detail'")
        return self


class VideoConfig(BaseModel):
    width: int = Field(default=1920, ge=320, le=3840)
    height: int = Field(default=1440, ge=240, le=2880)
    fps: int = Field(default=30, ge=12, le=60)
    shot_s: float = Field(default=1.3, ge=0.8, le=3)
    last_shot_s: float = Field(default=1.9, ge=1.5, le=4)
    transition_s: float = Field(default=0.3, ge=0.25, le=0.35)
    min_duration_s: float = 8
    max_duration_s: float = 10
    shots: list[VideoShotConfig] = Field(min_length=2)

    @field_validator("shots")
    @classmethod
    def _opening(cls, shots: list[VideoShotConfig]) -> list[VideoShotConfig]:
        if shots[0].image != 1:
            raise ValueError("the video must open on image 1 (the thumbnail)")
        images = [s.image for s in shots if s.image is not None]
        details = [s.detail for s in shots if s.detail is not None]
        if len(set(images)) != len(images) or len(set(details)) != len(details):
            raise ValueError("each listing image or detail shot may appear only once in the video")
        return shots

    @model_validator(mode="after")
    def _duration(self) -> "VideoConfig":
        total = self.shot_s * (len(self.shots) - 1) + self.last_shot_s
        if not self.min_duration_s <= total <= self.max_duration_s:
            raise ValueError(f"video.shots give {total:.1f}s; must be {self.min_duration_s:g}-"
                             f"{self.max_duration_s:g}s")
        if self.last_shot_s - self.transition_s / 2 < 1.5:
            raise ValueError("the last shot must hold for at least 1.5s after fading in")
        return self

    @property
    def duration_s(self) -> float:
        return self.shot_s * (len(self.shots) - 1) + self.last_shot_s

class PathsConfig(BaseModel):
    output_dir: Path
    assets_dir: Path
    data_dir: Path
    logs_dir: Path
    cache_dir: Path


class LibreOfficeConfig(BaseModel):
    soffice_path: str = ""
    timeout_seconds: int = Field(default=180, ge=10, le=1800)


class SampleDataConfig(BaseModel):
    seed: int


class AppConfig(BaseModel):
    brand: BrandConfig
    typography: TypographyConfig
    spreadsheet: SpreadsheetConfig
    hero: HeroConfig
    images: ImagesConfig
    video: VideoConfig
    paths: PathsConfig
    libreoffice: LibreOfficeConfig
    sample_data: SampleDataConfig

    def resolve(self, path: Path) -> Path:
        """Make a configured path absolute relative to the project root."""
        return path if path.is_absolute() else PROJECT_ROOT / path


DEFAULT_BRAND_NAME = "Your Shop Name"


def brand_name() -> str:
    """The shop name shown on products and listing images: BRAND_NAME in .env, else a placeholder."""
    load_dotenv(PROJECT_ROOT / ".env")
    name = os.environ.get("BRAND_NAME", "").strip() or DEFAULT_BRAND_NAME
    if len(name) > 60:
        raise ConfigError("BRAND_NAME in .env is too long (60 characters at most).")
    return name


def load_config(path: Path = DEFAULT_CONFIG_PATH) -> AppConfig:
    """Read .env (if present) and validate config.yaml into an AppConfig."""
    load_dotenv(PROJECT_ROOT / ".env")
    if not path.is_file():
        raise ConfigError(f"Config file not found: {path}")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    except yaml.YAMLError as exc:
        raise ConfigError(f"config.yaml is not valid YAML: {exc}") from exc
    try:
        raw.setdefault("brand", {})["shop_name"] = brand_name()      # BRAND_NAME in .env wins
        config = AppConfig.model_validate(raw)
    except ValidationError as exc:
        raise ConfigError(f"config.yaml has invalid values:\n{exc}") from exc
    if config.spreadsheet.default_currency not in config.spreadsheet.currency_choices:
        raise ConfigError("spreadsheet.default_currency must be one of spreadsheet.currency_choices")
    return config
