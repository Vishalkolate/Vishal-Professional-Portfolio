"""
Configuration registry for uniform CRUD management across portfolio modules.
"""

from django.db.models import Q

from portfolio.models import (
    Certification,
    Education,
    Experience,
    Internship,
    Profile,
    Project,
    Skill,
    SocialLink,
)

from .forms import (
    CertificationForm,
    EducationForm,
    ExperienceForm,
    InternshipForm,
    ProjectForm,
    SkillForm,
    SocialLinkForm,
)
from .utils import safe_file_url


def _badge(text, color='secondary'):
    return {'type': 'badge', 'text': text, 'color': color}


def _text(value, subtext=''):
    return {'type': 'text', 'text': value or '—', 'subtext': subtext}


def _thumb(image_field, fallback_icon='bi-image'):
    return {
        'type': 'image',
        'url': safe_file_url(image_field),
        'fallback_icon': fallback_icon,
    }


def _url_cell(url, label='Open'):
    return {'type': 'link', 'url': url, 'label': label}


def _bool_filter(queryset, field_name, value):
    if value == 'true':
        return queryset.filter(**{field_name: True})
    if value == 'false':
        return queryset.filter(**{field_name: False})
    return queryset


def build_search_q(search_fields, query):
    q_obj = Q()
    for field in search_fields:
        q_obj |= Q(**{f'{field}__icontains': query})
    return q_obj


def _education_row(obj):
    grade = f'{obj.grade_label}: {obj.grade_value}'.strip(': ') if obj.grade_value else '—'
    status_color = 'warning' if obj.status == Education.STATUS_PURSUING else 'success'
    return [
        _text(obj.degree),
        _text(obj.institution),
        _text(obj.location),
        _badge(obj.get_status_display(), status_color),
        _text(grade),
        _text(str(obj.display_order)),
    ]


def _skill_row(obj):
    prof = f'{obj.proficiency}%' if obj.proficiency is not None else '—'
    return [
        _text(obj.name),
        _badge(obj.get_category_display(), 'info'),
        _text(prof),
        _badge('Active' if obj.is_active else 'Hidden', 'success' if obj.is_active else 'secondary'),
        _text(str(obj.display_order)),
    ]


def _internship_row(obj):
    techs = ', '.join(obj.technologies_used.values_list('name', flat=True)) or '—'
    return [
        _text(obj.role),
        _text(obj.company),
        _text(obj.location),
        _badge('Ongoing' if obj.is_ongoing else 'Completed', 'warning' if obj.is_ongoing else 'success'),
        _text(techs),
        _text(str(obj.display_order)),
    ]


def _project_row(obj):
    techs = ', '.join(obj.skills.values_list('name', flat=True)) or '—'
    links = []
    if obj.github_url:
        links.append(('GitHub', obj.github_url))
    if obj.live_url:
        links.append(('Live', obj.live_url))
    return [
        _thumb(obj.image, 'bi-folder2-open'),
        _text(obj.title, obj.short_description),
        _text(techs),
        {'type': 'links', 'items': links},
        _badge('Featured' if obj.is_featured else 'Standard', 'primary' if obj.is_featured else 'secondary'),
        _text(str(obj.display_order)),
    ]


def _experience_row(obj):
    return [
        _text(obj.role),
        _text(obj.company),
        _badge(obj.get_employment_type_display(), 'info'),
        _badge('Current' if obj.is_current else 'Past', 'success' if obj.is_current else 'secondary'),
        _text(str(obj.display_order)),
    ]


def _certification_row(obj):
    issued = obj.issue_date.strftime('%d %b %Y') if obj.issue_date else '—'
    return [
        _thumb(obj.certificate_image, 'bi-award'),
        _text(obj.title),
        _text(obj.issuing_organization),
        _text(issued),
        _url_cell(obj.credential_url, obj.credential_id or 'Verify') if obj.credential_url else _text(obj.credential_id),
        _text(str(obj.display_order)),
    ]


def _social_link_row(obj):
    return [
        _badge(obj.get_platform_display(), 'primary'),
        _text(obj.label or obj.get_platform_display()),
        _url_cell(obj.url, obj.url),
        _badge('Active' if obj.is_active else 'Hidden', 'success' if obj.is_active else 'secondary'),
        _text(str(obj.display_order)),
    ]


def _social_link_initial():
    active_profile = Profile.objects.filter(is_active=True).first()
    return {'profile': active_profile} if active_profile else {}


