from dataclasses import dataclass, field

from backend.domain.errors.identity_errors import (
    EmailException,
    FirstNameException,
    LastNameException,
    PasswordException,
    PhoneException,
    UsernameException,
)


@dataclass(frozen=True, slots=True)
class ValueObjectPerson:
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    email: str | None = None
    phone: str | None = None
    password: str | None = field(default="", repr=False)

    def __post_init__(self):
        _validate_username(self.username or "")
        _validate_first_name(self.first_name or "")
        _validate_last_name(self.last_name or "")
        _validate_email(self.email or "")
        _validate_phone(self.phone or "")
        _validate_password(self.password or "")


def _validate_username(username: str):
    if isinstance(username, str) is False:
        raise UsernameException("Username must be a string")
    if (username.strip()) != username:
        raise UsernameException("Username must not contain whitespace")
    if not username:
        raise UsernameException("Username is required")
    if len(username) < 2:
        raise UsernameException("Username must be at least 2 characters long")
    if len(username) > 50:
        raise UsernameException("Username must be at most 50 characters long")


def _validate_first_name(first_name: str):
    if isinstance(first_name, str) is False:
        raise FirstNameException("First name must be a string")
    if (first_name.strip()) != first_name:
        raise FirstNameException("First name must not contain whitespace")
    if not first_name:
        raise FirstNameException("First name is required")
    if len(first_name) < 2:
        raise FirstNameException("First name must be at least 2 characters long")
    if len(first_name) > 50:
        raise FirstNameException("First name must be at most 50 characters long")


def _validate_last_name(last_name: str):
    if isinstance(last_name, str) is False:
        raise LastNameException("Last name must be a string")
    if (last_name.strip()) != last_name:
        raise LastNameException("Last name must not contain whitespace")
    if not last_name:
        raise LastNameException("Last name is required")
    if len(last_name) < 2:
        raise LastNameException("Last name must be at least 2 characters long")
    if len(last_name) > 50:
        raise LastNameException("Last name must be at most 50 characters long")


def _validate_email(email: str):
    if isinstance(email, str) is False:
        raise EmailException("Email must be a string")
    if (email.strip()) != email:
        raise EmailException("Email must not contain whitespace")
    if not email:
        raise EmailException("Email is required")
    if len(email) < 2:
        raise EmailException("Email must be at least 2 characters long")
    if len(email) > 50:
        raise EmailException("Email must be at most 50 characters long")
    if isinstance(email, str) is False:
        raise EmailException("Email must be a string")
    if (email.strip()) != email:
        raise EmailException("Email must not contain whitespace")


def _validate_phone(phone: str):
    if isinstance(phone, str) is False:
        raise PhoneException("Phone must be a string")
    if (phone.strip()) != phone:
        raise PhoneException("Phone must not contain whitespace")
    if not phone:
        raise PhoneException("Phone is required")
    if len(phone) != 13:
        raise PhoneException("Phone must be 13 characters long")


def _validate_password(password: str):
    if isinstance(password, str) is False:
        raise PasswordException("Password must be a string")
    if (password.strip()) != password:
        raise PasswordException("Password must not contain whitespace")
    if not password:
        raise PasswordException("Password is required")

    if len(password) < 6:
        raise PasswordException("Password must be at least 6 characters long")
    if len(password) > 72:
        raise PasswordException("Password must be at most 72 characters long")
