from django.db import models

from backend.domain.service.roles import Actions, ResourcePermissions, Rols


def _role_name_choices() -> list[tuple[str, str]]:
    return [(rol.value, rol.name) for rol in Rols]


def _role_code_choices() -> list[tuple[str, str]]:
    return [(rol.name, rol.value) for rol in Rols]


def _resource_choices() -> list[tuple[str, str]]:
    return [(res.value, res.name) for res in ResourcePermissions]


def _action_choices() -> list[tuple[str, str]]:
    return [(act.name, act.name) for act in Actions if act != Actions.NONE and act.name]


class PersonModel(models.Model):
    """Modelo ORM para la entidad de dominio Person."""

    id = models.BigAutoField(primary_key=True)
    username = models.CharField(max_length=50, unique=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField(max_length=100, unique=True)
    phone = models.CharField(max_length=20)
    password = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    is_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()

    class Meta:
        db_table = "persons"
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.username} ({self.email})"


class RoleModel(models.Model):
    """Modelo ORM acoplado a Rols y LevelPrivilege del dominio."""

    id = models.BigAutoField(primary_key=True)
    code = models.CharField(max_length=50, unique=True, choices=_role_code_choices)
    name = models.CharField(max_length=50, unique=True, choices=_role_name_choices)
    level = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = models.Manager()

    class Meta:
        db_table = "roles"
        ordering = ["level", "id"]

    def __str__(self) -> str:
        return f"{self.code} (lv={self.level})"


class PermissionModel(models.Model):
    """Modelo ORM acoplado a ResourcePermissions y Actions del dominio."""

    id = models.BigAutoField(primary_key=True)
    resource = models.CharField(max_length=50, choices=_resource_choices)
    action = models.CharField(max_length=50, choices=_action_choices)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = models.Manager()

    class Meta:
        db_table = "permissions"
        constraints = [
            models.UniqueConstraint(
                fields=["resource", "action"],
                name="uq_permission_resource_action",
            )
        ]
        ordering = ["resource", "action"]

    def __str__(self) -> str:
        return f"{self.resource}:{self.action}"


class RolePermissionModel(models.Model):
    """Tabla intermedia entre roles y permisos."""

    id = models.BigAutoField(primary_key=True)
    role = models.ForeignKey(
        RoleModel,
        on_delete=models.CASCADE,
        related_name="role_permissions",
    )
    permission = models.ForeignKey(
        PermissionModel,
        on_delete=models.CASCADE,
        related_name="permission_roles",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    objects = models.Manager()

    class Meta:
        db_table = "role_permissions"
        constraints = [
            models.UniqueConstraint(
                fields=["role", "permission"],
                name="uq_role_permission",
            )
        ]

    def __str__(self) -> str:
        return f"{self.role.code} -> {self.permission}"


class PersonRoleModel(models.Model):
    """Tabla intermedia entre personas (usuarios) y roles."""

    id = models.BigAutoField(primary_key=True)
    person = models.ForeignKey(
        PersonModel,
        on_delete=models.CASCADE,
        related_name="person_roles",
    )
    role = models.ForeignKey(
        RoleModel,
        on_delete=models.CASCADE,
        related_name="role_persons",
    )
    assigned_at = models.DateTimeField(auto_now_add=True)

    objects = models.Manager()

    class Meta:
        db_table = "person_roles"
        constraints = [
            models.UniqueConstraint(
                fields=["person", "role"],
                name="uq_person_role",
            )
        ]

    def __str__(self) -> str:
        return f"{self.person.username} -> {self.role.code}"
