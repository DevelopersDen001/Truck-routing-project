from django.urls import path
from trucking.views import analyze, suggest
urlpatterns = [path("api/routes/analyze", analyze), path("api/geocode", suggest)]
