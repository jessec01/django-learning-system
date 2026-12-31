from typing import Any

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.application.person.dtos import DTOInputUpdateProfile
from backend.infrastructure.container import (
    get_delete_persons_use_case,
    get_detail_persons_use_case,
    get_show_persons_use_case,
    get_update_persons_use_case,
    resolve_target_role,
)
from backend.presentation.middlewares import authenticate_actor


def _request_data(request: Request) -> dict[str, Any]:
    return request.data if isinstance(request.data, dict) else {}


class PersonsListView(APIView):
    """GET /api/v1/persons -> UseCaseShowPersons."""

    authentication_classes = ()
    permission_classes = ()

    def get(self, request: Request) -> Response:
        actor = authenticate_actor(request)
        items = get_show_persons_use_case().execute(actor)
        return Response(
            {
                "results": [
                    {
                        "first_name": item.first_name,
                        "last_name": item.last_name,
                        "email": item.email,
                        "phone": item.phone,
                    }
                    for item in items
                ]
            },
            status=status.HTTP_200_OK,
        )


class PersonDetailManageView(APIView):
    """GET / PATCH / DELETE /api/v1/persons/<username>."""

    authentication_classes = ()
    permission_classes = ()

    def get(self, request: Request, username: str) -> Response:
        actor = authenticate_actor(request)
        target_rol = resolve_target_role(username)
        output = get_detail_persons_use_case().execute(actor, username, target_rol)
        return Response(
            {
                "first_name": output.first_name,
                "last_name": output.last_name,
                "email": output.email,
                "phone": output.phone,
            },
            status=status.HTTP_200_OK,
        )

    def patch(self, request: Request, username: str) -> Response:
        actor = authenticate_actor(request)
        target_rol = resolve_target_role(username)
        data = _request_data(request)
        dto_input = DTOInputUpdateProfile(
            username=data.get("username"),
            first_name=data.get("first_name"),
            last_name=data.get("last_name"),
            email=data.get("email"),
            phone=data.get("phone"),
        )
        output = get_update_persons_use_case().execute(
            actor, username, dto_input, target_rol
        )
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

    def delete(self, request: Request, username: str) -> Response:
        actor = authenticate_actor(request)
        target_rol = resolve_target_role(username)
        get_delete_persons_use_case().execute(actor, username, target_rol)
        return Response(
            {"message": f"Persona '{username}' desactivada exitosamente"},
            status=status.HTTP_200_OK,
        )
