"""
Tests for Custom Admin Dashboard authentication, CRUD modules, file uploads, and inbox.
"""

import io
import shutil
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.storage import Storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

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

User = get_user_model()


def make_test_image(filename='test.png', color=(79, 70, 229)):
    buffer = io.BytesIO()
    img = Image.new('RGB', (40, 40), color=color)
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return SimpleUploadedFile(filename, buffer.read(), content_type='image/png')


def make_test_pdf(filename='resume.pdf'):
    return SimpleUploadedFile(
        filename,
        b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF',
        content_type='application/pdf',
    )


class DashboardAuthAndOverviewTests(TestCase):
    """Verify route protection, custom login/logout, and overview rendering."""

    def setUp(self):
        self.staff_user = User.objects.create_user(
            username='vishal_admin',
            password='StrongTestPassword!123',
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username='visitor_user',
            password='StrongTestPassword!123',
            is_staff=False,
        )
        Profile.objects.create(
            full_name='Vishal Kolate',
            headline='Full Stack Developer',
            location='Shevgaon, Ahilyanagar, Maharashtra, India',
            career_objective='To become a professional Full Stack Developer.',
            is_active=True,
        )
        Skill.objects.create(name='Django', category=Skill.CATEGORY_BACKEND, is_active=True)
        Education.objects.create(
            degree='B.Sc. Computer Science',
            institution='Nirmalatai Kakade College',
            status=Education.STATUS_COMPLETED,
        )
        Internship.objects.create(
            role='Full Stack Web Developer Intern',
            company='A2Z IT HUB PVT LTD',
            is_ongoing=True,
        )
        Project.objects.create(title='KisanSetu', is_featured=True)

    def test_unauthenticated_user_redirected_to_custom_login(self):
        protected_urls = [
            reverse('dashboard:index'),
            reverse('dashboard:profile'),
            reverse('dashboard:education_list'),
            reverse('dashboard:skills_list'),
            reverse('dashboard:internships_list'),
            reverse('dashboard:projects_list'),
            reverse('dashboard:experience_list'),
            reverse('dashboard:certifications_list'),
            reverse('dashboard:social_links_list'),
            reverse('dashboard:messages_list'),
        ]
        for url in protected_urls:
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('dashboard:login')}?next={url}")

    def test_non_staff_user_cannot_access_dashboard(self):
        self.client.force_login(self.regular_user)
        for url in [reverse('dashboard:index'), reverse('dashboard:profile'), reverse('dashboard:projects_list')]:
            response = self.client.get(url)
            self.assertRedirects(response, reverse('dashboard:login'))

    def test_non_staff_login_post_is_rejected(self):
        response = self.client.post(
            reverse('dashboard:login'),
            {'username': 'visitor_user', 'password': 'StrongTestPassword!123'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Staff or superuser privileges are required.')

    def test_staff_login_renders_overview_with_live_stats(self):
        response = self.client.post(
            reverse('dashboard:login'),
            {'username': 'vishal_admin', 'password': 'StrongTestPassword!123'},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vishal Kolate')
        self.assertContains(response, 'Projects')
        self.assertContains(response, 'Skills')
        self.assertContains(response, 'Education')
        self.assertContains(response, 'Internships')
        self.assertContains(response, 'Contact Messages')
        self.assertContains(response, 'Portfolio Content Breakdown')
        self.assertContains(response, 'Skills by Category')
        self.assertContains(response, 'Recent Projects')
        self.assertContains(response, 'KisanSetu')

    def test_external_next_url_is_ignored_on_login(self):
        response = self.client.post(
            f"{reverse('dashboard:login')}?next=https://evil.example.com/phish",
            {'username': 'vishal_admin', 'password': 'StrongTestPassword!123'},
        )
        self.assertRedirects(response, reverse('dashboard:index'))

    def test_logout_requires_post_and_logs_out(self):
        self.client.force_login(self.staff_user)
        get_response = self.client.get(reverse('dashboard:logout'))
        self.assertEqual(get_response.status_code, 405)

        post_response = self.client.post(reverse('dashboard:logout'))
        self.assertRedirects(post_response, reverse('dashboard:login'))


class DashboardCrudAndUploadsTests(TestCase):
    """Verify full CRUD, file upload validation/cleanup, and Contact Messages inbox."""

    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.temp_media)
        self.override.enable()

        self.staff_user = User.objects.create_user(
            username='vishal_admin',
            password='StrongTestPassword!123',
            is_staff=True,
        )
        self.client.force_login(self.staff_user)

        self.profile = Profile.objects.create(
            full_name='Vishal Kolate',
            headline='Full Stack Developer',
            location='Shevgaon, Ahilyanagar, Maharashtra, India',
            career_objective='Build responsive web apps.',
            is_active=True,
        )
        self.skill = Skill.objects.create(name='Python', category=Skill.CATEGORY_BACKEND, is_active=True)

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_profile_upload_replace_and_validation(self):
        # Invalid file types should be rejected
        bad_img = SimpleUploadedFile('fake.png', b'not an image', content_type='image/png')
        bad_pdf = SimpleUploadedFile('fake.pdf', b'not a pdf', content_type='application/pdf')
        bad_res = self.client.post(
            reverse('dashboard:profile'),
            {
                'full_name': 'Vishal Kolate',
                'headline': 'Full Stack Developer',
                'location': 'Shevgaon',
                'career_objective': 'Build apps',
                'profile_image': bad_img,
                'resume': bad_pdf,
                'is_active': True,
            },
        )
        self.assertEqual(bad_res.status_code, 200)
        self.assertIn('profile_image', bad_res.context['form'].errors)
        self.assertFormError(bad_res.context['form'], 'resume', 'The uploaded file does not appear to be a valid PDF document.')

        # Unsupported image format (.gif) should be rejected by custom validator
        gif_buf = io.BytesIO()
        Image.new('RGB', (20, 20), color=(255, 0, 0)).save(gif_buf, format='GIF')
        gif_buf.seek(0)
        gif_res = self.client.post(
            reverse('dashboard:profile'),
            {
                'full_name': 'Vishal Kolate',
                'headline': 'Full Stack Developer',
                'location': 'Shevgaon',
                'career_objective': 'Build apps',
                'profile_image': SimpleUploadedFile('avatar.gif', gif_buf.read(), content_type='image/gif'),
                'is_active': True,
            },
        )
        self.assertEqual(gif_res.status_code, 200)
        self.assertFormError(
            gif_res.context['form'],
            'profile_image',
            'Unsupported image format ".gif". Allowed formats: JPG, JPEG, PNG, WEBP.',
        )

        # Valid uploads save and replacing deletes old files
        first_img = make_test_image('avatar1.png')
        first_pdf = make_test_pdf('resume1.pdf')
        res1 = self.client.post(
            reverse('dashboard:profile'),
            {
                'full_name': 'Vishal Kolate',
                'headline': 'Full Stack Developer',
                'location': 'Shevgaon, Maharashtra',
                'career_objective': 'Build responsive web applications.',
                'profile_image': first_img,
                'resume': first_pdf,
                'is_active': True,
            },
        )
        self.assertRedirects(res1, reverse('dashboard:profile'))
        self.profile.refresh_from_db()
        old_img_name = self.profile.profile_image.name
        old_pdf_name = self.profile.resume.name
        self.assertTrue(self.profile.profile_image.storage.exists(old_img_name))
        self.assertTrue(self.profile.resume.storage.exists(old_pdf_name))

        # Replace with new files
        res2 = self.client.post(
            reverse('dashboard:profile'),
            {
                'full_name': 'Vishal Kolate',
                'headline': 'Full Stack Developer',
                'location': 'Shevgaon, Maharashtra',
                'career_objective': 'Build responsive web applications.',
                'profile_image': make_test_image('avatar2.png'),
                'resume': make_test_pdf('resume2.pdf'),
                'is_active': True,
            },
        )
        self.assertRedirects(res2, reverse('dashboard:profile'))
        self.profile.refresh_from_db()
        self.assertFalse(self.profile.profile_image.storage.exists(old_img_name))
        self.assertFalse(self.profile.resume.storage.exists(old_pdf_name))

    def test_education_crud(self):
        res = self.client.post(
            reverse('dashboard:education_create'),
            {
                'degree': 'M.Sc. Computer Science',
                'institution': 'Marutrao Ghule Patil College',
                'location': 'Ahilyanagar',
                'status': Education.STATUS_PURSUING,
                'display_order': 1,
            },
        )
        self.assertRedirects(res, reverse('dashboard:education_list'))
        edu = Education.objects.get(degree='M.Sc. Computer Science')

        list_res = self.client.get(reverse('dashboard:education_list'), {'q': 'Marutrao', 'status': 'pursuing'})
        self.assertContains(list_res, 'Marutrao Ghule Patil College')

        edit_res = self.client.post(
            reverse('dashboard:education_edit', args=[edu.pk]),
            {
                'degree': 'M.Sc. Computer Science',
                'institution': 'Marutrao Ghule Patil College',
                'location': 'Ahilyanagar, MH',
                'status': Education.STATUS_PURSUING,
                'display_order': 1,
            },
        )
        self.assertRedirects(edit_res, reverse('dashboard:education_list'))
        edu.refresh_from_db()
        self.assertEqual(edu.location, 'Ahilyanagar, MH')

        del_res = self.client.post(reverse('dashboard:education_delete', args=[edu.pk]))
        self.assertRedirects(del_res, reverse('dashboard:education_list'))
        self.assertFalse(Education.objects.filter(pk=edu.pk).exists())

    def test_skills_crud(self):
        res = self.client.post(
            reverse('dashboard:skills_create'),
            {
                'name': 'Django',
                'category': Skill.CATEGORY_BACKEND,
                'proficiency': 85,
                'display_order': 2,
                'is_active': True,
            },
        )
        self.assertRedirects(res, reverse('dashboard:skills_list'))
        skill = Skill.objects.get(name='Django')

        edit_res = self.client.post(
            reverse('dashboard:skills_edit', args=[skill.pk]),
            {
                'name': 'Django',
                'category': Skill.CATEGORY_BACKEND,
                'proficiency': 90,
                'display_order': 2,
                'is_active': True,
            },
        )
        self.assertRedirects(edit_res, reverse('dashboard:skills_list'))
        skill.refresh_from_db()
        self.assertEqual(skill.proficiency, 90)

        self.assertRedirects(
            self.client.post(reverse('dashboard:skills_delete', args=[skill.pk])),
            reverse('dashboard:skills_list'),
        )
        self.assertFalse(Skill.objects.filter(pk=skill.pk).exists())

    def test_internship_crud(self):
        res = self.client.post(
            reverse('dashboard:internships_create'),
            {
                'role': 'Full Stack Web Developer Intern',
                'company': 'A2Z IT HUB PVT LTD',
                'location': 'Ahmednagar',
                'is_ongoing': True,
                'technologies_used': [self.skill.pk],
                'display_order': 1,
            },
        )
        self.assertRedirects(res, reverse('dashboard:internships_list'))
        intern = Internship.objects.get(company='A2Z IT HUB PVT LTD')
        self.assertIn(self.skill, intern.technologies_used.all())

        self.assertRedirects(
            self.client.post(reverse('dashboard:internships_delete', args=[intern.pk])),
            reverse('dashboard:internships_list'),
        )
        self.assertFalse(Internship.objects.filter(pk=intern.pk).exists())

    def test_projects_crud_with_image_cleanup(self):
        res = self.client.post(
            reverse('dashboard:projects_create'),
            {
                'title': 'KisanSetu',
                'short_description': 'Farmer-to-Buyer Marketplace',
                'description': 'Platform connecting farmers and buyers.',
                'image': make_test_image('kisan1.png'),
                'skills': [self.skill.pk],
                'github_url': 'https://github.com/example/kisansetu',
                'is_featured': True,
                'display_order': 1,
            },
        )
        self.assertRedirects(res, reverse('dashboard:projects_list'))
        project = Project.objects.get(title='KisanSetu')
        first_img_name = project.image.name
        self.assertTrue(project.image.storage.exists(first_img_name))

        # Delete removes image from storage
        del_res = self.client.post(reverse('dashboard:projects_delete', args=[project.pk]))
        self.assertRedirects(del_res, reverse('dashboard:projects_list'))
        self.assertFalse(Project.objects.filter(pk=project.pk).exists())
        self.assertFalse(project.image.storage.exists(first_img_name))

    def test_experience_certifications_and_social_links_crud(self):
        # Experience
        exp_res = self.client.post(
            reverse('dashboard:experience_create'),
            {
                'role': 'Junior Developer',
                'company': 'Tech Corp',
                'employment_type': Experience.TYPE_FULL_TIME,
                'is_current': False,
                'display_order': 1,
            },
        )
        self.assertRedirects(exp_res, reverse('dashboard:experience_list'))
        exp = Experience.objects.get(company='Tech Corp')
        self.client.post(reverse('dashboard:experience_delete', args=[exp.pk]))
        self.assertFalse(Experience.objects.filter(pk=exp.pk).exists())

        # Certification with image upload + cleanup on delete
        cert_res = self.client.post(
            reverse('dashboard:certifications_create'),
            {
                'title': 'Python Certification',
                'issuing_organization': 'Test Institute',
                'certificate_image': make_test_image('cert.png'),
                'display_order': 1,
            },
        )
        self.assertRedirects(cert_res, reverse('dashboard:certifications_list'))
        cert = Certification.objects.get(title='Python Certification')
        cert_img_name = cert.certificate_image.name
        self.assertTrue(cert.certificate_image.storage.exists(cert_img_name))
        self.client.post(reverse('dashboard:certifications_delete', args=[cert.pk]))
        self.assertFalse(cert.certificate_image.storage.exists(cert_img_name))

        # Social Link
        social_res = self.client.post(
            reverse('dashboard:social_links_create'),
            {
                'profile': self.profile.pk,
                'platform': SocialLink.PLATFORM_GITHUB,
                'label': 'GitHub',
                'url': 'https://github.com/vishal',
                'display_order': 1,
                'is_active': True,
            },
        )
        self.assertRedirects(social_res, reverse('dashboard:social_links_list'))
        link = SocialLink.objects.get(url='https://github.com/vishal')
        self.client.post(reverse('dashboard:social_links_delete', args=[link.pk]))
        self.assertFalse(SocialLink.objects.filter(pk=link.pk).exists())

    def test_contact_messages_inbox_detail_toggle_and_delete(self):
        msg = ContactMessage.objects.create(
            name='Recruiter',
            email='recruiter@example.com',
            subject='Interview Opportunity',
            message='Hello Vishal, we reviewed your portfolio.',
        )
        self.assertFalse(msg.is_read)

        list_res = self.client.get(reverse('dashboard:messages_list'), {'status': 'unread'})
        self.assertContains(list_res, 'Interview Opportunity')

        # Viewing detail marks message as read
        detail_res = self.client.get(reverse('dashboard:message_detail', args=[msg.pk]))
        self.assertContains(detail_res, 'Hello Vishal, we reviewed your portfolio.')
        msg.refresh_from_db()
        self.assertTrue(msg.is_read)

        # Toggle back to unread
        toggle_res = self.client.post(reverse('dashboard:message_toggle_read', args=[msg.pk]))
        self.assertRedirects(toggle_res, reverse('dashboard:messages_list'))
        msg.refresh_from_db()
        self.assertFalse(msg.is_read)

        # Delete message
        del_res = self.client.post(reverse('dashboard:message_delete', args=[msg.pk]))
        self.assertRedirects(del_res, reverse('dashboard:messages_list'))
        self.assertFalse(ContactMessage.objects.filter(pk=msg.pk).exists())

    def test_career_roles_crud_filter_toggle_and_public_sync(self):
        # Create active role via dashboard
        create_res = self.client.post(
            reverse('dashboard:career_roles_create'),
            {
                'title': 'Django Backend Engineer',
                'slug': '',
                'short_description': 'Build scalable Python and Django APIs and MySQL architectures.',
                'description': 'Design clean REST APIs and relational database schemas.',
                'icon': 'bi bi-terminal',
                'technologies': 'Python, Django, MySQL',
                'category': CareerRole.CATEGORY_BACKEND,
                'display_order': 1,
                'is_active': True,
                'is_featured': True,
            },
        )
        self.assertRedirects(create_res, reverse('dashboard:career_roles_list'))
        role = CareerRole.objects.get(title='Django Backend Engineer')
        self.assertEqual(role.slug, 'django-backend-engineer')

        # Public portfolio shows active role
        pub_res = self.client.get(reverse('portfolio:home'))
        self.assertContains(pub_res, 'id="career-roles"')
        self.assertContains(pub_res, 'Django Backend Engineer')

        # Search and filter in dashboard
        search_res = self.client.get(reverse('dashboard:career_roles_list'), {'q': 'Django', 'status': 'active'})
        self.assertContains(search_res, 'Django Backend Engineer')

        # Toggle inactive via dashboard
        toggle_res = self.client.post(reverse('dashboard:career_roles_toggle_active', args=[role.pk]))
        self.assertRedirects(toggle_res, reverse('dashboard:career_roles_list'))
        role.refresh_from_db()
        self.assertFalse(role.is_active)

        # Inactive role is hidden from public portfolio
        pub_hidden = self.client.get(reverse('portfolio:home'))
        self.assertNotContains(pub_hidden, 'Django Backend Engineer')

        # Edit and reactivate role
        edit_res = self.client.post(
            reverse('dashboard:career_roles_edit', args=[role.pk]),
            {
                'title': 'Senior Python Developer',
                'slug': 'senior-python-developer',
                'short_description': 'Architect resilient Django and MySQL backend applications.',
                'description': '',
                'icon': 'bi bi-cpu',
                'technologies': 'Python, Django, MySQL, Git',
                'category': CareerRole.CATEGORY_BACKEND,
                'display_order': 2,
                'is_active': True,
                'is_featured': False,
            },
        )
        self.assertRedirects(edit_res, reverse('dashboard:career_roles_list'))
        role.refresh_from_db()
        self.assertEqual(role.title, 'Senior Python Developer')
        self.assertTrue(role.is_active)

        # Public portfolio reflects updated role
        pub_updated = self.client.get(reverse('portfolio:home'))
        self.assertContains(pub_updated, 'Senior Python Developer')

        # Delete role
        del_res = self.client.post(reverse('dashboard:career_roles_delete', args=[role.pk]))
        self.assertRedirects(del_res, reverse('dashboard:career_roles_list'))
        self.assertFalse(CareerRole.objects.filter(pk=role.pk).exists())

    def test_profile_text_update_does_not_reopen_or_delete_existing_image(self):
        upload_res = self.client.post(
            reverse('dashboard:profile'),
            {
                'full_name': 'Vishal Kolate',
                'headline': 'Full Stack Developer',
                'location': 'Shevgaon, Maharashtra',
                'career_objective': 'Build responsive web applications.',
                'profile_image': make_test_image('avatar.png'),
                'is_active': True,
            },
        )
        self.assertRedirects(upload_res, reverse('dashboard:profile'))
        self.profile.refresh_from_db()
        original_name = self.profile.profile_image.name

        with patch('dashboard.forms.validate_image_file') as mock_validate:
            text_res = self.client.post(
                reverse('dashboard:profile'),
                {
                    'full_name': 'Vishal Kolate',
                    'headline': 'Senior Full Stack Developer',
                    'location': 'Shevgaon, Maharashtra',
                    'career_objective': 'Build scalable cloud applications.',
                    'is_active': True,
                },
            )
            self.assertRedirects(text_res, reverse('dashboard:profile'))
            mock_validate.assert_not_called()

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.profile_image.name, original_name)
        self.assertTrue(self.profile.profile_image.storage.exists(original_name))

    def test_profile_image_persists_across_local_disk_wipe_with_cloud_storage(self):
        cloud_objects = {}

        class InMemoryCloudStorage(Storage):
            def _save(self, name, content):
                norm = name.replace('\\', '/').lstrip('/')
                cloud_objects[norm] = content.read()
                return norm

            def _open(self, name, mode='rb'):
                norm = name.replace('\\', '/').lstrip('/')
                if norm not in cloud_objects:
                    raise FileNotFoundError(name)
                return ContentFile(cloud_objects[norm], name=norm)

            def exists(self, name):
                return name.replace('\\', '/').lstrip('/') in cloud_objects

            def delete(self, name):
                cloud_objects.pop(name.replace('\\', '/').lstrip('/'), None)

            def size(self, name):
                return len(cloud_objects[name.replace('\\', '/').lstrip('/')])

            def url(self, name):
                norm = name.replace('\\', '/').lstrip('/')
                return f'https://cdn.example.com/media/{norm}'

        cloud_storage = InMemoryCloudStorage()
        with patch.object(Profile._meta.get_field('profile_image'), 'storage', cloud_storage):
            res = self.client.post(
                reverse('dashboard:profile'),
                {
                    'full_name': 'Vishal Kolate',
                    'headline': 'Full Stack Developer',
                    'location': 'Shevgaon, Maharashtra',
                    'career_objective': 'Build responsive web applications.',
                    'profile_image': make_test_image('persistent_avatar.png'),
                    'is_active': True,
                },
            )
            self.assertRedirects(res, reverse('dashboard:profile'))
            self.profile.refresh_from_db()
            stored_name = self.profile.profile_image.name

            # Simulate Render ephemeral local filesystem wipe (server restart / redeploy)
            shutil.rmtree(self.temp_media, ignore_errors=True)

            self.assertTrue(cloud_storage.exists(stored_name))
            self.assertEqual(
                self.profile.profile_image.url,
                f'https://cdn.example.com/media/{stored_name}',
            )
            home_res = self.client.get(reverse('portfolio:home'))
            self.assertContains(home_res, f'https://cdn.example.com/media/{stored_name}')
            self.assertNotContains(home_res, 'hero-frame-img--default')
            self.assertContains(home_res, 'data-fallback-default="1"')

    def test_failed_image_upload_preserves_existing_profile_image(self):
        class FailingUploadStorage(Storage):
            def __init__(self):
                self.files = {'profile/existing.png': b'valid-image'}
                self.deleted = []

            def _save(self, name, content):
                raise OSError('Simulated Cloudinary upload failure')

            def exists(self, name):
                return name in self.files

            def delete(self, name):
                self.deleted.append(name)
                self.files.pop(name, None)

            def url(self, name):
                return f'https://res.cloudinary.com/demo/image/upload/v1/media/{name}'

        storage = FailingUploadStorage()
        Profile.objects.filter(pk=self.profile.pk).update(profile_image='profile/existing.png')
        self.profile.refresh_from_db()

        with patch.object(Profile._meta.get_field('profile_image'), 'storage', storage):
            res = self.client.post(
                reverse('dashboard:profile'),
                {
                    'full_name': 'Vishal Kolate',
                    'headline': 'Full Stack Developer',
                    'location': 'Shevgaon, Maharashtra',
                    'career_objective': 'Build responsive web applications.',
                    'profile_image': make_test_image('new_avatar.png'),
                    'is_active': True,
                },
            )
            self.assertEqual(res.status_code, 200)
            self.assertContains(res, 'Media upload to storage failed.')

        self.profile.refresh_from_db()
        self.assertEqual(self.profile.profile_image.name, 'profile/existing.png')
        self.assertEqual(storage.deleted, [])
        self.assertIn('profile/existing.png', storage.files)
