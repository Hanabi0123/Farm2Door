# Deploy Farm2Door to Render

1. Push the project to a new GitHub repository.
2. In Render, choose **New + → Blueprint** and connect the repository.
3. Render reads `render.yaml` and provisions the web service and PostgreSQL database.
4. Wait for the service to become **Live**.
5. Create the first administrator locally against the production database using a temporary `DATABASE_URL` set to the database's External URL, or use an available Render Shell on a paid plan:
   - PowerShell: `$env:DATABASE_URL="YOUR_EXTERNAL_DATABASE_URL"`
   - `python manage.py createsuperuser`
   - Never commit or share the database URL.
6. Open `https://YOUR-SERVICE.onrender.com/django-admin/`.

Build command: `bash build.sh`
Start command: `gunicorn config.wsgi:application`

Important: the blueprint uses Render's free database plan where available. Free database expiry and limits may change; verify current pricing/retention. Uploaded media is not persistent on the default filesystem. Configure a persistent disk or object storage before relying on user-uploaded product photos.
