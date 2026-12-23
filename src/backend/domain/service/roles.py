from enum import Enum, Flag, auto


class Rols(Enum):
    OWNER = "Owner"
    SUPERADMIN = "Super Admin"
    ADMIN = "Admin"
    STUDENT = "Student"
    TEACHER = "Teacher"


class Actions(Flag):
    NONE = 0
    CREATE = auto()
    UPDATE = auto()
    DELETE = auto()
    READ = auto()


class LevelPrivilege(Enum):
    OWNER = 0
    SUPERADMIN = 1
    ADMIN = 5
    TEACHER = 10
    STUDENT = 20


class ResourcePermissions(Enum):
    PERSON = "person"


Permissions = {
    Rols.OWNER: {
        ResourcePermissions.PERSON: Actions.CREATE
        | Actions.UPDATE
        | Actions.DELETE
        | Actions.READ
    },
    Rols.SUPERADMIN: {ResourcePermissions.PERSON: Actions.READ},
    Rols.ADMIN: {},
    Rols.TEACHER: {},
    Rols.STUDENT: {},
}
