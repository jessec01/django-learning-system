from backend.domain.service.roles import (
    Actions,
    LevelPrivilege,
    Permissions,
    ResourcePermissions,
    Rols,
)

from ..errors import (
    AuthorizeDomainServiceException,
    NotFoundRolDomainServiceException,
    PermissionAuthDomainServiceException,
    PrivilegeAuthDomainServiceException,
)


class AuthorizeDomainService:
    def authorize(self, person, rol, resource, action):
        self.privilege_validation(person, rol, resource, action)
        return True

    def privilege_validation(self, person, rol, resource, action):
        # verifica el estado activo
        person.validate_active_entities_person()
        # verifica el permiso del rol
        permisos = Permissions.get(rol, {}).get(resource, Actions.NONE)
        if action not in permisos:
            raise PermissionAuthDomainServiceException(
                f"El rol {rol} no tiene permiso para realizar la acción {action} sobre el recurso {resource}"
            )
        # verifica la jerarquia
        if LevelPrivilege[rol.name].value > self.__permission_action(
            rol, action, resource
        ):
            raise PrivilegeAuthDomainServiceException(
                f"El rol {rol} no tiene el privilegio necesario para realizar la acción {action} sobre el recurso {resource}"
            )
        return True

    def __permission_action(self, rol, action, resource):
        min_lv = []
        for dataexternal, datainternal in Permissions.items():
            if action in datainternal.get(resource, Actions.NONE):
                min_lv.append(LevelPrivilege[dataexternal.name].value)

        return max(min_lv)

    def filter_visible_persons(self, actor, records):
        result = []
        for data in records:
            person, rol = data
            if rol == Rols.OWNER:
                continue
            if LevelPrivilege[rol.name].value <= LevelPrivilege[actor.rol.name].value:
                continue
            if not person.is_visible:
                continue
            result.append(person)
        return result

    def authorize_detail_target(self, actor, target_person, target_rol):
        if actor.person.username == target_person.username:
            raise AuthorizeDomainServiceException()
        if target_rol is None:
            raise NotFoundRolDomainServiceException()

        self.privilege_validation(
            target_person, actor.rol, ResourcePermissions.PERSON, Actions.READ
        )
        return self.__validate_hierarchy(actor.rol, target_rol)

    def authorize_update_target(self, actor, target_person, target_rol):
        if actor.person.username == target_person.username:
            raise AuthorizeDomainServiceException()
        if target_rol is None:
            raise NotFoundRolDomainServiceException()

        self.privilege_validation(
            target_person, actor.rol, ResourcePermissions.PERSON, Actions.UPDATE
        )
        return self.__validate_hierarchy(actor.rol, target_rol)

    def authorize_delete_target(self, actor, target_person, target_rol):
        if actor.person.username == target_person.username:
            raise AuthorizeDomainServiceException()
        if target_rol is None:
            raise NotFoundRolDomainServiceException()

        self.privilege_validation(
            target_person, actor.rol, ResourcePermissions.PERSON, Actions.DELETE
        )
        return self.__validate_hierarchy(actor.rol, target_rol)

    def __validate_hierarchy(self, actor_rol, target_rol):
        if (
            LevelPrivilege[actor_rol.name].value
            >= LevelPrivilege[target_rol.name].value
        ):
            raise AuthorizeDomainServiceException(
                f"El rol {actor_rol} no tiene el privilegio necesario"
                f" para realizar la acción {target_rol}"
            )
        return True
