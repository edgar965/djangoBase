"""POST ``<hilfe>/logs/aktion/``: Meldungen aus dem Browser ins Protokoll (``Aktionslog``).

404, solange das Projekt das Aktionsprotokoll nicht einschaltet oder für ein Konto, das nicht
in ``aktionslog_konten`` steht. Ohne CSRF-Kennung, weil Seiten ohne Formular
keine haben; dafür nur Anfragen von eigenen Seiten. Geschrieben werden nur gekürzte Protokollzeilen.
"""

import json
from urllib.parse import urlsplit

from django.http import JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from ..aktionslog import Aktionslog


@method_decorator(csrf_exempt, name="dispatch")
class AktionslogView(View):
    #: Bytes je Anfrage.
    GRENZE = 1_000_000

    def post(self, request):
        if not Aktionslog.fuer(request):
            return JsonResponse({"ok": False, "fehler": "Nicht eingeschaltet."}, status=404)
        if not self._eigene_seite(request):
            return JsonResponse({"ok": False, "fehler": "Fremde Seite."}, status=403)
        if int(request.META.get("CONTENT_LENGTH") or 0) > self.GRENZE:
            return JsonResponse({"ok": False, "fehler": "Zu groß."}, status=413)
        try:
            zeilen = Aktionslog.schreiben(json.loads(request.body or b"{}"), request)
        except ValueError as fehler:
            return JsonResponse({"ok": False, "fehler": str(fehler)}, status=400)
        return JsonResponse({"ok": True, "zeilen": zeilen})

    @staticmethod
    def _eigene_seite(request) -> bool:
        herkunft = request.headers.get("Origin")
        if herkunft and urlsplit(herkunft).netloc != request.get_host():
            return False
        return request.headers.get("Sec-Fetch-Site", "same-origin") == "same-origin"
