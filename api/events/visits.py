import json
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Event, Visit





@csrf_exempt
def visits_view(request):
    if request.method == "GET":
        visits = Visit.objects.all()
        data = [
            {   "id": v.id,
                "event_usgs_id": v.event_usgs_id,
                "date": v.date,
                "notes": v.notes,
                "transport": v.transport,}
            for v in visits]



        return JsonResponse(data, safe=False)

    if request.method == "POST":
        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON."}, status=400)

        required_fields = ["event_usgs_id", "date", "transport"]
        for field in required_fields:
            if field not in body:
                return JsonResponse({"error": f"Missing required field: {field}"}, status=400)

        event_usgs_id = body["event_usgs_id"]
        date = str(body["date"]).strip()
        transport = body["transport"]
        notes = body.get("notes", "")

        if not date:
            return JsonResponse({"error": "Date cannot be empty."}, status=400)

        if not Event.objects.filter(usgs_id=event_usgs_id).exists():
            return JsonResponse(
                {"error": f"Event with usgs_id '{event_usgs_id}' does not exist."},
                status=400,
            )

        visit = Visit.objects.create(
            event_usgs_id=event_usgs_id,
            date=date,
            transport=transport,
            notes=notes,
        )

        return JsonResponse(
            {
                "id": visit.id,
                "event_usgs_id": visit.event_usgs_id,
                "date": visit.date,
                "notes": visit.notes,
                "transport": visit.transport,
            },
            status=201,
        )

    return JsonResponse({"error": "Method not allowed."}, status=405)






@csrf_exempt
def visit_detail(request, visit_id):

    try:
        visit = Visit.objects.get(pk=visit_id)
    except Visit.DoesNotExist:
        return JsonResponse({"error": "Visit not found."}, status=404)

    if request.method == "GET":
        return JsonResponse(
            {   "id": visit.id,
                "event_usgs_id": visit.event_usgs_id,
                "date": visit.date,
                "notes": visit.notes,
                "transport": visit.transport,})

    if request.method == "PATCH":

        try:
            body = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON."}, status=400)

        if not isinstance(body, dict):
            return JsonResponse({"error": "Request body must be a JSON object."}, status=400)


        if "event_usgs_id" in body:
            event_usgs_id = str(body["event_usgs_id"]).strip()

            if not event_usgs_id:
                return JsonResponse({"error": "event_usgs_id cannot be empty."}, status=400)

            if not Event.objects.filter(usgs_id=event_usgs_id).exists():
                return JsonResponse(
                    {"error": f"Event with usgs_id '{event_usgs_id}' does not exist."},
                    status=400,)

            visit.event_usgs_id = event_usgs_id

        if "date" in body:
            date = str(body["date"]).strip()
            if not date:
                return JsonResponse({"error": "Date cannot be empty."}, status=400)
            visit.date = date

        if "transport" in body:
            transport = str(body["transport"]).strip()
            if not transport:
                return JsonResponse({"error": "Transport cannot be empty."}, status=400)
            visit.transport = transport


        if "notes" in body:
            visit.notes = str(body["notes"])

        visit.save()

        return JsonResponse(
            {   "id": visit.id,
                "event_usgs_id": visit.event_usgs_id,
                "date": visit.date,
                "notes": visit.notes,
                "transport": visit.transport,},
            status=200,)

    if request.method == "DELETE":
        visit.delete()
        return HttpResponse(status=204)

    return JsonResponse({"error": "Method not allowed."}, status=405)
