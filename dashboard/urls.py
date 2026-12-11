"""
URL routing for the Custom Admin Dashboard.
"""

from django.urls import path

from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard_index, name='index'),
    path('login/', views.dashboard_login, name='login'),
    path('logout/', views.dashboard_logout, name='logout'),

    # Profile & Resume
    path('profile/', views.profile_manage, name='profile'),

    # Contact Messages Inbox
    path('messages/', views.messages_list, name='messages_list'),
    path('messages/<int:pk>/', views.message_detail, name='message_detail'),
    path('messages/<int:pk>/toggle-read/', views.message_toggle_read, name='message_toggle_read'),
    path('messages/<int:pk>/delete/', views.message_delete, name='message_delete'),

    # Career Roles & Opportunities
    path('career-roles/', views.career_roles_list, name='career_roles_list'),
    path('career-roles/add/', views.career_roles_create, name='career_roles_create'),
    path('career-roles/<int:pk>/edit/', views.career_roles_update, name='career_roles_edit'),
    path('career-roles/<int:pk>/delete/', views.career_roles_delete, name='career_roles_delete'),
    path('career-roles/<int:pk>/toggle-active/', views.career_roles_toggle_active, name='career_roles_toggle_active'),
]

_CRUD_URL_SPECS = [
    ('education', 'education'),
    ('skills', 'skills'),
    ('internships', 'internships'),
    ('projects', 'projects'),
    ('experience', 'experience'),
    ('certifications', 'certifications'),
    ('social-links', 'social_links'),
]

for url_prefix, module_key in _CRUD_URL_SPECS:
    urlpatterns += [
        path(
            f'{url_prefix}/',
            views.crud_list,
            {'module_key': module_key},
            name=f'{module_key}_list',
        ),
        path(
            f'{url_prefix}/add/',
            views.crud_create,
            {'module_key': module_key},
            name=f'{module_key}_create',
        ),
        path(
            f'{url_prefix}/<int:pk>/edit/',
            views.crud_update,
            {'module_key': module_key},
            name=f'{module_key}_edit',
        ),
        path(
            f'{url_prefix}/<int:pk>/delete/',
            views.crud_delete,
            {'module_key': module_key},
            name=f'{module_key}_delete',
        ),
    ]
