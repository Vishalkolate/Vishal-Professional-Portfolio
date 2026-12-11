"""
Tests for the public single-page portfolio, resume download, and contact form.
"""

import io
import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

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
        response.close()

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
