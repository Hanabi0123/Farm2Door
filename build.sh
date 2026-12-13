#!/usr/bin/env bash
set -o errexit
pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py makemigrations marketplace
python manage.py migrate

# Optional first-deploy administrator creation (works without Render Shell).
# Set ADMIN_USERNAME, ADMIN_EMAIL, and ADMIN_PASSWORD in Render Environment.
if [ -n "$ADMIN_USERNAME" ] && [ -n "$ADMIN_PASSWORD" ]; then
  python manage.py shell -c "from django.contrib.auth import get_user_model; import os; User=get_user_model(); username=os.environ['ADMIN_USERNAME']; email=os.environ.get('ADMIN_EMAIL',''); password=os.environ['ADMIN_PASSWORD']; user,created=User.objects.get_or_create(username=username, defaults={'email': email, 'role': 'admin', 'is_staff': True, 'is_superuser': True}); user.email=email or user.email; user.role='admin'; user.is_staff=True; user.is_superuser=True; user.set_password(password) if created else None; user.save(); print('Deployment administrator ' + ('created' if created else 'already exists') + ': ' + username)"
fi
