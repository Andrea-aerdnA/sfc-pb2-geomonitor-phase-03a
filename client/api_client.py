"""Functions for communicating with the GeoMonitor Django API."""

import requests

API_BASE_URL = "http://localhost:8000/api"


def get_events(min_magnitude=None, keyword=None, limit=None):
    """Fetch events from the Django API."""
    params = {}
    if min_magnitude is not None:
        params["min_magnitude"] = min_magnitude
    if keyword is not None:
        params["keyword"] = keyword
    if limit is not None:
        params["limit"] = limit

    response = requests.get(f"{API_BASE_URL}/events/", params=params, timeout=5)
    response.raise_for_status()
    return response.json().get("events", [])


def get_event(usgs_id):
    """Fetch a single event by USGS ID."""
    response = requests.get(f"{API_BASE_URL}/events/{usgs_id}/", timeout=5)
    if response.status_code == 404:
        return None
    response.raise_for_status()
    return response.json().get("event")


def get_live_earthquakes(min_magnitude=None, limit=None, period=None):
    """Fetch live earthquake data via the USGS proxy endpoint."""
    params = {}
    if min_magnitude is not None:
        params["min_magnitude"] = min_magnitude
    if limit is not None:
        params["limit"] = limit
    if period is not None:
        params["period"] = period

    response = requests.get(f"{API_BASE_URL}/earthquakes/live/", params=params, timeout=15)
    response.raise_for_status()
    return response.json().get("earthquakes", [])




def list_visits():
    try:
        response = requests.get(f"{API_BASE_URL}/visits/", timeout=5)
        response.raise_for_status()
        visits = response.json()

    except requests.RequestException as e:
        print(f"Error fetching visits: {e}")
        return

    if not visits:
        print("No visits recorded.")
        return

    for v in visits:
        print(f"[{v['id']}] Event: {v['event_usgs_id']} | "
            f"Date: {v['date']} | Transport: {v['transport']} | Notes: {v['notes']}")


def create_visit():
    try:
        events_resp = requests.get(f"{API_BASE_URL}/events/", timeout=5)
        events_resp.raise_for_status()
        events = events_resp.json().get("events", [])

    except requests.RequestException as e:
        print(f"Error fetching events: {e}")
        return

    if not events:
        print("No events in database. Run the 'import' command first.")
        return

    print("\nAvailable Events:")
    for idx, ev in enumerate(events[:15], start=1):
        print(f"  {idx}. {ev['usgs_id']} — M{ev['magnitude']} {ev['place']}")

    choice = input("\nEnter event number or USGS ID: ").strip()

    if choice.isdigit() and 1 <= int(choice) <= len(events[:15]):
        event_usgs_id = events[int(choice) - 1]["usgs_id"]
    else:
        event_usgs_id = choice

    date = input("Visit date (YYYY-MM-DD): ").strip()
    transport = input("Transport (car, train, plane, boat, on foot, other): ").strip()
    notes = input("Field notes (optional): ").strip()

    body = {"event_usgs_id": event_usgs_id, "date": date, "transport": transport, "notes": notes,}

    try:
        response = requests.post(f"{API_BASE_URL}/visits/", json=body, timeout=5)

        if response.status_code == 201:
            created = response.json()
            print(f"Created visit #{created['id']} for event {created['event_usgs_id']}.")

        else:
            error_msg = response.json().get("error", response.text)
            print(f"Failed ({response.status_code}): {error_msg}")

    except requests.RequestException as e:
        print(f"Request error: {e}")


def delete_visit():
    list_visits()
    visit_id = input("\nEnter the visit ID to delete: ").strip()

    if not visit_id.isdigit():
        print("Invalid visit ID.")
        return

    try:
        response = requests.delete(f"{API_BASE_URL}/visits/{visit_id}/", timeout=5)

        if response.status_code == 204:
            print(f"Visit #{visit_id} deleted.")

        elif response.status_code == 404:
            print(f"Visit #{visit_id} not found.")

        else:
            print(f"Failed ({response.status_code}): {response.text}")

    except requests.RequestException as e:
        print(f"Request error: {e}")


def import_events():

    try:
        response = requests.post(f"{API_BASE_URL}/events/import/", timeout=15)
        response.raise_for_status()
        result = response.json()
        print(
            f"Import complete — Created: {result['created']}, "
            f"Already existed: {result['existing']}, Total fetched: {result['total']}")

    except requests.RequestException as e:
        print(f"Import failed: {e}")
