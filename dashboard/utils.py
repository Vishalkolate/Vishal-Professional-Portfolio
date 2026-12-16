"""
Utility helpers for file validation, safe file cleanup, and pagination.
"""

import logging
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, UnidentifiedImageError

logger = logging.getLogger(__name__)

ALLOWED_IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.webp'}
ALLOWED_PDF_EXTENSIONS = {'.pdf'}
MAX_IMAGE_SIZE_MB = 2
MAX_PDF_SIZE_MB = 5


def validate_image_file(uploaded_file, max_size_mb=MAX_IMAGE_SIZE_MB):
    """Validate uploaded image extension, file size, and actual image content."""
    if not uploaded_file:
        return uploaded_file

    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError(
            f'Unsupported image format "{ext}". Allowed formats: JPG, JPEG, PNG, WEBP.'
        )

    max_bytes = max_size_mb * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError(f'Image file size must not exceed {max_size_mb} MB.')

    # Only run Pillow verification on newly uploaded files (InMemory/TemporaryUploadedFile)
    if isinstance(uploaded_file, UploadedFile) or hasattr(uploaded_file, 'temporary_file_path'):
        try:
            pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
            with Image.open(uploaded_file) as img:
                img.verify()
            if hasattr(uploaded_file, 'seek'):
                uploaded_file.seek(pos)
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise ValidationError('The uploaded file is not a valid or readable image.') from exc

    return uploaded_file


def validate_pdf_file(uploaded_file, max_size_mb=MAX_PDF_SIZE_MB):
    """Validate uploaded PDF extension, file size, and PDF signature."""
    if not uploaded_file:
        return uploaded_file

    ext = Path(uploaded_file.name).suffix.lower()
    if ext not in ALLOWED_PDF_EXTENSIONS:
        raise ValidationError('Only PDF files (.pdf) are allowed for resume uploads.')

    max_bytes = max_size_mb * 1024 * 1024
    if uploaded_file.size > max_bytes:
        raise ValidationError(f'PDF file size must not exceed {max_size_mb} MB.')

    if hasattr(uploaded_file, 'read'):
        pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else 0
        header = uploaded_file.read(5)
        if hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(pos)
        if header != b'%PDF-':
            raise ValidationError('The uploaded file does not appear to be a valid PDF document.')

    return uploaded_file


def delete_stored_file(file_field):
    """Safely delete a stored file from media storage if it exists."""
    if not file_field or not getattr(file_field, 'name', None):
        return
    try:
        storage = file_field.storage
        name = file_field.name
        if storage.exists(name):
            storage.delete(name)
    except Exception as exc:
        logger.warning('Failed to delete old stored file "%s": %s', getattr(file_field, 'name', ''), exc)


def replace_old_files_if_changed(old_files, instance):
    """Delete any previously stored file whose field value changed or was cleared."""
    for field_name, old_file in old_files.items():
        if not old_file or not getattr(old_file, 'name', None):
            continue
        new_file = getattr(instance, field_name, None)
        new_name = getattr(new_file, 'name', None) if new_file else None
        if new_name != old_file.name:
            delete_stored_file(old_file)
