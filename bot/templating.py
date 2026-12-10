"""Jinja environment that gives every template the shop name as {{ shop_name }} (BRAND_NAME in .env)."""
from __future__ import annotations

from jinja2 import Environment

from bot.config import brand_name


class BrandEnvironment(Environment):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.globals["shop_name"] = brand_name()
