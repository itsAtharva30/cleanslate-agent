"""PII-suspect detection and masking.

Heuristic safety net, not a guarantee: it errs toward flagging too much.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from cleanslate.profiling.kinds import Kind, classify_value
from cleanslate.profiling.models import MAX_VALUE_CHARS

PHONE_MIN_SHARE = 0.5

_HEADER_HINTS = frozenset(
    {
        "email",
        "mail",
        "emailaddress",
        "phone",
        "mobile",
        "tel",
        "telephone",
        "cell",
        "fax",
        "ssn",
        "aadhaar",
        "aadhar",
        "pan",
        "passport",
        "name",
        "firstname",
        "lastname",
        "surname",
        "fullname",
        "customer",
        "client",
        "patient",
        "employee",
        "address",
        "street",
        "dob",
        "birth",
        "birthdate",
        "birthday",
        "ip",
        "iban",
        "account",
        "card",
        "license",
        "licence",
    }
)

_EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"\+?\(?\d[\d\s()\-]{5,18}\d", re.ASCII)
_DATE_LIKE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}-\d{1,2}-\d{4}", re.ASCII)
_CAMEL = re.compile(r"([a-z0-9])([A-Z])")
_NON_ALNUM = re.compile(r"[^A-Za-z0-9]+")


@dataclass(frozen=True)
class PiiResult:
    """Whether a column looks like personal data, and why."""

    suspect: bool
    reasons: list[str]


def header_hints(name: object) -> list[str]:
    """Header word tokens that are on the PII hint list."""
    spaced = _CAMEL.sub(r"\1 \2", str(name))
    tokens = [t for t in _NON_ALNUM.split(spaced.lower()) if t]
    return [t for t in dict.fromkeys(tokens) if t in _HEADER_HINTS]


def _looks_like_phone(text: str) -> bool:
    if _DATE_LIKE.fullmatch(text) or not _PHONE.fullmatch(text):
        return False
    return 7 <= sum(ch.isdigit() for ch in text) <= 15


def detect_pii(name: object, values: Iterable[object]) -> PiiResult:
    """Flag a column by its header and by the shape of its text cells."""
    reasons = [f"header: {token}" for token in header_hints(name)]
    n_text = n_email = n_phone = 0

    for value in values:
        if classify_value(value) != Kind.TEXT:
            continue
        n_text += 1
        text = str(value).strip()
        if _EMAIL.fullmatch(text):
            n_email += 1
        elif _looks_like_phone(text):
            n_phone += 1

    if n_email:
        reasons.append(f"values: email-like ({n_email}/{n_text})")
    if n_text and n_phone / n_text >= PHONE_MIN_SHARE:
        reasons.append(f"values: phone-like ({n_phone}/{n_text})")
    return PiiResult(suspect=bool(reasons), reasons=reasons)


def mask_value(value: object) -> str:
    """Replace every letter and digit with *, keeping spaces and punctuation."""
    text = str(value)[:MAX_VALUE_CHARS]
    return "".join("*" if ch.isalnum() else ch for ch in text)
