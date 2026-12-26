from ..domain.exceptions import AuthorizationError
from ..domain.models import Cancel, Create, ExecutionContext, Lookup
from ..domain.permissions import Permission


def authorize(
    ctx: ExecutionContext, decision: object, *, expected: type[object] | None = None
) -> None:
    if expected is not None and type(decision) is not expected:
        raise AuthorizationError
    grants: dict[type[object], Permission] = {
        Lookup: Permission.READ,
        Create: Permission.CREATE,
        Cancel: Permission.CANCEL,
    }
    required = grants.get(type(decision))
    if required is None or required not in ctx.permissions:
        raise AuthorizationError
