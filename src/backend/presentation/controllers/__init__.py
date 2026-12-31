from .auth_controller import LoginPersonView, RegisterPersonView
from .persons_controller import PersonDetailManageView, PersonsListView
from .profile_controller import ProfileView
from .system_controller import HealthCheckView, HomeView

__all__ = [
    "HealthCheckView",
    "HomeView",
    "LoginPersonView",
    "PersonDetailManageView",
    "PersonsListView",
    "ProfileView",
    "RegisterPersonView",
]
