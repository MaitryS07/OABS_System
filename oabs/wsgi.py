"""
WSGI config for oabs project.
"""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'oabs.settings')
application = get_wsgi_application()
