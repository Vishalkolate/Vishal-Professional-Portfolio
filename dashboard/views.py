"""
Views for Custom Admin Dashboard authentication, overview, CRUD modules, and inbox.
"""

import logging

from django.contrib import messages
from django.contrib.auth import login, logout
from django.core.exceptions import ImproperlyConfigured
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

try:
    from cloudinary.exceptions import Error as CloudinaryError
except ImportError:  # pragma: no cover
    CloudinaryError = OSError

from portfolio.models import (
    CareerRole,
    Certification,
    ContactMessage,
    Education,
    Experience,
    Internship,
    Profile,
    Project,
    Skill,
    SocialLink,
)

from .crud import CRUD_MODULES, build_search_q
from .decorators import admin_required
from .forms import CareerRoleForm, DashboardLoginForm, ProfileForm
from .utils import (
    delete_stored_file,
    replace_old_files_if_changed,
    safe_file_url,
    snapshot_file_refs,
)

logger = logging.getLogger(__name__)
ITEMS_PER_PAGE = 10


def _save_form_with_media(form, old_files=None):
    """Save form and clean up replaced media only after storage upload and DB write succeed."""
    try:
        with transaction.atomic():
            saved = form.save()
    except (OSError, ImproperlyConfigured, CloudinaryError) as exc:
        logger.exception('Media upload failed while saving %s: %s', form.__class__.__name__, exc)
        form.add_error(
            None,
            'Media upload to storage failed. Your existing files and data were preserved; please try again.',
        )
        return None

    if old_files:
        replace_old_files_if_changed(old_files, saved)
    return saved


def _get_module_config(module_key):
    config = CRUD_MODULES.get(module_key)
    if not config:
        raise Http404('Unknown dashboard module.')
    return config


def _query_string_without_page(request):
    params = request.GET.copy()
    params.pop('page', None)
    return params.urlencode()


@never_cache
def dashboard_login(request):
    """Custom admin login page using Django authentication."""
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('dashboard:index')

    next_url = request.GET.get('next') or request.POST.get('next') or ''

    if request.method == 'POST':
        form = DashboardLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if not user.is_staff:
                messages.error(request, 'Access denied. Staff or superuser privileges are required.')
            else:
                login(request, user)
                if not form.cleaned_data.get('remember_me'):
                    request.session.set_expiry(0)

                if next_url and url_has_allowed_host_and_scheme(
                    url=next_url,
                    allowed_hosts={request.get_host()},
                    require_https=request.is_secure(),
                ):
                    return redirect(next_url)

                messages.success(request, f'Welcome back, {user.get_full_name() or user.username}.')
                return redirect('dashboard:index')
    else:
        form = DashboardLoginForm(request)

    return render(
        request,
        'dashboard/login.html',
        {
            'form': form,
            'next': next_url,
        },
    )


@require_POST
@admin_required
def dashboard_logout(request):
    """Securely log out the authenticated admin user."""
    logout(request)
    messages.info(request, 'You have been logged out securely.')
    return redirect('dashboard:login')


