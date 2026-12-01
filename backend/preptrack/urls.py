from django.contrib import admin
from django.urls import include, path, re_path

from planner.views import spa_index

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("planner.urls")),
    # Everything else is a client-side route of the React single-page app.
    re_path(r"^(?!api/|admin/|static/).*$", spa_index, name="spa"),
]
