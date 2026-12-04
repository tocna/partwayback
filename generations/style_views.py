from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .styles import CATALOG, COLORS


class StyleListView(APIView):
    """GET /api/generations/styles/  (public). Prompts are never sent to the app.

    styles: category is "men", "women" or "any".
    colors: group is "original", "natural", "fashion" or "blended".
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(
            {
                "styles": [
                    {"id": slug, "name": name, "category": category}
                    for slug, name, category, _ in CATALOG
                ],
                "colors": [
                    {"id": slug, "name": name, "group": group}
                    for slug, name, group, _ in COLORS
                ],
            }
        )