@never_cache
@admin_required
def dashboard_index(request):
    """Custom admin dashboard overview with live MySQL statistics."""
    active_profile = Profile.objects.filter(is_active=True).first()
    unread_messages_count = ContactMessage.objects.filter(is_read=False).count()

    stats = {
        'projects_count': Project.objects.count(),
        'featured_projects_count': Project.objects.filter(is_featured=True).count(),
        'skills_count': Skill.objects.filter(is_active=True).count(),
        'total_skills_count': Skill.objects.count(),
        'education_count': Education.objects.count(),
        'internships_count': Internship.objects.count(),
        'ongoing_internships_count': Internship.objects.filter(is_ongoing=True).count(),
        'messages_count': ContactMessage.objects.count(),
        'unread_messages_count': unread_messages_count,
        'experience_count': Experience.objects.count(),
        'certifications_count': Certification.objects.count(),
        'social_links_count': SocialLink.objects.filter(is_active=True).count(),
        'career_roles_count': CareerRole.objects.filter(is_active=True).count(),
    }

    recent_messages = ContactMessage.objects.all()[:5]
    recent_projects = Project.objects.prefetch_related('skills').all()[:5]

    skill_category_labels = dict(Skill.CATEGORY_CHOICES)
    skills_by_category = []
    for cat_key, cat_label in Skill.CATEGORY_CHOICES:
        count = Skill.objects.filter(category=cat_key, is_active=True).count()
        if count:
            skills_by_category.append({'label': cat_label, 'count': count})

    chart_data = {
        'content_overview': [
            {'label': 'Projects', 'count': stats['projects_count']},
            {'label': 'Skills', 'count': stats['skills_count']},
            {'label': 'Education', 'count': stats['education_count']},
            {'label': 'Internships', 'count': stats['internships_count']},
            {'label': 'Experience', 'count': stats['experience_count']},
            {'label': 'Certifications', 'count': stats['certifications_count']},
            {'label': 'Career Roles', 'count': stats['career_roles_count']},
            {'label': 'Social Links', 'count': stats['social_links_count']},
            {'label': 'Messages', 'count': stats['messages_count']},
        ],
        'skills_by_category': skills_by_category,
    }

    return render(
        request,
        'dashboard/index.html',
        {
            'page_title': 'Dashboard Overview',
            'active_nav': 'overview',
            'breadcrumbs': [('Overview', None)],
            'active_profile': active_profile,
            'active_profile_image_url': safe_file_url(active_profile.profile_image) if active_profile else '',
            'active_profile_resume_url': safe_file_url(active_profile.resume) if active_profile else '',
            'stats': stats,
            'unread_messages_count': unread_messages_count,
            'recent_messages': recent_messages,
            'recent_projects': recent_projects,
            'chart_data': chart_data,
        },
    )


@never_cache
@admin_required
def profile_manage(request):
    """Create or update the active portfolio profile, photo, and resume PDF."""
    profile = Profile.objects.filter(is_active=True).first() or Profile.objects.first()

    if request.method == 'POST':
        old_files = snapshot_file_refs(profile, ('profile_image', 'resume'))
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            saved_profile = _save_form_with_media(form, old_files=old_files)
            if saved_profile is not None:
                messages.success(request, 'Profile information and media updated successfully.')
                return redirect('dashboard:profile')
        messages.error(request, 'Please correct the errors below before saving your profile.')
        if profile and profile.pk:
            profile = Profile.objects.filter(pk=profile.pk).first()
    else:
        form = ProfileForm(instance=profile)

    return render(
        request,
        'dashboard/profile_form.html',
        {
            'page_title': 'Profile & Resume Management',
            'active_nav': 'profile',
            'breadcrumbs': [('Profile & Resume', None)],
            'form': form,
            'profile': profile,
            'profile_image_url': safe_file_url(profile.profile_image) if profile else '',
            'profile_resume_url': safe_file_url(profile.resume) if profile else '',
        },
    )


