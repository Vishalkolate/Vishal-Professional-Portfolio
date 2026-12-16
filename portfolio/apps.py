from django.apps import AppConfig
from django.conf import settings
from django.core import checks


@checks.register(checks.Tags.security, deploy=True)
def check_cloud_media_storage(app_configs, **kwargs):
    """Warn during deployment checks if local FileSystemStorage is active in production."""
    default_backend = (getattr(settings, 'STORAGES', {}) or {}).get('default', {}).get('BACKEND', '')
    if not settings.DEBUG and default_backend == 'django.core.files.storage.FileSystemStorage':
        return [
            checks.Warning(
                'MEDIA storage is using local FileSystemStorage while DEBUG is False. '
                'On Render, local files are ephemeral and will be lost on restart or redeploy.',
                hint=(
                    'Configure Cloudinary (CLOUDINARY_URL or CLOUDINARY_CLOUD_NAME, '
                    'CLOUDINARY_API_KEY, CLOUDINARY_API_SECRET) or S3/R2 environment variables.'
                ),
                id='portfolio.W001',
            )
        ]
    return []


class PortfolioConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'portfolio'
    verbose_name = 'Portfolio'
