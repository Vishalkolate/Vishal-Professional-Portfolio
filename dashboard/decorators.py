"""
Authorization decorators for the Custom Admin Dashboard.
"""

from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect


def admin_required(view_func):
    """Restrict dashboard views to authenticated staff/superuser accounts."""

    @login_required(login_url='dashboard:login')
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_staff:
            messages.error(request, 'You do not have administrator permissions to access the dashboard.')
            return redirect('dashboard:login')
        return view_func(request, *args, **kwargs)

    return _wrapped_view
