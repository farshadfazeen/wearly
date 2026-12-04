# Wearly authentication update

Extract into Wearly1, replacing files. Keep your existing `.env` and never share secrets. This patch is based on the supplied release and profile/performance patches; preserve any other custom settings you added locally.

## Local installation (PowerShell)

```powershell
cd "$HOME\Downloads\Wearly1"
& "..\Wearly\.venv\Scripts\Activate.ps1"
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py test apps.clothing --settings=config.test_settings
```

The test settings use a temporary SQLite database, not Neon. Apply migrations to Neon separately before deploying, by setting `$env:DATABASE_URL = Read-Host "Paste your private Neon URL"` and running `python manage.py migrate` again. Verify `python manage.py showmigrations account socialaccount`. Do not run `flush` or delete database files. Local password reset uses the console email backend unless SMTP is explicitly selected.

## Vercel Production variables (required)

- DATABASE_URL: your real private Neon connection string
- DJANGO_SECRET_KEY: stable random value, same for every deployment. Generate with `python -c "import secrets; print(secrets.token_urlsafe(64))"`.
- DJANGO_DEBUG=False
- DJANGO_TRUST_PROXY_SSL=True
- DJANGO_ALLOWED_HOSTS=wearly-v1.vercel.app,wearly-app.vercel.app
- DJANGO_CSRF_TRUSTED_ORIGINS=https://wearly-v1.vercel.app,https://wearly-app.vercel.app
- WEARLY_DEMO_ENABLED=False

The patch enforces production security on Vercel and refuses to use local SQLite or a generated temporary secret. Configure these before redeploying. Rotate any exposed credentials. Use the actual project environment variable UI or `npx vercel@latest link` then `npx vercel@latest env add NAME production` (replace NAME; use env rm/add or dashboard for existing keys). Redeploy after changes.

## Google OAuth

In https://console.cloud.google.com/ configure Google Auth Platform consent/branding, then create a Web application OAuth client. Set authorized JavaScript origin `https://wearly-v1.vercel.app` and redirect URI `https://wearly-v1.vercel.app/accounts/google/login/callback/`. If testing, add test users. Put client ID and secret into Vercel `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. Publish the OAuth consent configuration for public use when eligible. Use the main domain for sign-in.

## GitHub OAuth

In https://github.com/settings/developers create an OAuth App. Homepage `https://wearly-v1.vercel.app/`, authorization callback `https://wearly-v1.vercel.app/accounts/github/login/callback/`. Add `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET` to Vercel. Use the same domain when opening the app. For local social login create separate development credentials with localhost callbacks as permitted by the provider.

## Apple (optional)

Apple normally requires paid developer membership and an associated Sign in with Apple-enabled App ID. For a free portfolio leave it hidden. If eligible, register a Services ID and domain `wearly-v1.vercel.app`, return URL `https://wearly-v1.vercel.app/accounts/apple/login/callback/`, and key. Set `APPLE_CLIENT_ID` (Services ID), `APPLE_TEAM_ID`, `APPLE_KEY_ID`, `APPLE_PRIVATE_KEY` (entire p8 private key, as a secret). Apple provider approval and live tests are not included.

## Real password reset via Gmail SMTP

For a small preview use a dedicated Google account with 2-Step Verification and an app password (if account eligible), not your regular password. https://myaccount.google.com/apppasswords

- DJANGO_EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
- EMAIL_HOST=smtp.gmail.com
- EMAIL_PORT=587
- EMAIL_USE_TLS=True
- EMAIL_HOST_USER=your sender Gmail address
- EMAIL_HOST_PASSWORD=your app password (without spaces)
- DEFAULT_FROM_EMAIL=your sender Gmail address

Set these privately in Vercel. Gmail has send limits and may restrict automated sending. Use a transactional email provider for production scale. Verify actual delivery to your own test account. Reset gives a generic success response to avoid account enumeration; delivery errors are logged by Django. If credentials are absent, the reset page says email recovery is not configured. Social accounts without a usable password should use their provider or manage password from Profile > Settings. Linking an existing email/password account: log into the existing account, open Profile > Settings > Connected sign-in accounts and connect the provider. Automatic linking by matching email is disabled to prevent account takeover.

## Publish

Run tests first; configure production variables and migrate Neon before pushing. Then `git add .`, `git commit -m "Upgrade account authentication and OAuth"`, `git pull --rebase origin main`, `git push origin main`. Verify the latest Vercel deployment. Test register, logout, login, email reset end-to-end on mobile and each configured provider. This update does not prove hosted login works: live OAuth credentials, SMTP delivery, production migrations and browser verification are still required. The existing local registration path does not require email verification; allauth requires it for unverified social signup. Add verified email signup and distributed abuse protection before treating this as production-ready.
