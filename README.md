# BAM Studio – Build. Art. Motion

Flask CMS website + admin + client portal. Ready for **GitHub → Render**.

## Local

```bash
pip install -r requirements.txt
python app.py
```

- Site: http://127.0.0.1:5000  
- Admin: http://127.0.0.1:5000/admin (`admin` / `admin123` or `argon` / `argon123`)  
- Portal: http://127.0.0.1:5000/portal  

## Deploy to Render (from GitHub)

1. Push this folder to a GitHub repo.
2. [Render.com](https://render.com) → **New → Web Service** → connect repo.
3. Settings:
   - **Build:** `pip install -r requirements.txt`
   - **Start:** `gunicorn app:app --bind 0.0.0.0:$PORT`
4. Environment variables:

| Key | Value |
|-----|--------|
| `SECRET_KEY` | long random string |
| `PUBLIC_URL` | `https://your-app.onrender.com` |
| `MAIL_USERNAME` | `argonbhujel1@gmail.com` |
| `MAIL_PASSWORD` | Gmail App Password |
| `MAIL_RECEIVER` | `argonbhujel1@gmail.com` |

5. Deploy. After first deploy, set `PUBLIC_URL` to your Render URL so email links work.

### Email magic link
When a visitor submits **Contact** or **Quote**, they get an email with **Open Client Portal** button (one-click login, 7 days).

## Admin: link projects to client
Clients → **Link** → tick projects → Save.

## Notes
- SQLite file is created on server (free Render disk is ephemeral — for production use Postgres later).
- Change default admin passwords after deploy.
