"""Domen xətaları.

Servislər HTTP haqqında heç nə bilmir: sadəcə DomainError atır.
main.py-dakı handler bu xətanı JSON cavaba çevirir.
"""


class DomainError(Exception):
    status_code: int = 400
    code: str = "domain_error"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class NotFound(DomainError):
    status_code = 404
    code = "not_found"


class Conflict(DomainError):
    status_code = 409
    code = "conflict"


class Forbidden(DomainError):
    status_code = 403
    code = "forbidden"


class RuleViolation(DomainError):
    status_code = 422
    code = "rule_violation"
