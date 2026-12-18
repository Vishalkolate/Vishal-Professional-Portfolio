"""
Persistent cloud media storage backend using Cloudinary.

Supports both image files (ImageField) and raw documents such as PDF resumes (FileField),
providing full compatibility with Django 4.2+ STORAGES configuration.
"""

import logging
import mimetypes
import posixpath
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import unquote, urlparse

import cloudinary
import cloudinary.api
import cloudinary.exceptions
import cloudinary.uploader
import cloudinary.utils
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.utils.deconstruct import deconstructible

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = {
    '.jpg',
    '.jpeg',
    '.png',
    '.webp',
    '.gif',
    '.bmp',
    '.tiff',
    '.tif',
    '.svg',
    '.ico',
    '.avif',
}


def _normalize_name(name):
    """Normalize storage name to forward-slash relative path without leading slash."""
    return str(name or '').replace('\\', '/').lstrip('/')


def _is_image_name(name):
    """Return True if the filename has a recognized image extension."""
    ext = Path(name).suffix.lower()
    if ext in IMAGE_EXTENSIONS:
        return True
    guessed, _ = mimetypes.guess_type(name)
    return bool(guessed and guessed.startswith('image/'))


@deconstructible
class CloudinaryMediaStorage(Storage):
    """Django Storage backend storing uploaded media permanently in Cloudinary."""

    def __init__(self, prefix=None):
        self.prefix = (
            prefix
            if prefix is not None
            else getattr(settings, 'CLOUDINARY_MEDIA_PREFIX', 'media')
        ).strip('/')
        self._ensure_configured()

    @staticmethod
    def _ensure_configured():
        storage_cfg = getattr(settings, 'CLOUDINARY_STORAGE', {}) or {}
        cloud_name = storage_cfg.get('CLOUD_NAME')
        api_key = storage_cfg.get('API_KEY')
        api_secret = storage_cfg.get('API_SECRET')
        if cloud_name and api_key and api_secret:
            cloudinary.config(
                cloud_name=cloud_name,
                api_key=api_key,
                api_secret=api_secret,
                secure=True,
            )
            return

        cloudinary_url = getattr(settings, 'CLOUDINARY_URL', '') or ''
        if cloudinary_url:
            parsed = urlparse(cloudinary_url)
            if parsed.hostname and parsed.username and parsed.password:
                cloudinary.config(
                    cloud_name=parsed.hostname.strip(),
                    api_key=unquote(parsed.username).strip(),
                    api_secret=unquote(parsed.password).strip(),
                    secure=True,
                )
                return

        cfg = cloudinary.config()
        if cfg.cloud_name and cfg.api_key and cfg.api_secret:
            return
        raise ImproperlyConfigured(
            'Cloudinary credentials are not configured. Set CLOUDINARY_URL or '
            'CLOUDINARY_CLOUD_NAME, CLOUDINARY_API_KEY, and CLOUDINARY_API_SECRET.'
        )

    def _resolve_resource(self, name):
        """Return (public_id, resource_type, format_ext) for a relative media name."""
        norm = _normalize_name(name)
        full_path = f'{self.prefix}/{norm}' if self.prefix else norm
        if _is_image_name(norm):
            stem, ext = posixpath.splitext(full_path)
            fmt = ext.lstrip('.').lower() or None
            return stem, 'image', fmt
        return full_path, 'raw', None

    @staticmethod
    def _fetch_url_bytes(url):
        """Download bytes from a Cloudinary delivery URL with a safe User-Agent."""
        request = urllib.request.Request(
            url,
            headers={'User-Agent': 'Mozilla/5.0 (compatible; PortfolioMediaStorage/1.0)'},
        )
        with urllib.request.urlopen(request, timeout=20) as resp:
            return resp.read()

    def _open_via_signed_download(self, name):
        """Fallback to Cloudinary's signed API download endpoint when CDN delivery is restricted."""
        self._ensure_configured()
        public_id, resource_type, fmt = self._resolve_resource(name)
        signed_url = cloudinary.utils.private_download_url(
            public_id,
            fmt or None,
            resource_type=resource_type,
            type='upload',
        )
        try:
            data = self._fetch_url_bytes(signed_url)
        except urllib.error.HTTPError as exc:
            cld_err = exc.headers.get('X-Cld-Error', '') if exc.headers else ''
            logger.error(
                'Cloudinary signed download failed for "%s": HTTP %s (%s).',
                name,
                exc.code,
                cld_err or 'no X-Cld-Error',
            )
            if exc.code == 404:
                raise FileNotFoundError(name) from exc
            raise OSError(
                f'Failed to read "{name}" from Cloudinary: HTTP {exc.code}'
                + (f' ({cld_err})' if cld_err else '')
            ) from exc
        except urllib.error.URLError as exc:
            raise OSError(f'Failed to connect to Cloudinary for "{name}": {exc.reason}') from exc
        return ContentFile(data, name=_normalize_name(name))

    def _open(self, name, mode='rb'):
        if 'w' in mode or 'a' in mode or '+' in mode:
            raise NotImplementedError('CloudinaryMediaStorage only supports read mode in open().')
        file_url = self.url(name)
        if not file_url:
            raise FileNotFoundError(name)
        try:
            data = self._fetch_url_bytes(file_url)
        except urllib.error.HTTPError as exc:
            cld_err = exc.headers.get('X-Cld-Error', '') if exc.headers else ''
            if exc.code == 404:
                raise FileNotFoundError(name) from exc
            if exc.code in (401, 403) and not str(name).strip().startswith(('http://', 'https://')):
                logger.warning(
                    'Cloudinary CDN returned HTTP %s (%s) for "%s"; attempting signed download.',
                    exc.code,
                    cld_err or 'no X-Cld-Error',
                    name,
                )
                return self._open_via_signed_download(name)
            logger.error(
                'Cloudinary returned HTTP %s (%s) for "%s".',
                exc.code,
                cld_err or 'no X-Cld-Error',
                name,
            )
            raise OSError(
                f'Failed to read "{name}" from Cloudinary: HTTP {exc.code}'
                + (f' ({cld_err})' if cld_err else '')
            ) from exc
        except urllib.error.URLError as exc:
            raise OSError(f'Failed to connect to Cloudinary for "{name}": {exc.reason}') from exc
        return ContentFile(data, name=_normalize_name(name))

    def _save(self, name, content):
        norm = _normalize_name(name)
        public_id, resource_type, _ = self._resolve_resource(norm)
        if hasattr(content, 'seek'):
            content.seek(0)
        result = cloudinary.uploader.upload(
            content,
            public_id=public_id,
            resource_type=resource_type,
            overwrite=True,
            invalidate=True,
            unique_filename=False,
            use_filename=False,
        )
        if isinstance(result, dict) and not (result.get('secure_url') or result.get('url')):
            raise OSError(f'Cloudinary upload did not return a delivery URL for "{norm}".')
        return norm

    def delete(self, name):
        if not name:
            return
        public_id, resource_type, _ = self._resolve_resource(name)
        try:
            cloudinary.uploader.destroy(
                public_id,
                resource_type=resource_type,
                invalidate=True,
            )
        except cloudinary.exceptions.NotFound:
            return

    def exists(self, name):
        if not name:
            return False
        public_id, resource_type, _ = self._resolve_resource(name)
        try:
            cloudinary.api.resource(public_id, resource_type=resource_type)
            return True
        except cloudinary.exceptions.NotFound:
            return False
        except cloudinary.exceptions.Error as exc:
            logger.warning('Cloudinary exists() check failed for "%s": %s', name, exc)
            return False

    def size(self, name):
        if not name:
            raise FileNotFoundError(name)
        public_id, resource_type, _ = self._resolve_resource(name)
        try:
            res = cloudinary.api.resource(public_id, resource_type=resource_type)
            return int(res.get('bytes', 0))
        except cloudinary.exceptions.NotFound as exc:
            raise FileNotFoundError(name) from exc

    def url(self, name):
        if not name:
            return ''
        raw_name = str(name).strip()
        if raw_name.startswith(('http://', 'https://')):
            return raw_name.replace('http://', 'https://', 1) if raw_name.startswith('http://') else raw_name
        public_id, resource_type, fmt = self._resolve_resource(raw_name)
        options = {
            'resource_type': resource_type,
            'type': 'upload',
            'secure': True,
        }
        if resource_type == 'image' and fmt:
            options['format'] = fmt
        generated_url, _ = cloudinary.utils.cloudinary_url(public_id, **options)
        return generated_url
