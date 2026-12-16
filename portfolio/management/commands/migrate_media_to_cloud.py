"""
Management command to migrate existing local MEDIA_ROOT files to the active
persistent cloud storage backend without modifying database records or deleting local files.
"""

from pathlib import Path

from django.conf import settings
from django.core.files.base import File
from django.core.files.storage import FileSystemStorage, default_storage
from django.core.management.base import BaseCommand

from portfolio.models import Certification, Profile, Project


def _collect_media_names():
    """Collect unique relative media paths from DB models and MEDIA_ROOT."""
    ordered_names = []
    seen = set()

    def _add(raw_name):
        norm = str(raw_name or '').replace('\\', '/').lstrip('/')
        if norm and norm not in seen:
            seen.add(norm)
            ordered_names.append(norm)

    for profile in Profile.objects.all():
        if profile.profile_image and profile.profile_image.name:
            _add(profile.profile_image.name)
        if profile.resume and profile.resume.name:
            _add(profile.resume.name)

    for project in Project.objects.all():
        if project.image and project.image.name:
            _add(project.image.name)

    for cert in Certification.objects.all():
        if cert.certificate_image and cert.certificate_image.name:
            _add(cert.certificate_image.name)

    media_root = Path(settings.MEDIA_ROOT)
    if media_root.is_dir():
        for file_path in sorted(media_root.rglob('*')):
            if file_path.is_file():
                _add(file_path.relative_to(media_root).as_posix())

    return ordered_names


class Command(BaseCommand):
    help = 'Upload existing local media files to the configured persistent cloud storage backend.'

    def add_arguments(self, parser):
        parser.add_argument(
            '--overwrite',
            action='store_true',
            help='Re-upload files even if they already exist in cloud storage.',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show which files would be uploaded without modifying cloud storage.',
        )

    def handle(self, *args, **options):
        if isinstance(default_storage, FileSystemStorage):
            self.stdout.write(
                self.style.WARNING(
                    'Default storage is FileSystemStorage (no cloud media backend configured). '
                    'Set Cloudinary or S3 environment variables to migrate media to cloud storage.'
                )
            )
            return

        overwrite = options['overwrite']
        dry_run = options['dry_run']
        media_root = Path(settings.MEDIA_ROOT)
        names = _collect_media_names()

        if not names:
            self.stdout.write(self.style.SUCCESS('No media files found to migrate.'))
            return

        uploaded = 0
        skipped = 0
        missing = 0
        failed = 0

        for name in names:
            local_path = media_root / Path(name)
            try:
                already_exists = default_storage.exists(name)
            except Exception as exc:
                self.stderr.write(self.style.ERROR(f'[ERROR] Could not check "{name}": {exc}'))
                failed += 1
                continue

            if already_exists and not overwrite:
                self.stdout.write(f'[SKIP] {name} (already in cloud storage)')
                skipped += 1
                continue

            if not local_path.is_file():
                self.stdout.write(
                    self.style.WARNING(f'[MISSING] {name} (not found at {local_path})')
                )
                missing += 1
                continue

            if dry_run:
                action = 'OVERWRITE' if already_exists else 'UPLOAD'
                self.stdout.write(f'[DRY-RUN {action}] {name}')
                uploaded += 1
                continue

            try:
                if already_exists and overwrite:
                    default_storage.delete(name)
                with local_path.open('rb') as handle:
                    default_storage.save(name, File(handle, name=name))
                self.stdout.write(self.style.SUCCESS(f'[UPLOADED] {name}'))
                uploaded += 1
            except Exception as exc:
                self.stderr.write(self.style.ERROR(f'[FAILED] {name}: {exc}'))
                failed += 1

        summary = (
            f'Media migration complete: {uploaded} uploaded, {skipped} skipped, '
            f'{missing} missing locally, {failed} failed.'
        )
        if failed:
            self.stderr.write(self.style.ERROR(summary))
        else:
            self.stdout.write(self.style.SUCCESS(summary))
