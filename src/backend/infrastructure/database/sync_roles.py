from django.db import transaction

from backend.domain.service.roles import (
    Actions,
    LevelPrivilege,
    Permissions,
    ResourcePermissions,
    Rols,
)
from backend.infrastructure.database.models import (
    PermissionModel,
    RoleModel,
    RolePermissionModel,
)
from backend.infrastructure.errors import DatabaseError


def _decompose_actions(mask: Actions) -> list[Actions]:
    """Descompone una máscara Flag de Actions en acciones atómicas."""
    return [
        action
        for action in Actions
        if action != Actions.NONE and action.name and action in mask
    ]


def sync_domain_roles_and_permissions(apps_registry=None) -> dict[str, int]:
    """
    Sincroniza idempotente e íntegramente los roles, niveles, recursos y permisos
    definidos en backend.domain.service.roles hacia la base de datos.
    """
    try:
        if apps_registry is not None:
            role_cls = apps_registry.get_model("database", "RoleModel")
            permission_cls = apps_registry.get_model("database", "PermissionModel")
            role_permission_cls = apps_registry.get_model(
                "database", "RolePermissionModel"
            )
        else:
            role_cls = RoleModel
            permission_cls = PermissionModel
            role_permission_cls = RolePermissionModel

        with transaction.atomic():
            role_by_enum = {}
            for rol in Rols:
                level = LevelPrivilege[rol.name].value
                role_obj, _ = role_cls.objects.update_or_create(
                    code=rol.name,
                    defaults={
                        "name": rol.value,
                        "level": level,
                    },
                )
                role_by_enum[rol] = role_obj

            permission_by_pair = {}
            for resource in ResourcePermissions:
                for action in _decompose_actions(~Actions.NONE):
                    perm_obj, _ = permission_cls.objects.get_or_create(
                        resource=resource.value,
                        action=action.name,
                    )
                    permission_by_pair[(resource, action)] = perm_obj

            expected_links: set[tuple[int, int]] = set()
            for rol, resource_map in Permissions.items():
                role_obj = role_by_enum[rol]
                for resource, action_mask in resource_map.items():
                    for action in _decompose_actions(action_mask):
                        perm_obj = permission_by_pair[(resource, action)]
                        role_permission_cls.objects.get_or_create(
                            role=role_obj,
                            permission=perm_obj,
                        )
                        expected_links.add((role_obj.pk, perm_obj.pk))

            for link in role_permission_cls.objects.select_related("role", "permission"):
                if (link.role.pk, link.permission.pk) not in expected_links:
                    link.delete()

            return {
                "roles": role_cls.objects.count(),
                "permissions": permission_cls.objects.count(),
                "role_permissions": role_permission_cls.objects.count(),
            }
    except DatabaseError:
        raise
    except Exception as exc:
        raise DatabaseError(
            f"Error sincronizando roles y permisos del dominio: {exc}"
        ) from exc
