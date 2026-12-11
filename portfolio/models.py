"""
Database models for Vishal Professional Portfolio.
"""

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify


def validate_date_range(start_date, end_date, is_ongoing=False, ongoing_label='ongoing'):
    """Validate start/end dates and ongoing flag consistency."""
    if is_ongoing and end_date:
        raise ValidationError({'end_date': f'An {ongoing_label} entry cannot have an end date.'})
    if start_date and end_date and end_date < start_date:
        raise ValidationError({'end_date': 'End date cannot be earlier than start date.'})


class TimeStampedModel(models.Model):
    """Abstract base model providing created and updated timestamps."""

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Profile(TimeStampedModel):
    """Personal profile and career objective displayed on the portfolio."""

    full_name = models.CharField(max_length=120)
    headline = models.CharField(
        max_length=200,
        help_text='Short professional title, e.g., Full Stack Developer',
    )
    career_objective = models.TextField()
    bio = models.TextField(blank=True, help_text='Optional extended About Me summary')
    location = models.CharField(max_length=200)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    profile_image = models.ImageField(upload_to='profile/', blank=True, null=True)
    resume = models.FileField(
        upload_to='resume/',
        blank=True,
        null=True,
        validators=[FileExtensionValidator(allowed_extensions=['pdf'])],
        help_text='Upload PDF resume only',
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Profile'
        verbose_name_plural = 'Profile'
        ordering = ['-updated_at']

    def __str__(self):
        return self.full_name


class Education(TimeStampedModel):
    """Academic qualifications and ongoing degrees."""

    STATUS_PURSUING = 'pursuing'
    STATUS_COMPLETED = 'completed'
    STATUS_CHOICES = [
        (STATUS_PURSUING, 'Currently Pursuing'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    degree = models.CharField(max_length=150)
    institution = models.CharField(max_length=200)
    location = models.CharField(max_length=150, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PURSUING)
    start_year = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1990), MaxValueValidator(2100)],
    )
    end_year = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1990), MaxValueValidator(2100)],
    )
    grade_label = models.CharField(max_length=30, blank=True, help_text='e.g., CGPA or Percentage')
    grade_value = models.CharField(max_length=30, blank=True, help_text='e.g., 7.23')
    description = models.TextField(blank=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = 'Education'
        verbose_name_plural = 'Education'
        ordering = ['display_order', '-start_year', '-created_at']

    def clean(self):
        if self.start_year and self.end_year and self.end_year < self.start_year:
            raise ValidationError({'end_year': 'End year cannot be earlier than start year.'})

    def __str__(self):
        return f'{self.degree} - {self.institution}'


class Skill(TimeStampedModel):
    """Technical skills grouped by category."""

    CATEGORY_FRONTEND = 'frontend'
    CATEGORY_BACKEND = 'backend'
    CATEGORY_DATABASE = 'database'
    CATEGORY_TOOLS = 'tools'
    CATEGORY_OTHER = 'other'
    CATEGORY_CHOICES = [
        (CATEGORY_FRONTEND, 'Frontend'),
        (CATEGORY_BACKEND, 'Backend'),
        (CATEGORY_DATABASE, 'Database'),
        (CATEGORY_TOOLS, 'Tools & Version Control'),
        (CATEGORY_OTHER, 'Other'),
    ]

    name = models.CharField(max_length=80, unique=True)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default=CATEGORY_OTHER)
    proficiency = models.PositiveSmallIntegerField(
        blank=True,
        null=True,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text='Optional percentage (1-100)',
    )
    icon_class = models.CharField(
        max_length=80,
        blank=True,
        help_text='Optional CSS icon class (e.g., bi bi-code-slash)',
    )
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'name']

    def __str__(self):
        return f'{self.name} ({self.get_category_display()})'


class Internship(TimeStampedModel):
    """Internship roles and training details."""

    role = models.CharField(max_length=150)
    company = models.CharField(max_length=200)
    location = models.CharField(max_length=150, blank=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    is_ongoing = models.BooleanField(default=True)
    description = models.TextField(blank=True)
    technologies_used = models.ManyToManyField(Skill, blank=True, related_name='internships')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', '-is_ongoing', '-start_date', '-created_at']

    def clean(self):
        validate_date_range(self.start_date, self.end_date, self.is_ongoing, ongoing_label='ongoing internship')

    def __str__(self):
        return f'{self.role} at {self.company}'


class Project(TimeStampedModel):
    """Portfolio projects with linked skills and optional links/images."""

    title = models.CharField(max_length=150, unique=True)
    slug = models.SlugField(max_length=160, unique=True, blank=True)
    short_description = models.CharField(max_length=280, blank=True)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='projects/', blank=True, null=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name='projects')
    github_url = models.URLField(blank=True)
    live_url = models.URLField(blank=True)
    is_featured = models.BooleanField(default=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', '-is_featured', '-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'project'
            slug = base_slug
            counter = 1
            while Project.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Experience(TimeStampedModel):
    """Professional work experience entries."""

    TYPE_FULL_TIME = 'full_time'
    TYPE_PART_TIME = 'part_time'
    TYPE_FREELANCE = 'freelance'
    TYPE_CONTRACT = 'contract'
    EMPLOYMENT_TYPE_CHOICES = [
        (TYPE_FULL_TIME, 'Full-time'),
        (TYPE_PART_TIME, 'Part-time'),
        (TYPE_FREELANCE, 'Freelance'),
        (TYPE_CONTRACT, 'Contract'),
    ]

    role = models.CharField(max_length=150)
    company = models.CharField(max_length=200)
    employment_type = models.CharField(max_length=20, choices=EMPLOYMENT_TYPE_CHOICES, default=TYPE_FULL_TIME)
    location = models.CharField(max_length=150, blank=True)
    start_date = models.DateField(blank=True, null=True)
    end_date = models.DateField(blank=True, null=True)
    is_current = models.BooleanField(default=False)
    description = models.TextField(blank=True)
    skills = models.ManyToManyField(Skill, blank=True, related_name='experiences')
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        verbose_name = 'Experience'
        verbose_name_plural = 'Experience'
        ordering = ['display_order', '-is_current', '-start_date', '-created_at']

    def clean(self):
        validate_date_range(self.start_date, self.end_date, self.is_current, ongoing_label='current experience')

    def __str__(self):
        return f'{self.role} at {self.company}'


class Certification(TimeStampedModel):
    """Verified certifications and credentials."""

    title = models.CharField(max_length=180)
    issuing_organization = models.CharField(max_length=180)
    issue_date = models.DateField(blank=True, null=True)
    expiry_date = models.DateField(blank=True, null=True)
    credential_id = models.CharField(max_length=120, blank=True)
    credential_url = models.URLField(blank=True)
    certificate_image = models.ImageField(upload_to='certifications/', blank=True, null=True)
    display_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['display_order', '-issue_date', '-created_at']

    def clean(self):
        validate_date_range(self.issue_date, self.expiry_date, is_ongoing=False)

    def __str__(self):
        return f'{self.title} ({self.issuing_organization})'


class ContactMessage(models.Model):
    """Messages submitted by visitors via the single-page contact form."""

    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.subject}'


