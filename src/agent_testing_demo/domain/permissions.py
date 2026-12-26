from enum import StrEnum


class Permission(StrEnum):
    READ = "reservations:read"
    CREATE = "reservations:create"
    CANCEL = "reservations:cancel"
    APPROVE = "reservations:approve"