CRUD_MODULES = {
    'education': {
        'model': Education,
        'form_class': EducationForm,
        'active_nav': 'education',
        'title_singular': 'Education Record',
        'title_plural': 'Education Management',
        'subtitle': 'Manage degrees, colleges, status, and academic grades.',
        'search_fields': ('degree', 'institution', 'location'),
        'filter_param': 'status',
        'filter_label': 'All Statuses',
        'filter_choices': Education.STATUS_CHOICES,
        'columns': ['Degree', 'Institution', 'Location', 'Status', 'Grade', 'Order'],
        'row_builder': _education_row,
        'file_fields': (),
    },
    'skills': {
        'model': Skill,
        'form_class': SkillForm,
        'active_nav': 'skills',
        'title_singular': 'Skill',
        'title_plural': 'Skills Management',
        'subtitle': 'Manage technical skills, categories, and proficiency levels.',
        'search_fields': ('name', 'category'),
        'filter_param': 'category',
        'filter_label': 'All Categories',
        'filter_choices': Skill.CATEGORY_CHOICES,
        'columns': ['Skill', 'Category', 'Proficiency', 'Status', 'Order'],
        'row_builder': _skill_row,
        'file_fields': (),
    },
    'internships': {
        'model': Internship,
        'form_class': InternshipForm,
        'active_nav': 'internships',
        'title_singular': 'Internship',
        'title_plural': 'Internship Management',
        'subtitle': 'Manage ongoing and completed internship roles.',
        'search_fields': ('role', 'company', 'location', 'description'),
        'filter_param': 'is_ongoing',
        'filter_label': 'All Internships',
        'filter_choices': [('true', 'Ongoing'), ('false', 'Completed')],
        'filter_fn': lambda qs, val: _bool_filter(qs, 'is_ongoing', val),
        'prefetch': ('technologies_used',),
        'columns': ['Role', 'Company', 'Location', 'Status', 'Technologies', 'Order'],
        'row_builder': _internship_row,
        'file_fields': (),
    },
    'projects': {
        'model': Project,
        'form_class': ProjectForm,
        'active_nav': 'projects',
        'title_singular': 'Project',
        'title_plural': 'Projects Management',
        'subtitle': 'Manage portfolio projects, screenshots, technologies, and links.',
        'search_fields': ('title', 'short_description', 'description'),
        'filter_param': 'is_featured',
        'filter_label': 'All Projects',
        'filter_choices': [('true', 'Featured'), ('false', 'Standard')],
        'filter_fn': lambda qs, val: _bool_filter(qs, 'is_featured', val),
        'prefetch': ('skills',),
        'columns': ['Preview', 'Project', 'Technologies', 'Links', 'Featured', 'Order'],
        'row_builder': _project_row,
        'file_fields': ('image',),
        'preview_field': 'image',
    },
    'experience': {
        'model': Experience,
        'form_class': ExperienceForm,
        'active_nav': 'experience',
        'title_singular': 'Experience',
        'title_plural': 'Experience Management',
        'subtitle': 'Manage professional work experience entries.',
        'search_fields': ('role', 'company', 'location', 'description'),
        'filter_param': 'employment_type',
        'filter_label': 'All Employment Types',
        'filter_choices': Experience.EMPLOYMENT_TYPE_CHOICES,
        'prefetch': ('skills',),
        'columns': ['Role', 'Company', 'Type', 'Status', 'Order'],
        'row_builder': _experience_row,
        'file_fields': (),
    },
    'certifications': {
        'model': Certification,
        'form_class': CertificationForm,
        'active_nav': 'certifications',
        'title_singular': 'Certification',
        'title_plural': 'Certifications Management',
        'subtitle': 'Manage verified certifications and certificate images.',
        'search_fields': ('title', 'issuing_organization', 'credential_id'),
        'columns': ['Preview', 'Certification', 'Issuing Organization', 'Issued', 'Credential', 'Order'],
        'row_builder': _certification_row,
        'file_fields': ('certificate_image',),
        'preview_field': 'certificate_image',
    },
    'social_links': {
        'model': SocialLink,
        'form_class': SocialLinkForm,
        'active_nav': 'social_links',
        'title_singular': 'Social Link',
        'title_plural': 'Social Links Management',
        'subtitle': 'Manage GitHub, LinkedIn, and external profile links.',
        'search_fields': ('platform', 'label', 'url'),
        'filter_param': 'platform',
        'filter_label': 'All Platforms',
        'filter_choices': SocialLink.PLATFORM_CHOICES,
        'select_related': ('profile',),
        'columns': ['Platform', 'Label', 'URL', 'Status', 'Order'],
        'row_builder': _social_link_row,
        'file_fields': (),
        'initial_builder': _social_link_initial,
    },
}
