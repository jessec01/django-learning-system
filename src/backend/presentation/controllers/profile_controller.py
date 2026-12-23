from typing import Any

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.application.person.dtos import DTOInputUpdateProfile
from backend.infrastructure.container import (
    get_show_profile_use_case,
    get_update_profile_use_case,
)
from backend.presentation.middlewares import authenticate_actor


def _request_data(request: Request) -> dict[str, Any]:
    return request.data if isinstance(request.data, dict) else {}


class ProfileView(APIView):
    """GET / PATCH /api/v1/profile -> UseCaseShowProfile / UpdateProfileUseCase."""

    authentication_classes = ()
    permission_classes = ()

    def get(self, request: Request) -> Response:
        actor = authenticate_actor(request)
        output = get_show_profile_use_case().execute(actor)
        return Response(
            {
                "first_name": output.first_name,
                "last_name": output.last_name,
                "email": output.email,
                "phone": output.phone,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request: Request) -> Response:
        actor = authenticate_actor(request)
        data = _request_data(request)
        dto_input = DTOInputUpdateProfile(
            username=data.get("username"),
            first_name=data.get("first_name"),
            last_name=data.get("last_name"),
            email=data.get("email"),
            phone=data.get("phone"),
        )
        output = get_update_profile_use_case().execute(actor, dto_input)
        return Response(
            {
                "username": output.username,
                "first_name": output.first_name,
                "last_name": output.last_name,
                "email": output.email,
                "phone": output.phone,
            },
            status=status.HTTP_200_OK,
        )