@never_cache
@admin_required
def crud_list(request, module_key):
    """Display paginated, searchable, filterable list for a portfolio module."""
    cfg = _get_module_config(module_key)
    queryset = cfg['model'].objects.all()

    if cfg.get('select_related'):
        queryset = queryset.select_related(*cfg['select_related'])
    if cfg.get('prefetch'):
        queryset = queryset.prefetch_related(*cfg['prefetch'])

    search_query = request.GET.get('q', '').strip()
    if search_query:
        queryset = queryset.filter(build_search_q(cfg['search_fields'], search_query))

    filter_param = cfg.get('filter_param')
    filter_value = request.GET.get(filter_param, '').strip() if filter_param else ''
    if filter_param and filter_value:
        filter_fn = cfg.get('filter_fn')
        if filter_fn:
            queryset = filter_fn(queryset, filter_value)
        else:
            queryset = queryset.filter(**{filter_param: filter_value})

    paginator = Paginator(queryset, ITEMS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    rows = [
        {
            'obj': obj,
            'cells': cfg['row_builder'](obj),
            'edit_url': reverse(f'dashboard:{module_key}_edit', args=[obj.pk]),
            'delete_url': reverse(f'dashboard:{module_key}_delete', args=[obj.pk]),
        }
        for obj in page_obj.object_list
    ]

    return render(
        request,
        'dashboard/crud_list.html',
        {
            'page_title': cfg['title_plural'],
            'subtitle': cfg['subtitle'],
            'active_nav': cfg['active_nav'],
            'breadcrumbs': [(cfg['title_plural'], None)],
            'module_key': module_key,
            'title_singular': cfg['title_singular'],
            'list_url': reverse(f'dashboard:{module_key}_list'),
            'create_url': reverse(f'dashboard:{module_key}_create'),
            'columns': cfg['columns'],
            'rows': rows,
            'page_obj': page_obj,
            'search_query': search_query,
            'filter_param': filter_param,
            'filter_label': cfg.get('filter_label', ''),
            'filter_choices': cfg.get('filter_choices', []),
            'filter_value': filter_value,
            'total_count': paginator.count,
            'query_string': _query_string_without_page(request),
        },
    )


@never_cache
@admin_required
def crud_create(request, module_key):
    """Create a new entry for a portfolio module."""
    cfg = _get_module_config(module_key)
    form_class = cfg['form_class']

    if request.method == 'POST':
        form = form_class(request.POST, request.FILES)
        if form.is_valid():
            if _save_form_with_media(form) is not None:
                messages.success(request, f"{cfg['title_singular']} created successfully.")
                return redirect(f'dashboard:{module_key}_list')
        messages.error(request, 'Please fix the validation errors below.')
    else:
        initial = cfg['initial_builder']() if cfg.get('initial_builder') else None
        form = form_class(initial=initial)

    return render(
        request,
        'dashboard/crud_form.html',
        {
            'page_title': f"Add {cfg['title_singular']}",
            'active_nav': cfg['active_nav'],
            'breadcrumbs': [
                (cfg['title_plural'], reverse(f'dashboard:{module_key}_list')),
                (f"Add {cfg['title_singular']}", None),
            ],
            'module_key': module_key,
            'title_singular': cfg['title_singular'],
            'title_plural': cfg['title_plural'],
            'list_url': reverse(f'dashboard:{module_key}_list'),
            'form': form,
            'is_edit': False,
            'has_file_upload': bool(cfg.get('file_fields')),
            'preview_url': '',
        },
    )


@never_cache
@admin_required
def crud_update(request, module_key, pk):
    """Edit an existing entry for a portfolio module."""
    cfg = _get_module_config(module_key)
    instance = get_object_or_404(cfg['model'], pk=pk)
    form_class = cfg['form_class']
    file_fields = cfg.get('file_fields', ())

    if request.method == 'POST':
        old_files = snapshot_file_refs(instance, file_fields)
        form = form_class(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            if _save_form_with_media(form, old_files=old_files) is not None:
                messages.success(request, f"{cfg['title_singular']} updated successfully.")
                return redirect(f'dashboard:{module_key}_list')
        messages.error(request, 'Please fix the validation errors below.')
        instance = get_object_or_404(cfg['model'], pk=pk)
    else:
        form = form_class(instance=instance)

    preview_field = cfg.get('preview_field')
    preview_obj = getattr(instance, preview_field, None) if preview_field else None
    preview_url = safe_file_url(preview_obj)

    return render(
        request,
        'dashboard/crud_form.html',
        {
            'page_title': f"Edit {cfg['title_singular']}",
            'active_nav': cfg['active_nav'],
            'breadcrumbs': [
                (cfg['title_plural'], reverse(f'dashboard:{module_key}_list')),
                (f"Edit {cfg['title_singular']}", None),
            ],
            'module_key': module_key,
            'title_singular': cfg['title_singular'],
            'title_plural': cfg['title_plural'],
            'list_url': reverse(f'dashboard:{module_key}_list'),
            'form': form,
            'instance': instance,
            'is_edit': True,
            'has_file_upload': bool(file_fields),
            'preview_url': preview_url,
        },
    )


@require_POST
@admin_required
def crud_delete(request, module_key, pk):
    """Delete an entry and safely remove any attached media files."""
    cfg = _get_module_config(module_key)
    instance = get_object_or_404(cfg['model'], pk=pk)
    files_to_delete = [getattr(instance, field, None) for field in cfg.get('file_fields', ())]
    label = str(instance)
    instance.delete()

    for file_field in files_to_delete:
        delete_stored_file(file_field)

    messages.success(request, f"{cfg['title_singular']} '{label}' deleted successfully.")
    return redirect(f'dashboard:{module_key}_list')


@never_cache
@admin_required
def messages_list(request):
    """Display visitor contact messages with search, read/unread filter, and pagination."""
    queryset = ContactMessage.objects.all()

    search_query = request.GET.get('q', '').strip()
    if search_query:
        queryset = queryset.filter(
            Q(name__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(subject__icontains=search_query)
            | Q(message__icontains=search_query)
        )

    status_filter = request.GET.get('status', '').strip()
    if status_filter == 'unread':
        queryset = queryset.filter(is_read=False)
    elif status_filter == 'read':
        queryset = queryset.filter(is_read=True)

    paginator = Paginator(queryset, ITEMS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'dashboard/messages_list.html',
        {
            'page_title': 'Contact Messages Inbox',
            'active_nav': 'messages',
            'breadcrumbs': [('Contact Messages', None)],
            'page_obj': page_obj,
            'search_query': search_query,
            'status_filter': status_filter,
            'total_count': paginator.count,
            'query_string': _query_string_without_page(request),
        },
    )


@never_cache
@admin_required
def message_detail(request, pk):
    """View full visitor message details and mark as read."""
    message_obj = get_object_or_404(ContactMessage, pk=pk)
    if not message_obj.is_read:
        message_obj.is_read = True
        message_obj.save(update_fields=['is_read'])

    return render(
        request,
        'dashboard/message_detail.html',
        {
            'page_title': 'Message Details',
            'active_nav': 'messages',
            'breadcrumbs': [
                ('Contact Messages', reverse('dashboard:messages_list')),
                ('Message Details', None),
            ],
            'message_obj': message_obj,
        },
    )


@require_POST
@admin_required
def message_toggle_read(request, pk):
    """Toggle read/unread status of a contact message."""
    message_obj = get_object_or_404(ContactMessage, pk=pk)
    message_obj.is_read = not message_obj.is_read
    message_obj.save(update_fields=['is_read'])
    state_label = 'read' if message_obj.is_read else 'unread'
    messages.success(request, f'Message marked as {state_label}.')

    next_url = request.POST.get('next')
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect('dashboard:messages_list')


@require_POST
@admin_required
def message_delete(request, pk):
    """Delete a contact message."""
    message_obj = get_object_or_404(ContactMessage, pk=pk)
    sender = message_obj.name
    message_obj.delete()
    messages.success(request, f"Message from '{sender}' deleted successfully.")
    return redirect('dashboard:messages_list')


@never_cache
@admin_required
def career_roles_list(request):
    """Manage preferred career roles with stats, search, status filter, and display_order sorting."""
    all_roles = CareerRole.objects.all()
    total_roles_count = all_roles.count()
    active_roles_count = all_roles.filter(is_active=True).count()
    inactive_roles_count = total_roles_count - active_roles_count

    queryset = all_roles
    search_query = request.GET.get('q', '').strip()
    if search_query:
        queryset = queryset.filter(
            Q(title__icontains=search_query)
            | Q(short_description__icontains=search_query)
            | Q(technologies__icontains=search_query)
        )

    status_filter = request.GET.get('status', '').strip()
    if status_filter == 'active':
        queryset = queryset.filter(is_active=True)
    elif status_filter == 'inactive':
        queryset = queryset.filter(is_active=False)

    category_filter = request.GET.get('category', '').strip()
    if category_filter:
        queryset = queryset.filter(category=category_filter)

    sort_param = request.GET.get('sort', 'display_order').strip()
    allowed_sorts = {
        'display_order': ('display_order', '-is_featured', 'title'),
        '-display_order': ('-display_order', 'title'),
        'title': ('title',),
        '-updated_at': ('-updated_at',),
    }
    queryset = queryset.order_by(*allowed_sorts.get(sort_param, allowed_sorts['display_order']))

    paginator = Paginator(queryset, ITEMS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'dashboard/career_roles_list.html',
        {
            'page_title': 'Career Roles Management',
            'active_nav': 'career_roles',
            'breadcrumbs': [('Career Roles', None)],
            'page_obj': page_obj,
            'total_roles_count': total_roles_count,
            'active_roles_count': active_roles_count,
            'inactive_roles_count': inactive_roles_count,
            'filtered_count': paginator.count,
            'search_query': search_query,
            'status_filter': status_filter,
            'category_filter': category_filter,
            'category_choices': CareerRole.CATEGORY_CHOICES,
            'sort_param': sort_param,
            'query_string': _query_string_without_page(request),
        },
    )


@never_cache
@admin_required
def career_roles_create(request):
    """Create a new preferred career role."""
    if request.method == 'POST':
        form = CareerRoleForm(request.POST)
        if form.is_valid():
            role = form.save()
            messages.success(request, f"Career Role '{role.title}' created successfully.")
            return redirect('dashboard:career_roles_list')
        messages.error(request, 'Please fix the validation errors below.')
    else:
        form = CareerRoleForm(initial={'display_order': CareerRole.objects.count() + 1})

    return render(
        request,
        'dashboard/crud_form.html',
        {
            'page_title': 'Add Career Role',
            'active_nav': 'career_roles',
            'breadcrumbs': [
                ('Career Roles', reverse('dashboard:career_roles_list')),
                ('Add Career Role', None),
            ],
            'module_key': 'career_roles',
            'title_singular': 'Career Role',
            'title_plural': 'Career Roles Management',
            'list_url': reverse('dashboard:career_roles_list'),
            'form': form,
            'is_edit': False,
            'has_file_upload': False,
            'preview_url': '',
        },
    )


@never_cache
@admin_required
def career_roles_update(request, pk):
    """Edit an existing preferred career role."""
    role = get_object_or_404(CareerRole, pk=pk)
    if request.method == 'POST':
        form = CareerRoleForm(request.POST, instance=role)
        if form.is_valid():
            updated = form.save()
            messages.success(request, f"Career Role '{updated.title}' updated successfully.")
            return redirect('dashboard:career_roles_list')
        messages.error(request, 'Please fix the validation errors below.')
    else:
        form = CareerRoleForm(instance=role)

    return render(
        request,
        'dashboard/crud_form.html',
        {
            'page_title': 'Edit Career Role',
            'active_nav': 'career_roles',
            'breadcrumbs': [
                ('Career Roles', reverse('dashboard:career_roles_list')),
                ('Edit Career Role', None),
            ],
            'module_key': 'career_roles',
            'title_singular': 'Career Role',
            'title_plural': 'Career Roles Management',
            'list_url': reverse('dashboard:career_roles_list'),
            'form': form,
            'instance': role,
            'is_edit': True,
            'has_file_upload': False,
            'preview_url': '',
        },
    )


@require_POST
@admin_required
def career_roles_delete(request, pk):
    """Delete an existing career role."""
    role = get_object_or_404(CareerRole, pk=pk)
    title = role.title
    role.delete()
    messages.success(request, f"Career Role '{title}' deleted successfully.")
    return redirect('dashboard:career_roles_list')


@require_POST
@admin_required
def career_roles_toggle_active(request, pk):
    """Quickly activate or deactivate a career role from the dashboard list."""
    role = get_object_or_404(CareerRole, pk=pk)
    role.is_active = not role.is_active
    role.save(update_fields=['is_active', 'updated_at'])
    state_label = 'activated' if role.is_active else 'deactivated'
    messages.success(request, f"Career Role '{role.title}' {state_label}.")
    return redirect('dashboard:career_roles_list')
