"""
Context processors for the Custom Admin Dashboard.
"""

from portfolio.models import ContactMessage


def dashboard_notifications(request):
    """Provide unread contact message count and recent unread previews across dashboard pages."""
    if (
        request.path.startswith('/dashboard/')
        and request.user.is_authenticated
        and request.user.is_staff
    ):
        unread_qs = ContactMessage.objects.filter(is_read=False)
        return {
            'unread_messages_count': unread_qs.count(),
            'recent_unread_messages': list(unread_qs[:4]),
        }
    return {}
