import os
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags

def send_one_test_templateMail(to: str | list[str], subject: str | None = None, template_name: str | None = None, context: dict | None = None):
    try:
        value = render_to_string(template_name, context=context)
        return send_mail(subject=subject, message=strip_tags(value), from_email=os.environ['MAIL_TEST_USERNAME'], recipient_list=to if type(to) == list else [to] if type(to) == str else None, html_message=value, using='test')
    except:
        return 0