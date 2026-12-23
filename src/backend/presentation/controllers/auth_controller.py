from typing import Any

from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from backend.application.person.dtos import DTOInputLoginPerson, DTOInputRegisterPerson
from backend.infrastructure.container import (
    get_jwt_service,
    get_login_person_use_case,
    get_register_person_use_case,
    resolve_person_id_and_role,
)


def _request_data(request: Request) -> dict[str, Any]:
    return request.data if isinstance(request.data, dict) else {}


class RegisterPersonView(APIView):
    """POST /api/v1/auth/register -> RegisterPersonUseCase."""

    authentication_classes = ()
    permission_classes = ()

    def post(self, request: Request) -> Response:
        data = _request_data(request)
        dto_input = DTOInputRegisterPerson(
            username=data.get("username", ""),
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            password=data.get("password", ""),
        )
        use_case = get_register_person_use_case()
        use_case.execute(dto_input)

        return Response(
            {
                "message": "Persona registrada exitosamente",
                "username": dto_input.username,
                "email": dto_input.email,
            },
            status=status.HTTP_200_OK,
        )


class LoginPersonView(APIView):
    """POST /api/v1/auth/login -> LoginPersonUseCase + JWTService."""

    authentication_classes = ()
    permission_classes = ()

    def post(self, request: Request) -> Response:
        data = _request_data(request)
        dto_input = DTOInputLoginPerson(
            email=data.get("email", ""),
            password=data.get("password", ""),
        )
        use_case = get_login_person_use_case()
        output = use_case.execute(dto_input)

        person_id, role_name = resolve_person_id_and_role(output.email)
        tokens = get_jwt_service().generate_tokens(
            subject=person_id,
            role=role_name,
            extra_claims={"username": output.username},
        )

        return Response(
            {
                **tokens,
                "user": {
                    "username": output.username,
                    "email": output.email,
                    "role": role_name,
                },
            },
            status=status.HTTP_200_OK,
        )
