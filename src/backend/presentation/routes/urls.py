from django.contrib import admin
from django.urls import path

from backend.presentation.controllers import (
    HealthCheckView,
    HomeView,
    LoginPersonView,
    PersonDetailManageView,
    PersonsListView,
    ProfileView,
    RegisterPersonView,
)

urlpatterns = [
    path("", HomeView.as_view(), name="home"),
    path("api/v1/health", HealthCheckView.as_view(), name="health"),
    path("api/v1/auth/register", RegisterPersonView.as_view(), name="auth-register"),
    path("api/v1/auth/login", LoginPersonView.as_view(), name="auth-login"),
    path("api/v1/profile", ProfileView.as_view(), name="profile"),
    path("api/v1/persons", PersonsListView.as_view(), name="persons-list"),
    path(
        "api/v1/persons/<str:username>",
        PersonDetailManageView.as_view(),
        name="persons-detail",
    ),
    path("admin/", admin.site.urls),
]
