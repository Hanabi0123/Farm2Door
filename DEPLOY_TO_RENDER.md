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


## Create the first administrator on Render Free (no Shell required)
1. In your Render web service, open **Environment**.
2. Add `ADMIN_USERNAME`, `ADMIN_EMAIL`, and `ADMIN_PASSWORD`. Use a strong unique password.
3. Save changes and trigger a new deploy. The build script creates the administrator in the configured database if that username does not already exist.
4. After a successful deploy, remove `ADMIN_PASSWORD` from Environment (you may remove the other two variables too). The account remains in the database.
5. Sign in at `/login/`. If the username already existed before this deployment, the script will not change its password; choose a new unused username or use the account's existing password.
