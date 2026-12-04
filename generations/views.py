from django.shortcuts import get_object_or_404
from django.utils.dateparse import parse_datetime
from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from credits.exceptions import InsufficientCredits

from . import images, services, storage
from .models import Generation
from .styles import COLOR_SLUGS, DEFAULT_COLOR, STYLE_SLUGS


class GenerationListCreateView(APIView):
    """
    POST /api/generations/   multipart: image (file), style (text), color (text, optional). Returns 202.
    GET  /api/generations/?limit=20&before=<iso timestamp>   history, newest first.
    """

    parser_classes = [MultiPartParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "generate"

    def get_throttles(self):
        # Only limit creating generations, not reading history.
        return super().get_throttles() if self.request.method == "POST" else []

    def post(self, request):
        style = (request.data.get("style") or "").strip()
        color = (request.data.get("color") or DEFAULT_COLOR).strip()
        upload = request.FILES.get("image")

        if not upload:
            return Response({"detail": "An image file is required."}, status=400)
        if style not in STYLE_SLUGS:
            return Response({"detail": "Unknown style."}, status=400)
        if color not in COLOR_SLUGS:
            return Response({"detail": "Unknown colour."}, status=400)

        try:
            clean = images.clean_image(upload)
        except images.InvalidImage as exc:
            return Response({"detail": str(exc)}, status=400)

        try:
            gen = services.start_generation(request.user.id, request.user.email, style, clean, color)
        except InsufficientCredits as exc:
            return Response(
                {"detail": "Not enough credits.", "required": exc.required, "available": exc.available},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )
        except services.GenerationStartError:
            return Response(
                {"detail": "Could not start the generation. Your credit was refunded."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(services.serialize_many([gen])[0], status=status.HTTP_202_ACCEPTED)

    def get(self, request):
        try:
            limit = min(max(int(request.query_params.get("limit", 20)), 1), 50)
        except ValueError:
            limit = 20

        qs = Generation.objects.filter(user_id=request.user.id)
        raw_before = request.query_params.get("before")
        if raw_before:
            try:
                before = parse_datetime(raw_before)
            except ValueError:
                before = None
            if before:
                qs = qs.filter(created_at__lt=before)

        gens = list(qs[:limit])

        # Finish or fail any job still marked processing, so a user who closed
        # the app mid generation does not stay stuck or lose a credit.
        gens = [
            services.refresh_generation(g) if g.status == Generation.Status.PROCESSING else g
            for g in gens
        ]

        return Response(
            {
                "results": services.serialize_many(gens),
                "next_before": gens[-1].created_at if len(gens) == limit else None,
            }
        )


class GenerationDetailView(APIView):
    """
    GET    /api/generations/<id>/   status (poll this every 2 to 3 seconds while processing)
    DELETE /api/generations/<id>/   delete the generation and its stored images
    """

    def get_object(self, request, pk):
        return get_object_or_404(Generation, pk=pk, user_id=request.user.id)

    def get(self, request, pk):
        gen = services.refresh_generation(self.get_object(request, pk))
        return Response(services.serialize_many([gen])[0])

    def delete(self, request, pk):
        gen = self.get_object(request, pk)
        if gen.status == Generation.Status.PROCESSING:
            return Response({"detail": "Wait for this generation to finish first."}, status=409)
        try:
            storage.delete([gen.original_path, gen.result_path])
        except storage.StorageError:
            return Response({"detail": "Could not delete the stored images."}, status=502)
        gen.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)