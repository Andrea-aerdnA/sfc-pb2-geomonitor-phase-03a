import json
from unittest.mock import patch
import requests.exceptions
from events.models import Event, Visit

MOCK_EARTHQUAKES = [
    {   "id": "us7000m4wl",
        "magnitude": 5.4,
        "place": "10 km S of Test City",
        "time": "2026-02-10T12:00:00Z",
        "longitude": -120.5,
        "latitude": 35.9,
        "detail_url": "https://usgs.gov",
        "felt": 15,
        "tsunami": 0,
        "alert": "green",},
    {   "id": "us7000m999",
        "magnitude": 4.1,
        "place": "25 km E of Sample Town",
        "time": "2026-02-10T14:30:00Z",
        "longitude": -118.2,
        "latitude": 34.0,
        "detail_url": "https://usgs.gov",
        "felt": 3,
        "tsunami": 0,
        "alert": "",},]


def _seed_event(usgs_id="us7000m4wl"):

    return Event.objects.create(
        usgs_id=usgs_id,
        magnitude=5.4,
        place="10 km S of Test City",
        time="2026-02-10T12:00:00Z",
        latitude=35.9,
        longitude=-120.5,)


def test_visit_crud_lifecycle(client, db):
    _seed_event("us7000m4wl")

    create_payload = {"event_usgs_id": "us7000m4wl",
        "date": "2026-02-10",
        "transport": "train",
        "notes": "Initial site inspection.",}
    create_resp = client.post("/api/visits/",
        data=json.dumps(create_payload),
        content_type="application/json",)


    assert create_resp.status_code == 201
    created_data = create_resp.json()
    visit_id = created_data["id"]
    assert created_data["transport"] == "train"
    assert Visit.objects.count() == 1


    read_resp = client.get(f"/api/visits/{visit_id}/")
    assert read_resp.status_code == 200
    assert read_resp.json()["notes"] == "Initial site inspection."


    patch_payload = {"transport": "car","notes": "Follow-up sensor installation.",}

    update_resp = client.patch(
        f"/api/visits/{visit_id}/",
        data=json.dumps(patch_payload),
        content_type="application/json",)

    assert update_resp.status_code == 200


    read_updated_resp = client.get(f"/api/visits/{visit_id}/")
    assert read_updated_resp.status_code == 200
    updated_data = read_updated_resp.json()
    assert updated_data["transport"] == "car"
    assert updated_data["notes"] == "Follow-up sensor installation."
    assert updated_data["date"] == "2026-02-10"


    delete_resp = client.delete(f"/api/visits/{visit_id}/")
    assert delete_resp.status_code == 204
    assert Visit.objects.count() == 0


    read_deleted_resp = client.get(f"/api/visits/{visit_id}/")
    assert read_deleted_resp.status_code == 404


def test_visit_validation(client, db):
    _seed_event("us7000m4wl")


    missing_field_resp = client.post(
        "/api/visits/",
        data=json.dumps({"event_usgs_id": "us7000m4wl", "date": "2026-02-10"}),
        content_type="application/json",)

    assert missing_field_resp.status_code == 400
    assert "error" in missing_field_resp.json()


    unknown_event_resp = client.post(
        "/api/visits/",

        data=json.dumps(
            {"event_usgs_id": "nonexistent_id",
             "date": "2026-02-10",
             "transport": "car",} ),

        content_type="application/json",)
    assert unknown_event_resp.status_code == 400
    assert "error" in unknown_event_resp.json()
    assert Visit.objects.count() == 0


@patch("events.views.fetch_live_earthquakes", return_value=MOCK_EARTHQUAKES)
def test_import_events_success(mock_fetch, client, db):

    resp = client.post("/api/events/import/")

    assert resp.status_code == 200
    data = resp.json()
    assert data["created"] == 2
    assert data["existing"] == 0
    assert Event.objects.count() == 2
    assert Event.objects.filter(usgs_id="us7000m4wl").exists()
    assert Event.objects.filter(usgs_id="us7000m999").exists()


@patch("events.views.fetch_live_earthquakes", return_value=MOCK_EARTHQUAKES)
def test_import_events_idempotency(mock_fetch, client, db):

    first_resp = client.post("/api/events/import/")
    assert first_resp.status_code == 200
    assert first_resp.json()["created"] == 2
    assert Event.objects.count() == 2

    second_resp = client.post("/api/events/import/")
    assert second_resp.status_code == 200
    second_data = second_resp.json()
    assert second_data["created"] == 0
    assert second_data["existing"] == 2
    assert Event.objects.count() == 2


@patch("events.views.fetch_live_earthquakes",
    side_effect=requests.exceptions.Timeout("USGS timed out"),)


def test_import_events_failure(mock_fetch, client, db):
    resp = client.post("/api/events/import/")

    assert resp.status_code == 503
    assert "error" in resp.json()
    assert Event.objects.count() == 0
