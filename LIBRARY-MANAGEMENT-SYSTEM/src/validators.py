import re
from datetime import datetime, date
from typing import Tuple, Any
from src.config import BOOK_CATEGORIES, MEMBERSHIP_TIERS

ISBN_CLEAN_REGEX = re.compile(r"[- ]")
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")
PHONE_REGEX = re.compile(r"^\+?[0-9\s\-()]{7,20}$")
ID_REGEX = re.compile(r"^[A-Za-z0-9_-]{2,20}$")


class ValidationError(Exception):
    """Custom exception raised when validation fails."""
    pass


def sanitize_string(value: str) -> str:
    """Strip whitespace and remove non-printable characters."""
    if not isinstance(value, str):
        value = str(value)
    sanitized = re.sub(r"[\x00-\x1f\x7f-\x9f]", "", value).strip()
    return sanitized


def validate_non_empty(value: str, field_name: str, min_len: int = 1, max_len: int = 200) -> str:
    """Validate string is non-empty and within length boundaries."""
    sanitized = sanitize_string(value)
    if len(sanitized) < min_len:
        raise ValidationError(f"{field_name} cannot be empty (minimum {min_len} characters required).")
    if len(sanitized) > max_len:
        raise ValidationError(f"{field_name} exceeds maximum allowed length of {max_len} characters.")
    return sanitized


def validate_id(id_str: str, entity_name: str = "ID") -> str:
    """Validate entity alphanumeric ID."""
    sanitized = sanitize_string(id_str).upper()
    if not sanitized:
        raise ValidationError(f"{entity_name} cannot be blank.")
    if not ID_REGEX.match(sanitized):
        raise ValidationError(
            f"Invalid {entity_name} format '{sanitized}'. Must be 2-20 alphanumeric characters, hyphens or underscores."
        )
    return sanitized


def validate_isbn(isbn_str: str) -> str:
    """Validate ISBN-10 or ISBN-13 format."""
    sanitized = sanitize_string(isbn_str)
    cleaned = ISBN_CLEAN_REGEX.sub("", sanitized).upper()

    if len(cleaned) == 10:
        if not re.match(r"^\d{9}[\dX]$", cleaned):
            raise ValidationError(f"Invalid ISBN-10 '{isbn_str}'. Must be 9 digits followed by a digit or 'X'.")
        total = 0
        for i in range(9):
            total += int(cleaned[i]) * (10 - i)
        last_char = cleaned[9]
        total += 10 if last_char == "X" else int(last_char)
        if total % 11 != 0:
            raise ValidationError(f"Invalid ISBN-10 check digit for '{isbn_str}'.")
        return cleaned

    elif len(cleaned) == 13:
        if not cleaned.isdigit():
            raise ValidationError(f"Invalid ISBN-13 '{isbn_str}'. Must contain 13 numeric digits.")
        total = sum(int(digit) * (1 if i % 2 == 0 else 3) for i, digit in enumerate(cleaned[:12]))
        expected_check = (10 - (total % 10)) % 10
        if int(cleaned[12]) != expected_check:
            raise ValidationError(f"Invalid ISBN-13 check digit for '{isbn_str}'. Expected {expected_check}.")
        return cleaned

    else:
        raise ValidationError(
            f"Invalid ISBN length for '{isbn_str}'. Standard ISBN must have 10 or 13 digits (hyphens allowed)."
        )


def validate_email(email_str: str) -> str:
    """Validate standard email syntax."""
    sanitized = sanitize_string(email_str).lower()
    if not EMAIL_REGEX.match(sanitized):
        raise ValidationError(f"Invalid email address '{email_str}'. Format must be user@domain.com.")
    return sanitized


def validate_phone(phone_str: str) -> str:
    """Validate telephone number."""
    sanitized = sanitize_string(phone_str)
    if not PHONE_REGEX.match(sanitized):
        raise ValidationError(f"Invalid phone number '{phone_str}'. Must contain 7-20 digits.")
    digits_only = re.sub(r"\D", "", sanitized)
    if len(digits_only) < 7:
        raise ValidationError(f"Phone number '{phone_str}' must contain at least 7 numeric digits.")
    return sanitized


def validate_category(category_str: str) -> str:
    """Validate book category against allowed list or standardize."""
    sanitized = sanitize_string(category_str)
    for cat in BOOK_CATEGORIES:
        if cat.lower() == sanitized.lower():
            return cat
    if len(sanitized) >= 2:
        return sanitized.title()
    raise ValidationError(f"Invalid category '{category_str}'. Choose from: {', '.join(BOOK_CATEGORIES)}.")


def validate_tier(tier_str: str) -> str:
    """Validate member tier."""
    sanitized = sanitize_string(tier_str)
    for tier in MEMBERSHIP_TIERS:
        if tier.lower() == sanitized.lower():
            return tier
    raise ValidationError(f"Invalid membership tier '{tier_str}'. Valid tiers: {', '.join(MEMBERSHIP_TIERS)}.")


def validate_positive_int(value: Any, field_name: str, min_val: int = 1, max_val: int = 10000) -> int:
    """Validate integer within inclusive range."""
    if isinstance(value, bool):
        raise ValidationError(f"{field_name} must be a valid integer.")
    if isinstance(value, float) and not value.is_integer():
        raise ValidationError(f"{field_name} must be a valid integer.")
    try:
        val = int(value)
    except (ValueError, TypeError, OverflowError):
        raise ValidationError(f"{field_name} must be a valid integer.")
    if val < min_val or val > max_val:
        raise ValidationError(f"{field_name} ({val}) must be between {min_val} and {max_val}.")
    return val


def validate_year(year_val: Any) -> int:
    """Validate publication year."""
    current_year = date.today().year
    return validate_positive_int(year_val, "Publication Year", min_val=1400, max_val=current_year + 1)


def validate_date_str(date_str: str, field_name: str = "Date") -> str:
    """Validate date string conforms to YYYY-MM-DD."""
    sanitized = sanitize_string(date_str)
    try:
        parsed = datetime.strptime(sanitized, "%Y-%m-%d").date()
        return parsed.isoformat()
    except ValueError:
        raise ValidationError(f"Invalid {field_name} '{date_str}'. Must follow YYYY-MM-DD format (e.g., 2026-11-22).")


def validate_issue_dates(issue_date_str: str, due_date_str: str) -> Tuple[str, str]:
    """Validate issue date precedes due date."""
    v_issue = validate_date_str(issue_date_str, "Issue Date")
    v_due = validate_date_str(due_date_str, "Due Date")

    d_issue = datetime.strptime(v_issue, "%Y-%m-%d").date()
    d_due = datetime.strptime(v_due, "%Y-%m-%d").date()

    if d_due <= d_issue:
        raise ValidationError(f"Due date ({v_due}) must be chronologically after Issue date ({v_issue}).")
    return v_issue, v_due


def validate_return_date(return_date_str: str, issue_date_str: str) -> str:
    """Validate return date is on or after issue date."""
    v_return = validate_date_str(return_date_str, "Return Date")
    d_return = datetime.strptime(v_return, "%Y-%m-%d").date()
    d_issue = datetime.strptime(issue_date_str, "%Y-%m-%d").date()

    if d_return < d_issue:
        raise ValidationError(f"Return date ({v_return}) cannot precede Issue date ({issue_date_str}).")
    return v_return
