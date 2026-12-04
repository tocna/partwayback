"""What things cost, in credits.

Every generation costs DEFAULT_GENERATION_COST (1) unless the style is listed here.
Example: STYLE_COSTS = {"hd_portrait": 2, "video_preview": 5}
"""

from django.conf import settings

STYLE_COSTS: dict[str, int] = {}


def cost_for_style(style_slug: str | None) -> int:
    return STYLE_COSTS.get(style_slug or "", settings.DEFAULT_GENERATION_COST)
