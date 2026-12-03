from django.core.exceptions import ValidationError
from django.forms import ValidationError
from persian_tools.bank import card_number, sheba


def validate_shaba(value):
    if not sheba.validate(value):
        raise ValidationError("شماره شبا نامعتبر است")


def validate_card_number(value):
    if not card_number.validate(value):
        raise ValidationError("شماره کارت نامعتبر است")


def validate_file_size(file, max_size_mb):
    """Validate that file size is within limits"""
    max_size = max_size_mb * 1024 * 1024  # Convert to bytes

    if file.size > max_size:
        raise ValidationError(
            f"File size ({file.size / (1024*1024):.1f}MB) exceeds "
            f"maximum allowed size ({max_size_mb}MB)"
        )


def validate_file_size(file, max_size_mb=5):
    """Custom validator for file size"""
    max_size = max_size_mb * 1024 * 1024  # Convert MB to bytes
    if file.size > max_size:
        raise ValidationError(
            f"File size cannot exceed {max_size_mb}MB. Current size: {file.size / (1024*1024):.2f}MB"
        )


def sanitize_filename(filename):
    """
    Sanitize filename to prevent path traversal attacks.
    Removes special characters and limits length.
    """
    import re
    import os

    # Get base name (removes path components)
    filename = os.path.basename(filename)

    # Remove null bytes and path separators
    filename = filename.replace("\x00", "").replace("/", "").replace("\\", "")

    # Replace spaces with underscores
    filename = filename.replace(" ", "_")

    # Remove any non-alphanumeric characters except underscore, hyphen, and dot
    filename = re.sub(r"[^\w\-.]", "", filename)

    # Limit filename length (preserve extension)
    name, ext = os.path.splitext(filename)
    if len(name) > 100:
        name = name[:100]

    return f"{name}{ext}"