class SocialLink(TimeStampedModel):
    """Social and professional profile links."""

    PLATFORM_GITHUB = 'github'
    PLATFORM_LINKEDIN = 'linkedin'
    PLATFORM_TWITTER = 'twitter'
    PLATFORM_INSTAGRAM = 'instagram'
    PLATFORM_WEBSITE = 'website'
    PLATFORM_OTHER = 'other'
    PLATFORM_CHOICES = [
        (PLATFORM_GITHUB, 'GitHub'),
        (PLATFORM_LINKEDIN, 'LinkedIn'),
        (PLATFORM_TWITTER, 'Twitter / X'),
        (PLATFORM_INSTAGRAM, 'Instagram'),
        (PLATFORM_WEBSITE, 'Personal Website'),
        (PLATFORM_OTHER, 'Other'),
    ]

    profile = models.ForeignKey(
        Profile,
        on_delete=models.CASCADE,
        related_name='social_links',
        blank=True,
        null=True,
    )
    platform = models.CharField(max_length=20, choices=PLATFORM_CHOICES, default=PLATFORM_OTHER)
    label = models.CharField(max_length=60, blank=True, help_text='Optional custom display text')
    url = models.URLField()
    icon_class = models.CharField(
        max_length=80,
        blank=True,
        help_text='Optional CSS icon class (e.g., bi bi-github)',
    )
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['display_order', 'platform']

    def __str__(self):
        return self.label or self.get_platform_display()


class CareerRole(TimeStampedModel):
    """Preferred career roles and opportunities displayed on the portfolio."""

    CATEGORY_FULLSTACK = 'fullstack'
    CATEGORY_WEB = 'web'
    CATEGORY_BACKEND = 'backend'
    CATEGORY_DESIGN = 'design'
    CATEGORY_OTHER = 'other'
    CATEGORY_CHOICES = [
        (CATEGORY_FULLSTACK, 'Full Stack'),
        (CATEGORY_WEB, 'Web Development'),
        (CATEGORY_BACKEND, 'Backend & Python'),
        (CATEGORY_DESIGN, 'UI/UX Design'),
        (CATEGORY_OTHER, 'Other'),
    ]

    title = models.CharField(max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    short_description = models.CharField(max_length=280)
    description = models.TextField(blank=True)
    icon = models.CharField(
        max_length=80,
        blank=True,
        default='bi bi-briefcase',
        help_text='Bootstrap icon class (e.g., bi bi-code-slash)',
    )
    technologies = models.CharField(
        max_length=300,
        blank=True,
        help_text='Comma-separated technologies (e.g., HTML5, CSS3, Python, Django, MySQL)',
    )
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES, default=CATEGORY_FULLSTACK)
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Career Role'
        verbose_name_plural = 'Career Roles'
        ordering = ['display_order', '-is_featured', 'title']

    def clean(self):
        self.title = (self.title or '').strip()
        self.short_description = (self.short_description or '').strip()
        if len(self.title) < 2:
            raise ValidationError({'title': 'Role title must be at least 2 characters long.'})
        if len(self.short_description) < 10:
            raise ValidationError({'short_description': 'Short description must be at least 10 characters long.'})

        candidate_slug = slugify(self.slug or self.title)
        if candidate_slug and CareerRole.objects.filter(slug=candidate_slug).exclude(pk=self.pk).exists():
            if self.slug:
                raise ValidationError({'slug': 'A career role with this slug already exists.'})

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or 'career-role'
            slug = base_slug
            counter = 1
            while CareerRole.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f'{base_slug}-{counter}'
                counter += 1
            self.slug = slug
        else:
            self.slug = slugify(self.slug) or slugify(self.title) or 'career-role'
        super().save(*args, **kwargs)

    @property
    def technology_list(self):
        return [item.strip() for item in (self.technologies or '').split(',') if item.strip()]

    @property
    def resolved_icon(self):
        raw = (self.icon or '').strip()
        if not raw:
            return 'bi bi-briefcase'
        if raw.startswith('bi-'):
            return f'bi {raw}'
        return raw

    def __str__(self):
        return self.title
