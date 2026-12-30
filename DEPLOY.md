# Put LeadFlow online for free

You need the code on the `main` branch of GitHub.

1. **Neon** ([neon.com](https://neon.com)): create a project in the Singapore region, press **Connect**
   and copy the connection string. It contains a password, so never put it on GitHub.
2. **Gemini** ([aistudio.google.com](https://aistudio.google.com)): create an API key.
3. **Render** ([render.com](https://render.com)): choose **New**, then **Blueprint**, and connect this repository.
4. Fill in the values it asks for:

   | Name | Value |
   | --- | --- |
   | `DATABASE_URL` | The Neon connection string |
   | `GEMINI_API_KEY` | The Gemini key |
   | `DJANGO_SUPERUSER_EMAIL` | Your email, for `/admin/` |
   | `DJANGO_SUPERUSER_PASSWORD` | A strong password you use nowhere else |

5. Open the `onrender.com` link when it is ready. Press **Try the demo**, then open `/admin/`.

## Reminders

The free server has no background worker, so GitHub Actions starts the reminders every hour.
On GitHub, open **Settings**, **Secrets and variables**, **Actions**, and add:

- `DATABASE_URL`: the Neon connection string
- `SECRET_KEY`: any long random text

## Good to know

- The free site sleeps when nobody uses it, so the first visit is slow. Open it before an interview.
- Without email settings, an approved reply is saved but not sent. Staff can open it in their own email app.
- To send real email, add `EMAIL_HOST`, `EMAIL_USER`, `EMAIL_PASSWORD` and `DEFAULT_FROM_EMAIL`. Render's
  free plan may block email ports, so check that first.
