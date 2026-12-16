"""
Forms for Custom Admin Dashboard authentication and portfolio CRUD management.
"""

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.files.uploadedfile import UploadedFile

from portfolio.models import (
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

from .utils import validate_image_file, validate_pdf_file


class BootstrapFormMixin:
    """Apply Bootstrap 5 classes uniformly to all form fields."""

    def _apply_bootstrap_classes(self):
        for field_name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                css_class = 'form-check-input'
            elif isinstance(widget, forms.CheckboxSelectMultiple):
                css_class = 'form-check-input'
            elif isinstance(widget, forms.Select):
                css_class = 'form-select'
            elif isinstance(widget, forms.ClearableFileInput):
                css_class = 'form-control'
            else:
                css_class = 'form-control'

            existing = widget.attrs.get('class', '')
            if css_class not in existing.split():
                widget.attrs['class'] = f'{existing} {css_class}'.strip()

            if self.is_bound and field_name in self.errors and not isinstance(widget, forms.CheckboxSelectMultiple):
                widget.attrs['class'] = f"{widget.attrs['class']} is-invalid".strip()

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._apply_bootstrap_classes()


class DashboardLoginForm(AuthenticationForm):
    """Bootstrap 5 styled login form for the custom admin dashboard."""

    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Enter your username',
                'autocomplete': 'username',
                'autofocus': True,
            }
        ),
    )
    password = forms.CharField(
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control form-control-lg',
                'placeholder': 'Enter your password',
                'autocomplete': 'current-password',
            }
        ),
    )
    remember_me = forms.BooleanField(
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )


class ProfileForm(BootstrapFormMixin, forms.ModelForm):
    """Form for managing active profile information, photo, and resume PDF."""

    class Meta:
        model = Profile
        fields = [
            'full_name',
            'headline',
            'location',
            'email',
            'phone',
            'career_objective',
            'bio',
            'profile_image',
            'resume',
            'is_active',
        ]
        widgets = {
            'career_objective': forms.Textarea(attrs={'rows': 3}),
            'bio': forms.Textarea(attrs={'rows': 4}),
            'profile_image': forms.ClearableFileInput(
                attrs={'accept': 'image/jpeg,image/png,image/webp'}
            ),
            'resume': forms.ClearableFileInput(attrs={'accept': 'application/pdf,.pdf'}),
        }

    def clean_profile_image(self):
        image = self.cleaned_data.get('profile_image')
        if isinstance(image, UploadedFile):
            validate_image_file(image)
        return image

    def clean_resume(self):
        resume = self.cleaned_data.get('resume')
        if isinstance(resume, UploadedFile):
            validate_pdf_file(resume)
        return resume


class EducationForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing academic qualifications."""

    class Meta:
        model = Education
        fields = [
            'degree',
            'institution',
            'location',
            'status',
            'start_year',
            'end_year',
            'grade_label',
            'grade_value',
            'description',
            'display_order',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class SkillForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing technical skills."""

    class Meta:
        model = Skill
        fields = [
            'name',
            'category',
            'proficiency',
            'icon_class',
            'display_order',
            'is_active',
        ]
        widgets = {
            'proficiency': forms.NumberInput(attrs={'min': 1, 'max': 100, 'placeholder': '1 - 100'}),
            'icon_class': forms.TextInput(attrs={'placeholder': 'e.g., bi bi-code-slash'}),
        }


class InternshipForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing internship records."""

    class Meta:
        model = Internship
        fields = [
            'role',
            'company',
            'location',
            'start_date',
            'end_date',
            'is_ongoing',
            'description',
            'technologies_used',
            'display_order',
        ]
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 4}),
            'technologies_used': forms.CheckboxSelectMultiple(),
        }


class ProjectForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing portfolio projects and images."""

    class Meta:
        model = Project
        fields = [
            'title',
            'short_description',
            'description',
            'image',
            'skills',
            'github_url',
            'live_url',
            'is_featured',
            'display_order',
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'image': forms.ClearableFileInput(
                attrs={'accept': 'image/jpeg,image/png,image/webp'}
            ),
            'skills': forms.CheckboxSelectMultiple(),
            'github_url': forms.URLInput(attrs={'placeholder': 'https://github.com/username/repo'}),
            'live_url': forms.URLInput(attrs={'placeholder': 'https://example.com'}),
        }

    def clean_image(self):
        image = self.cleaned_data.get('image')
        if isinstance(image, UploadedFile):
            validate_image_file(image)
        return image


class ExperienceForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing professional work experience."""

    class Meta:
        model = Experience
        fields = [
            'role',
            'company',
            'employment_type',
            'location',
            'start_date',
            'end_date',
            'is_current',
            'description',
            'skills',
            'display_order',
        ]
        widgets = {
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'description': forms.Textarea(attrs={'rows': 4}),
            'skills': forms.CheckboxSelectMultiple(),
        }


class CertificationForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing certifications and image uploads."""

    class Meta:
        model = Certification
        fields = [
            'title',
            'issuing_organization',
            'issue_date',
            'expiry_date',
            'credential_id',
            'credential_url',
            'certificate_image',
            'display_order',
        ]
        widgets = {
            'issue_date': forms.DateInput(attrs={'type': 'date'}),
            'expiry_date': forms.DateInput(attrs={'type': 'date'}),
            'certificate_image': forms.ClearableFileInput(
                attrs={'accept': 'image/jpeg,image/png,image/webp'}
            ),
        }

    def clean_certificate_image(self):
        image = self.cleaned_data.get('certificate_image')
        if isinstance(image, UploadedFile):
            validate_image_file(image)
        return image


class SocialLinkForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing social links."""

    class Meta:
        model = SocialLink
        fields = [
            'profile',
            'platform',
            'label',
            'url',
            'icon_class',
            'display_order',
            'is_active',
        ]
        widgets = {
            'url': forms.URLInput(attrs={'placeholder': 'https://...'}),
            'icon_class': forms.TextInput(attrs={'placeholder': 'e.g., bi bi-github'}),
        }


class CareerRoleForm(BootstrapFormMixin, forms.ModelForm):
    """Form for creating and editing preferred career roles and opportunities."""

    class Meta:
        model = CareerRole
        fields = [
            'title',
            'slug',
            'short_description',
            'description',
            'icon',
            'technologies',
            'category',
            'display_order',
            'is_active',
            'is_featured',
        ]
        labels = {
            'title': 'Role Title',
            'slug': 'Slug',
            'short_description': 'Short Description',
            'description': 'Full Description',
            'icon': 'Role Icon',
            'technologies': 'Technologies / Skills',
            'category': 'Category',
            'display_order': 'Display Order',
            'is_active': 'Is Active',
            'is_featured': 'Featured Role',
        }
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g., Full Stack Web Developer'}),
            'slug': forms.TextInput(attrs={'placeholder': 'Auto-generated from Role Title if left blank'}),
            'short_description': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Concise summary of the role and core responsibilities...'}),
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Optional detailed role focus and capabilities...'}),
            'icon': forms.TextInput(attrs={'placeholder': 'e.g., bi bi-code-slash'}),
            'technologies': forms.TextInput(attrs={'placeholder': 'e.g., HTML5, CSS3, Bootstrap 5, JavaScript, Python, Django, MySQL'}),
            'display_order': forms.NumberInput(attrs={'min': 0}),
        }
        help_texts = {
            'slug': 'Leave blank to generate automatically from Role Title.',
            'icon': 'Bootstrap Icons class (e.g., bi bi-layers, bi bi-terminal, bi bi-vector-pen).',
            'technologies': 'Separate technologies with commas.',
        }
