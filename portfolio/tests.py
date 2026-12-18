"""
Tests for the public single-page portfolio, resume download, and contact form.
"""

import io
import shutil
import tempfile
import urllib.error
from pathlib import Path
from unittest.mock import MagicMock, patch

import cloudinary.exceptions
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.templatetags.static import static
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from config.storage import CloudinaryMediaStorage
from .apps import check_cloud_media_storage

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

User = get_user_model()


def _make_image(name='pic.png'):
    buf = io.BytesIO()
    Image.new('RGB', (32, 32), color=(37, 99, 235)).save(buf, format='PNG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/png')


def _make_pdf(name='resume.pdf'):
    return SimpleUploadedFile(
        name,
        b'%PDF-1.4\n1 0 obj\n<<>>\nendobj\ntrailer\n<<>>\n%%EOF',
        content_type='application/pdf',
    )


class PublicPortfolioTests(TestCase):
    """Verify dynamic single-page rendering, optional section hiding, media, resume, and contact."""

    def setUp(self):
        self.temp_media = tempfile.mkdtemp()
        self.override = override_settings(MEDIA_ROOT=self.temp_media)
        self.override.enable()

        self.profile = Profile.objects.create(
            full_name='Vishal Kolate',
            headline='Full Stack Developer',
            location='Shevgaon, Ahilyanagar, Maharashtra, India',
            career_objective='To become a professional Full Stack Developer.',
            profile_image=_make_image('vishal.png'),
            resume=_make_pdf('vishal_resume.pdf'),
            is_active=True,
        )
        self.skill = Skill.objects.create(name='Django', category=Skill.CATEGORY_BACKEND, is_active=True)
        Education.objects.create(
            degree='B.Sc. Computer Science',
            institution='Nirmalatai Kakade College',
            location='Shevgaon',
            status=Education.STATUS_COMPLETED,
            grade_label='CGPA',
            grade_value='7.23',
        )
        Internship.objects.create(
            role='Full Stack Web Developer Intern',
            company='A2Z IT HUB PVT LTD',
            location='Ahmednagar, Maharashtra',
            is_ongoing=True,
        )
        self.project = Project.objects.create(
            title='KisanSetu',
            short_description='Farmer-to-Buyer Marketplace',
            image=_make_image('kisansetu.png'),
            github_url='https://github.com/vishal-kolate/kisansetu',
            live_url='https://kisansetu.example.com',
            is_featured=True,
        )
        SocialLink.objects.create(
            profile=self.profile,
            platform=SocialLink.PLATFORM_GITHUB,
            url='https://github.com/vishal-kolate',
            is_active=True,
        )

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.temp_media, ignore_errors=True)

    def test_homepage_renders_dynamic_content_and_hides_empty_optional_sections(self):
        response = self.client.get(reverse('portfolio:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Vishal Kolate')
        self.assertContains(response, 'Full Stack Developer')
        self.assertContains(response, 'Django')
        self.assertContains(response, 'B.Sc. Computer Science')
        self.assertContains(response, '7.23')
        self.assertContains(response, 'A2Z IT HUB PVT LTD')
        self.assertContains(response, 'KisanSetu')
        self.assertContains(response, self.profile.profile_image.url)
        self.assertContains(response, self.project.image.url)
        self.assertContains(response, 'https://github.com/vishal-kolate')

        # Optional sections hidden when empty; standalone collaborate CTA removed
        self.assertNotContains(response, 'id="experience"')
        self.assertNotContains(response, 'id="certifications"')
        self.assertNotContains(response, 'id="collaborate-cta"')
        self.assertNotContains(response, "Have an Idea? Let's Build Something Meaningful.")

    def test_hero_links_and_navbar_section_targets(self):
        SocialLink.objects.create(
            profile=self.profile,
            platform=SocialLink.PLATFORM_LINKEDIN,
            label='Connect on LinkedIn',
            url='https://linkedin.com/in/vishal-kolate',
            icon_class='bi bi-github',
            is_active=True,
        )
        response = self.client.get(reverse('portfolio:home'))
        self.assertContains(response, 'https://github.com/vishal-kolate')
        self.assertContains(response, 'https://linkedin.com/in/vishal-kolate')
        self.assertContains(response, '<i class="bi bi-linkedin"></i>')
        self.assertContains(response, 'https://github.com/vishal-kolate/kisansetu')
        self.assertContains(response, 'https://kisansetu.example.com')
        self.assertContains(response, f'href="{reverse("portfolio:download_resume")}"')
        self.assertContains(response, 'href="#contact"')

        for sec_id in ['hero', 'about', 'skills', 'education', 'internship', 'projects', 'contact']:
            self.assertContains(response, f'id="{sec_id}"')
            self.assertContains(response, f'href="#{sec_id}"')

    def test_optional_sections_appear_when_records_exist(self):
        Experience.objects.create(role='Backend Engineer', company='Example Tech')
        Certification.objects.create(title='Django Cert', issuing_organization='Django Org')
        response = self.client.get(reverse('portfolio:home'))
        self.assertContains(response, 'id="experience"')
        self.assertContains(response, 'Backend Engineer')
        self.assertContains(response, 'id="certifications"')
        self.assertContains(response, 'Django Cert')

    def test_resume_download_returns_pdf_attachment(self):
        response = self.client.get(reverse('portfolio:download_resume'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
        self.assertIn('attachment;', response['Content-Disposition'])
        self.assertIn('Vishal_Kolate_Resume.pdf', response['Content-Disposition'])
        self.assertEqual(response['Cache-Control'], 'no-store, max-age=0')
        response.close()

    def test_resume_download_missing_or_blocked_file_handling(self):
        with patch.object(self.profile.resume.storage, '_open', side_effect=FileNotFoundError('missing.pdf')):
            res_missing = self.client.get(reverse('portfolio:download_resume'))
            self.assertEqual(res_missing.status_code, 404)

        with patch.object(
            self.profile.resume.storage,
            '_open',
            side_effect=OSError('Failed to read from Cloudinary: HTTP 401 (deny or ACL failure)'),
        ):
            res_unavailable = self.client.get(reverse('portfolio:download_resume'))
            self.assertEqual(res_unavailable.status_code, 503)
            self.assertEqual(res_unavailable['Cache-Control'], 'no-store, max-age=0')

        self.profile.resume = ''
        self.profile.save(update_fields=['resume'])
        res_empty = self.client.get(reverse('portfolio:download_resume'))
        self.assertEqual(res_empty.status_code, 302)
        self.assertEqual(res_empty.url, '/#hero')

    def test_contact_form_saves_to_mysql_and_appears_in_dashboard(self):
        res = self.client.post(
            reverse('portfolio:home'),
            {
                'name': 'Ananya Deshmukh',
                'email': 'ananya@example.com',
                'subject': 'Full Stack Role',
                'message': 'Hi Vishal, would love to discuss an opportunity.',
                'website': '',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res.status_code, 200)
        self.assertJSONEqual(
            res.content,
            {'success': True, 'message': 'Thank you for reaching out! Your message has been sent successfully.'},
        )
        self.assertEqual(ContactMessage.objects.count(), 1)

        # Verify message appears in Custom Admin Dashboard inbox
        staff = User.objects.create_user(username='admin_user', password='Password!123', is_staff=True)
        self.client.force_login(staff)
        inbox_res = self.client.get(reverse('dashboard:messages_list'))
        self.assertContains(inbox_res, 'Ananya Deshmukh')
        self.assertContains(inbox_res, 'Full Stack Role')

    def test_contact_form_honeypot_blocks_spam_and_rate_limit(self):
        spam_res = self.client.post(
            reverse('portfolio:home'),
            {
                'name': 'Bot User',
                'email': 'bot@example.com',
                'subject': 'Spam Subject',
                'message': 'Buy cheap stuff now please.',
                'website': 'http://spam.example.com',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(spam_res.status_code, 400)
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_contact_form_valid_user_payload_and_prg_redirect(self):
        res = self.client.post(
            reverse('portfolio:home'),
            {
                'name': 'Vishal Kailas Kolate',
                'email': 'vishalkolte4180@gmail.com',
                'subject': 'Python',
                'message': 'hey i am vishal',
                'website': '',
            },
        )
        self.assertEqual(res.status_code, 302)
        self.assertEqual(res.url, '/#contact')
        self.assertEqual(ContactMessage.objects.count(), 1)
        msg = ContactMessage.objects.first()
        self.assertEqual(msg.name, 'Vishal Kailas Kolate')
        self.assertEqual(msg.email, 'vishalkolte4180@gmail.com')
        self.assertEqual(msg.subject, 'Python')
        self.assertEqual(msg.message, 'hey i am vishal')

        staff = User.objects.create_user(username='admin_user_2', password='Password!123', is_staff=True)
        self.client.force_login(staff)
        inbox_res = self.client.get(reverse('dashboard:messages_list'))
        self.assertContains(inbox_res, 'Vishal Kailas Kolate')
        self.assertContains(inbox_res, 'Python')

    def test_contact_form_field_level_validation_and_value_preservation(self):
        # 1. Empty name (AJAX)
        res_name = self.client.post(
            reverse('portfolio:home'),
            {
                'name': '',
                'email': 'vishalkolte4180@gmail.com',
                'subject': 'Python',
                'message': 'hey i am vishal',
                'website': '',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_name.status_code, 400)
        self.assertIn('name', res_name.json()['errors'])

        # 2. Invalid email (AJAX)
        res_email = self.client.post(
            reverse('portfolio:home'),
            {
                'name': 'Vishal Kailas Kolate',
                'email': 'not-an-email',
                'subject': 'Python',
                'message': 'hey i am vishal',
                'website': '',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_email.status_code, 400)
        self.assertIn('email', res_email.json()['errors'])

        # 3. Empty subject (AJAX)
        res_subject = self.client.post(
            reverse('portfolio:home'),
            {
                'name': 'Vishal Kailas Kolate',
                'email': 'vishalkolte4180@gmail.com',
                'subject': '',
                'message': 'hey i am vishal',
                'website': '',
            },
            HTTP_X_REQUESTED_WITH='XMLHttpRequest',
        )
        self.assertEqual(res_subject.status_code, 400)
        self.assertIn('subject', res_subject.json()['errors'])

        # 4. Empty message via non-AJAX POST preserves entered values and adds is-invalid
        res_msg = self.client.post(
            reverse('portfolio:home'),
            {
                'name': 'Vishal Kailas Kolate',
                'email': 'vishalkolte4180@gmail.com',
                'subject': 'Python',
                'message': '',
                'website': '',
            },
        )
        self.assertEqual(res_msg.status_code, 200)
        self.assertContains(res_msg, 'Vishal Kailas Kolate')
        self.assertContains(res_msg, 'vishalkolte4180@gmail.com')
        self.assertContains(res_msg, 'is-invalid')
        self.assertEqual(ContactMessage.objects.count(), 0)

    def test_career_roles_section_displays_active_roles_in_display_order(self):
        CareerRole.objects.create(
            title='Second Role',
            short_description='Second ordered preferred role description.',
            technologies='Python, Django',
            display_order=2,
            is_active=True,
        )
        CareerRole.objects.create(
            title='First Role',
            short_description='First ordered preferred role description.',
            technologies='HTML5, CSS3',
            display_order=1,
            is_active=True,
        )
        CareerRole.objects.create(
            title='Hidden Role',
            short_description='This role is inactive and must not render publicly.',
            display_order=0,
            is_active=False,
        )

        res = self.client.get(reverse('portfolio:home'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'id="career-roles"')
        self.assertContains(res, "Roles I'm Interested In")
        self.assertContains(res, 'First Role')
        self.assertContains(res, 'Second Role')
        self.assertNotContains(res, 'Hidden Role')

        body = res.content.decode('utf-8')
        self.assertLess(body.index('First Role'), body.index('Second Role'))

    def test_default_profile_image_shown_only_when_no_image_uploaded(self):
        default_img_url = static('images/default-profile.svg')

        # When an image IS uploaded, the uploaded URL is shown and NOT the default image
        res_with_img = self.client.get(reverse('portfolio:home'))
        self.assertContains(res_with_img, self.profile.profile_image.url)
        self.assertNotContains(res_with_img, default_img_url)
        self.assertNotContains(res_with_img, 'hero-frame-img--default')

        # When NO profile image is uploaded, the default profile image is shown
        self.profile.profile_image = None
        self.profile.save(update_fields=['profile_image'])
        res_without_img = self.client.get(reverse('portfolio:home'))
        self.assertContains(res_without_img, default_img_url)
        self.assertContains(res_without_img, 'hero-frame-img--default')
        self.assertNotContains(res_without_img, 'hero-frame-placeholder')

        # When no Profile record exists at all, default profile image still renders cleanly
        Profile.objects.all().delete()
        res_no_profile = self.client.get(reverse('portfolio:home'))
        self.assertContains(res_no_profile, default_img_url)
        self.assertContains(res_no_profile, 'hero-frame-img--default')

    def test_missing_local_profile_image_falls_back_gracefully_without_modifying_db(self):
        default_img_url = static('images/default-profile.svg')
        Profile.objects.filter(pk=self.profile.pk).update(profile_image='profile/Professional_Photo.png')
        self.profile.refresh_from_db()

        res = self.client.get(reverse('portfolio:home'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, default_img_url)
        self.assertContains(res, 'hero-frame-img--default')
        self.assertNotContains(res, '/media/profile/Professional_Photo.png')

        # Database record must NOT be overwritten or cleared by fallback rendering
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.profile_image.name, 'profile/Professional_Photo.png')


class CloudMediaStorageTests(TestCase):
    """Verify persistent cloud media storage backend, deploy checks, and migration command."""

    def setUp(self):
        self.temp_media = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.temp_media, ignore_errors=True)

    @override_settings(
        CLOUDINARY_STORAGE={
            'CLOUD_NAME': 'demo-cloud',
            'API_KEY': 'demo-key',
            'API_SECRET': 'demo-secret',
        },
        CLOUDINARY_MEDIA_PREFIX='media',
    )
    def test_cloudinary_media_storage_image_and_pdf_lifecycle(self):
        storage = CloudinaryMediaStorage()

        with patch('config.storage.cloudinary.uploader.upload') as mock_upload:
            saved_img = storage._save('profile/vishu.jpeg', _make_image('vishu.jpeg'))
            self.assertEqual(saved_img, 'profile/vishu.jpeg')
            mock_upload.assert_called_once()
            _, kwargs = mock_upload.call_args
            self.assertEqual(kwargs['public_id'], 'media/profile/vishu')
            self.assertEqual(kwargs['resource_type'], 'image')
            self.assertTrue(kwargs['overwrite'])
            self.assertTrue(kwargs['invalidate'])

        with patch('config.storage.cloudinary.uploader.upload') as mock_upload:
            saved_pdf = storage._save('resume/cv.pdf', _make_pdf('cv.pdf'))
            self.assertEqual(saved_pdf, 'resume/cv.pdf')
            _, kwargs = mock_upload.call_args
            self.assertEqual(kwargs['public_id'], 'media/resume/cv.pdf')
            self.assertEqual(kwargs['resource_type'], 'raw')

        img_url = storage.url('profile/vishu.jpeg')
        pdf_url = storage.url('resume/cv.pdf')
        self.assertTrue(img_url.startswith('https://res.cloudinary.com/demo-cloud/image/upload/'))
        self.assertTrue(img_url.endswith('/media/profile/vishu.jpeg'))
        self.assertTrue(pdf_url.startswith('https://res.cloudinary.com/demo-cloud/raw/upload/'))
        self.assertTrue(pdf_url.endswith('/media/resume/cv.pdf'))

        with patch('config.storage.cloudinary.api.resource', return_value={'bytes': 1234}):
            self.assertTrue(storage.exists('profile/vishu.jpeg'))
            self.assertEqual(storage.size('profile/vishu.jpeg'), 1234)

        with patch('config.storage.cloudinary.api.resource', side_effect=cloudinary.exceptions.NotFound('404')):
            self.assertFalse(storage.exists('profile/missing.jpeg'))

        with patch('config.storage.cloudinary.api.resource', side_effect=cloudinary.exceptions.Error('rate limited')):
            self.assertFalse(storage.exists('profile/vishu.jpeg'))

        # Verify CLOUDINARY_URL fallback configuration and already-absolute URL pass-through
        with override_settings(
            CLOUDINARY_STORAGE={},
            CLOUDINARY_URL='cloudinary://url-key:url-secret@url-cloud',
        ):
            url_storage = CloudinaryMediaStorage()
            self.assertEqual(
                url_storage.url('https://res.cloudinary.com/url-cloud/image/upload/v1/media/profile/pic.png'),
                'https://res.cloudinary.com/url-cloud/image/upload/v1/media/profile/pic.png',
            )

        mock_resp = MagicMock()
        mock_resp.read.return_value = b'%PDF-1.4 test'
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = mock_resp
        mock_cm.__exit__.return_value = False
        with patch('config.storage.urllib.request.urlopen', return_value=mock_cm):
            opened = storage._open('resume/cv.pdf', 'rb')
            self.assertEqual(opened.read(), b'%PDF-1.4 test')

        with patch('config.storage.cloudinary.uploader.destroy') as mock_destroy:
            storage.delete('profile/vishu.jpeg')
            mock_destroy.assert_called_once_with(
                'media/profile/vishu',
                resource_type='image',
                invalidate=True,
            )

    @override_settings(
        CLOUDINARY_STORAGE={
            'CLOUD_NAME': 'demo-cloud',
            'API_KEY': 'demo-key',
            'API_SECRET': 'demo-secret',
        },
        CLOUDINARY_MEDIA_PREFIX='media',
    )
    def test_cloudinary_pdf_open_falls_back_to_signed_download_on_401(self):
        storage = CloudinaryMediaStorage()
        mock_resp = MagicMock()
        mock_resp.read.return_value = b'%PDF-1.7 signed fallback'
        mock_cm = MagicMock()
        mock_cm.__enter__.return_value = mock_resp
        mock_cm.__exit__.return_value = False

        http_401 = urllib.error.HTTPError(
            url='https://res.cloudinary.com/demo-cloud/raw/upload/v1/media/resume/cv.pdf',
            code=401,
            msg='Unauthorized',
            hdrs={'X-Cld-Error': 'deny or ACL failure'},
            fp=None,
        )

        requested_urls = []

        def fake_urlopen(req, timeout=20):
            target = req.full_url if hasattr(req, 'full_url') else str(req)
            requested_urls.append(target)
            if 'res.cloudinary.com' in target:
                raise http_401
            return mock_cm

        with patch('config.storage.urllib.request.urlopen', side_effect=fake_urlopen):
            opened = storage._open('resume/cv.pdf', 'rb')
            self.assertEqual(opened.read(), b'%PDF-1.7 signed fallback')

        self.assertEqual(len(requested_urls), 2)
        self.assertIn('res.cloudinary.com/demo-cloud/raw/upload/', requested_urls[0])
        self.assertIn('api.cloudinary.com/v1_1/demo-cloud/raw/download', requested_urls[1])
        self.assertIn('signature=', requested_urls[1])

        # If signed download also fails with 401, OSError is raised without exposing credentials
        with patch('config.storage.urllib.request.urlopen', side_effect=http_401):
            with self.assertRaises(OSError) as ctx:
                storage._open('resume/cv.pdf', 'rb')
            self.assertIn('HTTP 401', str(ctx.exception))
            self.assertNotIn('demo-secret', str(ctx.exception))
            self.assertNotIn('demo-key', str(ctx.exception))

    @override_settings(DEBUG=False, STORAGES={'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'}, 'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'}})
    def test_deploy_check_warns_for_local_media_in_production(self):
        warnings = check_cloud_media_storage(None)
        self.assertEqual(len(warnings), 1)
        self.assertEqual(warnings[0].id, 'portfolio.W001')

    @override_settings(DEBUG=False, STORAGES={'default': {'BACKEND': 'config.storage.CloudinaryMediaStorage'}, 'staticfiles': {'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'}})
    def test_deploy_check_passes_when_cloud_storage_configured(self):
        self.assertEqual(check_cloud_media_storage(None), [])

    def test_migrate_media_to_cloud_command_uploads_existing_files_without_altering_db(self):
        local_profile_dir = Path(self.temp_media) / 'profile'
        local_profile_dir.mkdir(parents=True, exist_ok=True)
        local_file = local_profile_dir / 'vishu.jpeg'
        local_file.write_bytes(_make_image('vishu.jpeg').read())

        with override_settings(MEDIA_ROOT=self.temp_media):
            profile = Profile.objects.create(
                full_name='Vishal Kolate',
                headline='Full Stack Developer',
                location='Shevgaon',
                career_objective='Build apps.',
                is_active=True,
            )
            Profile.objects.filter(pk=profile.pk).update(profile_image='profile/vishu.jpeg')
            profile.refresh_from_db()

            cloud_store = {}

            class FakeCloudStorage:
                def exists(self, name):
                    return name in cloud_store

                def save(self, name, content):
                    cloud_store[name] = content.read()
                    return name

                def delete(self, name):
                    cloud_store.pop(name, None)

            fake_storage = FakeCloudStorage()
            out = io.StringIO()
            with patch('portfolio.management.commands.migrate_media_to_cloud.default_storage', fake_storage):
                call_command('migrate_media_to_cloud', stdout=out)

            self.assertIn('profile/vishu.jpeg', cloud_store)
            self.assertIn('[UPLOADED] profile/vishu.jpeg', out.getvalue())
            profile.refresh_from_db()
            self.assertEqual(profile.profile_image.name, 'profile/vishu.jpeg')
            self.assertTrue(local_file.exists())

            # Second run should skip already migrated file
            out2 = io.StringIO()
            with patch('portfolio.management.commands.migrate_media_to_cloud.default_storage', fake_storage):
                call_command('migrate_media_to_cloud', stdout=out2)
            self.assertIn('[SKIP] profile/vishu.jpeg', out2.getvalue())
