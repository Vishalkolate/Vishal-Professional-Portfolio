"""
Django Admin configuration for Vishal Professional Portfolio.
"""

from django.contrib import admin

from .models import (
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

admin.site.site_header = 'Vishal Professional Portfolio Admin'
admin.site.site_title = 'Vishal Portfolio Admin'
admin.site.index_title = 'Portfolio Content Management'


class SocialLinkInline(admin.TabularInline):
    model = SocialLink
    extra = 1
    fields = ('platform', 'label', 'url', 'icon_class', 'display_order', 'is_active')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'headline', 'location', 'email', 'is_active', 'updated_at')
    list_filter = ('is_active',)
    search_fields = ('full_name', 'headline', 'location', 'email')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [SocialLinkInline]
    fieldsets = (
        ('Basic Information', {
            'fields': ('full_name', 'headline', 'location', 'is_active'),
        }),
        ('About & Objective', {
            'fields': ('career_objective', 'bio'),
        }),
        ('Contact & Media', {
            'fields': ('email', 'phone', 'profile_image', 'resume'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Education)
class EducationAdmin(admin.ModelAdmin):
    list_display = ('degree', 'institution', 'location', 'status', 'grade_label', 'grade_value', 'display_order')
    list_filter = ('status',)
    search_fields = ('degree', 'institution', 'location')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('display_order',)
    fieldsets = (
        ('Qualification', {
            'fields': ('degree', 'institution', 'location', 'status'),
        }),
        ('Duration & Grade', {
            'fields': ('start_year', 'end_year', 'grade_label', 'grade_value'),
        }),
        ('Details & Ordering', {
            'fields': ('description', 'display_order'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'proficiency', 'display_order', 'is_active', 'updated_at')
    list_filter = ('category', 'is_active')
    search_fields = ('name', 'category')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('display_order', 'is_active')
    fieldsets = (
        ('Skill Details', {
            'fields': ('name', 'category', 'proficiency', 'icon_class'),
        }),
        ('Visibility & Ordering', {
            'fields': ('display_order', 'is_active'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Internship)
class InternshipAdmin(admin.ModelAdmin):
    list_display = ('role', 'company', 'location', 'is_ongoing', 'start_date', 'end_date', 'display_order')
    list_filter = ('is_ongoing',)
    search_fields = ('role', 'company', 'location', 'description')
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('technologies_used',)
    list_editable = ('display_order',)
    fieldsets = (
        ('Role & Organization', {
            'fields': ('role', 'company', 'location', 'is_ongoing'),
        }),
        ('Duration & Responsibilities', {
            'fields': ('start_date', 'end_date', 'description', 'technologies_used'),
        }),
        ('Ordering', {
            'fields': ('display_order',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('title', 'short_description', 'is_featured', 'display_order', 'updated_at')
    list_filter = ('is_featured', 'skills')
    search_fields = ('title', 'short_description', 'description')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('skills',)
    list_editable = ('is_featured', 'display_order')
    fieldsets = (
        ('Project Overview', {
            'fields': ('title', 'slug', 'short_description', 'description', 'image'),
        }),
        ('Technologies & Links', {
            'fields': ('skills', 'github_url', 'live_url'),
        }),
        ('Display Settings', {
            'fields': ('is_featured', 'display_order'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ('role', 'company', 'employment_type', 'location', 'is_current', 'start_date', 'end_date')
    list_filter = ('employment_type', 'is_current')
    search_fields = ('role', 'company', 'location', 'description')
    readonly_fields = ('created_at', 'updated_at')
    filter_horizontal = ('skills',)
    fieldsets = (
        ('Position Details', {
            'fields': ('role', 'company', 'employment_type', 'location', 'is_current'),
        }),
        ('Timeline & Responsibilities', {
            'fields': ('start_date', 'end_date', 'description', 'skills'),
        }),
        ('Ordering', {
            'fields': ('display_order',),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(Certification)
class CertificationAdmin(admin.ModelAdmin):
    list_display = ('title', 'issuing_organization', 'issue_date', 'expiry_date', 'credential_id', 'display_order')
    list_filter = ('issuing_organization', 'issue_date')
    search_fields = ('title', 'issuing_organization', 'credential_id')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('display_order',)
    fieldsets = (
        ('Certification Info', {
            'fields': ('title', 'issuing_organization', 'issue_date', 'expiry_date'),
        }),
        ('Verification & Media', {
            'fields': ('credential_id', 'credential_url', 'certificate_image', 'display_order'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'is_read', 'created_at')
    list_filter = ('is_read', 'created_at')
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('name', 'email', 'subject', 'message', 'created_at')
    list_editable = ('is_read',)
    actions = ['mark_as_read', 'mark_as_unread']
    fieldsets = (
        ('Sender Details', {
            'fields': ('name', 'email', 'subject', 'is_read'),
        }),
        ('Message', {
            'fields': ('message',),
        }),
        ('Received', {
            'fields': ('created_at',),
        }),
    )

    @admin.action(description='Mark selected messages as read')
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)

    @admin.action(description='Mark selected messages as unread')
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)


@admin.register(SocialLink)
class SocialLinkAdmin(admin.ModelAdmin):
    list_display = ('platform', 'label', 'url', 'profile', 'display_order', 'is_active')
    list_filter = ('platform', 'is_active')
    search_fields = ('platform', 'label', 'url')
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('display_order', 'is_active')
    fieldsets = (
        ('Link Details', {
            'fields': ('profile', 'platform', 'label', 'url', 'icon_class'),
        }),
        ('Display Settings', {
            'fields': ('display_order', 'is_active'),
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )


@admin.register(CareerRole)
class CareerRoleAdmin(admin.ModelAdmin):
    list_display = ('title', 'category', 'display_order', 'is_active', 'is_featured', 'updated_at')
    list_filter = ('category', 'is_active', 'is_featured')
    search_fields = ('title', 'short_description', 'description', 'technologies')
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ('created_at', 'updated_at')
    list_editable = ('display_order', 'is_active', 'is_featured')
