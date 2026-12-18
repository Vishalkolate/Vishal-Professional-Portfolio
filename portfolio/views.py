"""
Views for the single-page public portfolio website.
"""

import logging
import re
import time
from collections import OrderedDict
from pathlib import Path

from django.contrib import messages
from django.http import FileResponse, Http404, HttpResponse, JsonResponse
from django.shortcuts import redirect, render

from dashboard.utils import safe_file_url

from .forms import ContactForm
from .models import (
    CareerRole,
    Certification,
    Education,
    Experience,
    Internship,
    Profile,
    Project,
    Skill,
    SocialLink,
)

SKILL_CATEGORY_ICONS = {
    Skill.CATEGORY_FRONTEND: 'bi-window-desktop',
    Skill.CATEGORY_BACKEND: 'bi-cpu',
    Skill.CATEGORY_DATABASE: 'bi-database',
    Skill.CATEGORY_TOOLS: 'bi-git',
    Skill.CATEGORY_OTHER: 'bi-stars',
}

SOCIAL_DEFAULT_ICONS = {
    SocialLink.PLATFORM_GITHUB: 'bi-github',
    SocialLink.PLATFORM_LINKEDIN: 'bi-linkedin',
    SocialLink.PLATFORM_TWITTER: 'bi-twitter-x',
    SocialLink.PLATFORM_INSTAGRAM: 'bi-instagram',
    SocialLink.PLATFORM_WEBSITE: 'bi-globe',
    SocialLink.PLATFORM_OTHER: 'bi-link-45deg',
}

MIN_RESUBMIT_SECONDS = 10
logger = logging.getLogger(__name__)


def _build_skill_groups():
    """Group active skills by category in a single database query."""
    grouped = OrderedDict()
    for skill in Skill.objects.filter(is_active=True):
        label = skill.get_category_display()
        if label not in grouped:
            grouped[label] = {
                'name': label,
                'icon': SKILL_CATEGORY_ICONS.get(skill.category, 'bi-code-slash'),
                'items': [],
            }
        grouped[label]['items'].append(skill)
    return list(grouped.values())


def _get_portfolio_context(contact_form=None):
    """Fetch all dynamic portfolio sections from MySQL with optimized queries."""
    profile = (
        Profile.objects.filter(is_active=True).first()
        or Profile.objects.first()
    )
    social_links = list(SocialLink.objects.filter(is_active=True))
    for link in social_links:
        default_icon = SOCIAL_DEFAULT_ICONS.get(link.platform, 'bi-link-45deg')
        raw_icon = (link.icon_class or '').strip()
        if raw_icon.startswith('bi '):
            raw_icon = raw_icon[3:].strip()

        if not raw_icon or (
            link.platform != SocialLink.PLATFORM_OTHER
            and raw_icon in SOCIAL_DEFAULT_ICONS.values()
            and raw_icon != default_icon
        ):
            link.resolved_icon = default_icon
        else:
            link.resolved_icon = raw_icon

    github_link = next(
        (
            l for l in social_links
            if l.platform == SocialLink.PLATFORM_GITHUB or l.label.strip().lower() == 'github'
        ),
        None,
    )
    linkedin_link = next(
        (
            l for l in social_links
            if l.platform == SocialLink.PLATFORM_LINKEDIN or l.label.strip().lower() == 'linkedin'
        ),
        None,
    )

    return {
        'profile': profile,
        'profile_image_url': safe_file_url(profile.profile_image) if profile else '',
        'skill_groups': _build_skill_groups(),
        'career_roles': list(CareerRole.objects.filter(is_active=True)),
        'educations': list(Education.objects.all()),
        'internships': list(Internship.objects.prefetch_related('technologies_used').all()),
        'experiences': list(Experience.objects.prefetch_related('skills').all()),
        'projects': list(Project.objects.prefetch_related('skills').all()),
        'certifications': list(Certification.objects.all()),
        'social_links': social_links,
        'github_link': github_link,
        'linkedin_link': linkedin_link,
        'contact_form': contact_form or ContactForm(),
    }


def _is_ajax(request):
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def home(request):
    """Render the single-page portfolio and handle contact form submissions."""
    if request.method == 'POST':
        last_submit = request.session.get('last_contact_submit_ts')
        now = time.time()
        if last_submit and (now - last_submit) < MIN_RESUBMIT_SECONDS:
            error_msg = 'Please wait a few seconds before sending another message.'
            if _is_ajax(request):
                return JsonResponse({'success': False, 'message': error_msg, 'errors': {}}, status=429)
            messages.error(request, error_msg)
            return redirect('/#contact')

        form = ContactForm(request.POST)
        if form.is_valid():
            form.save()
            request.session['last_contact_submit_ts'] = now
            success_msg = 'Thank you for reaching out! Your message has been sent successfully.'
            if _is_ajax(request):
                return JsonResponse({'success': True, 'message': success_msg})
            messages.success(request, success_msg)
            return redirect('/#contact')

        if 'website' in form.errors and len(form.errors) == 1:
            error_msg = 'Submission blocked by anti-spam check. Please ensure browser autofill is not populating hidden fields and try again.'
        else:
            error_msg = 'Please check the form fields and correct any errors.'
        if _is_ajax(request):
            return JsonResponse(
                {'success': False, 'message': error_msg, 'errors': form.errors},
                status=400,
            )
        messages.error(request, error_msg)
        return render(request, 'portfolio/index.html', _get_portfolio_context(contact_form=form))

    return render(request, 'portfolio/index.html', _get_portfolio_context())


def download_resume(request):
    """Download the active profile's PDF resume safely."""
    profile = Profile.objects.filter(is_active=True).first() or Profile.objects.first()
    if not profile or not profile.resume:
        messages.info(request, 'Resume PDF is not uploaded yet.')
        return redirect('/#hero')

    try:
        file_handle = profile.resume.open('rb')
    except FileNotFoundError as exc:
        logger.warning('Resume file "%s" was not found in storage.', profile.resume.name)
        raise Http404('Resume file not found.') from exc
    except Exception as exc:
        logger.error('Failed to access resume "%s" from storage: %s', profile.resume.name, exc)
        response = HttpResponse(
            'Resume download is temporarily unavailable. Please try again later.',
            status=503,
            content_type='text/plain; charset=utf-8',
        )
        response['Cache-Control'] = 'no-store, max-age=0'
        return response

    ext = Path(profile.resume.name).suffix.lower()
    if ext == '.pdf':
        clean_stem = re.sub(r'[^A-Za-z0-9._-]+', '_', (profile.full_name or '').strip()).strip('._') or 'Resume'
        safe_name = f'{clean_stem}_Resume.pdf'
    else:
        safe_name = Path(profile.resume.name).name

    response = FileResponse(
        file_handle,
        as_attachment=True,
        filename=safe_name,
        content_type='application/pdf',
    )
    response['Cache-Control'] = 'no-store, max-age=0'
    return response
