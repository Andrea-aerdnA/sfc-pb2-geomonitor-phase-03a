from django.urls import path
from . import views, visits

urlpatterns = [
    path("events/", views.event_list, name="event_list"),
    path("events/import/", views.import_events, name="import_events"),
    path("events/<str:usgs_id>/", views.event_detail, name="event_detail"),
    path("earthquakes/live/", views.earthquakes_live, name="earthquakes_live"),
    path("visits/", visits.visits_view, name="visits"),
    path("visits/<int:visit_id>/", visits.visit_detail, name="visit_detail"),]

