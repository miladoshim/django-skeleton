import hashlib
import uuid
from datetime import datetime
import boto3
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from storages.backends.s3boto3 import S3Boto3Storage

# ═══════════════════════════════════════════════════
# S3 Storage backends
# ═══════════════════════════════════════════════════


class MediaStorage(S3Boto3Storage):
    """
    Default media storage — public-read.
    Used for: product images, course thumbnails, blog covers, avatars.
    URL: {AWS_S3_ENDPOINT_URL or CUSTOM_DOMAIN}/uploads/<key>
    """

    location = "uploads"
    default_acl = "public-read"
    file_overwrite = False
    querystring_auth = False


class PrivateMediaStorage(S3Boto3Storage):
    """
    Private media storage — requires signed URLs.
    Used for: paid course videos, library PDFs, receipts, invoices.
    """

    location = "uploads/private"
    default_acl = "private"
    file_overwrite = False
    querystring_auth = True
    querystring_expire = 3600  # 1 hour


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.AWS_S3_ENDPOINT_URL,
        aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
        aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
    )


def unique_filename(instance, filename):
    """
    Generate a unique filename for a model FileField.
    Usage in model: file = models.FileField(upload_to=unique_filename)
    """
    ext = filename.split(".")[-1].lower()
    now = datetime.now().strftime("%Y%m%d%H%M%S")
    new_name = f"{instance._meta.model_name}_{instance.id or 'new'}_{now}_{uuid.uuid4().hex[:8]}.{ext}"

    if "video" in filename.lower() or ext in {"mp4", "mov", "webm", "mkv"}:
        return f"videos/{new_name}"
    if "image" in filename.lower() or ext in {"jpg", "jpeg", "png", "webp", "gif"}:
        return f"images/{new_name}"
    return f"files/{datetime.now().strftime('%Y/%m/%d')}/{new_name}"


def custom_upload_to(prefix="uploads"):
    """
    Factory for custom upload paths.
    Usage: file = models.FileField(upload_to=custom_upload_to("courses/videos"))
    """

    def _upload_to(instance, filename):
        ext = filename.split(".")[-1]
        return f"{prefix}/{uuid.uuid4().hex[:16]}.{ext}"

    return _upload_to


def upload_file(file_obj, path_prefix="uploads"):
    """
    Save a file to default storage and return metadata.
    Returns: dict with path, url, name, original_name, size, checksum
    """
    ext = file_obj.name.split(".")[-1]
    new_name = f"{uuid.uuid4().hex[:16]}.{ext}"
    full_path = f"{path_prefix}/{new_name}"

    file_content = file_obj.read()
    saved_path = default_storage.save(full_path, ContentFile(file_content))

    return {
        "path": saved_path,
        "url": default_storage.url(saved_path),
        "name": new_name,
        "original_name": file_obj.name,
        "size": len(file_content),
        "checksum": hashlib.sha256(file_content).hexdigest(),
    }