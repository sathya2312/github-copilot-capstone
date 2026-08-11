"""Password strength validation (FR6).

Policy: minimum 8 characters, at least one uppercase letter, one lowercase
letter, one digit, and one special character.
No third-party dependencies — standard library only.
"""

import re
from dataclasses import dataclass, field
from typing import List


_SPECIAL = r"""!"#$%&'()*+,\-./:;<=>?@\[\\\]^_`{|}~"""
_RULES: List[tuple] = [
    (lambda p: len(p) >= 8, "at least 8 characters"),
    (lambda p: bool(re.search(r"[A-Z]", p)), "at least one uppercase letter"),
    (lambda p: bool(re.search(r"[a-z]", p)), "at least one lowercase letter"),
    (lambda p: bool(re.search(r"\d", p)), "at least one digit"),
    (lambda p: bool(re.search(rf"[{_SPECIAL}]", p)), "at least one special character"),
]


@dataclass
class ValidationResult:
    valid: bool
    violations: List[str] = field(default_factory=list)


def validate_password(password: str) -> ValidationResult:
    """Return a ValidationResult for *password* against the strength policy."""
    if not isinstance(password, str):
        return ValidationResult(valid=False, violations=["password must be a string"])

    violations = [msg for check, msg in _RULES if not check(password)]
    return ValidationResult(valid=len(violations) == 0, violations=violations)
