"""
Public portfolio contact form with server-side validation and honeypot spam protection.
"""

from django import forms

from portfolio.models import ContactMessage


class ContactForm(forms.ModelForm):
    """Validated contact form saving visitor messages to MySQL."""

    # Honeypot field: real users leave this blank; bots tend to fill it.
    # Use non-autofill attributes so browsers do not populate saved URLs here.
    website = forms.CharField(
        required=False,
        label='Leave blank',
        widget=forms.TextInput(
            attrs={
                'autocomplete': 'new-password',
                'data-lpignore': 'true',
                'data-1p-ignore': 'true',
                'data-bwignore': 'true',
                'tabindex': '-1',
                'aria-hidden': 'true',
                'class': 'hp-field',
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.is_bound:
            for field_name in self.errors:
                if field_name in self.fields:
                    css_class = self.fields[field_name].widget.attrs.get('class', '')
                    if 'is-invalid' not in css_class.split():
                        self.fields[field_name].widget.attrs['class'] = f'{css_class} is-invalid'.strip()

    class Meta:
        model = ContactMessage
        fields = ['name', 'email', 'subject', 'message']
        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': 'form-control portfolio-input',
                    'placeholder': 'Your Full Name',
                    'minlength': '2',
                    'maxlength': '120',
                    'required': True,
                }
            ),
            'email': forms.EmailInput(
                attrs={
                    'class': 'form-control portfolio-input',
                    'placeholder': 'you@example.com',
                    'required': True,
                }
            ),
            'subject': forms.TextInput(
                attrs={
                    'class': 'form-control portfolio-input',
                    'placeholder': 'Project Inquiry / Opportunity',
                    'minlength': '3',
                    'maxlength': '200',
                    'required': True,
                }
            ),
            'message': forms.Textarea(
                attrs={
                    'class': 'form-control portfolio-input',
                    'placeholder': 'Write your message here...',
                    'rows': 5,
                    'minlength': '10',
                    'required': True,
                }
            ),
        }

    def clean_website(self):
        value = self.cleaned_data.get('website', '').strip()
        if value:
            raise forms.ValidationError('Spam submission detected.')
        return value

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 2:
            raise forms.ValidationError('Please enter your full name (at least 2 characters).')
        return name

    def clean_subject(self):
        subject = self.cleaned_data.get('subject', '').strip()
        if len(subject) < 3:
            raise forms.ValidationError('Subject must be at least 3 characters long.')
        return subject

    def clean_message(self):
        message = self.cleaned_data.get('message', '').strip()
        if len(message) < 10:
            raise forms.ValidationError('Please enter a message of at least 10 characters.')
        if message.lower().count('http://') + message.lower().count('https://') > 3:
            raise forms.ValidationError('Too many external links in your message.')
        return message
