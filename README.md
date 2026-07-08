# PCM Tracker — self-hosted app

## Run locally (SQLite, zero setup)
```
pip install flask sqlalchemy
python app.py
```
Open http://localhost:5000 — anyone on your network/host who opens this URL sees and edits the same live data (polls every 5s).

## Deploy on Vercel (needs a real cloud database — SQLite won't work there)
Vercel's filesystem is read-only, so it can't write a SQLite file. Use a free Postgres database instead (e.g. Neon):

1. Create a free project at neon.tech, copy the connection string it gives you (starts with `postgresql://...`).
2. In your Vercel project → **Settings → Environment Variables** → add:
   - Key: `DATABASE_URL`
   - Value: your Neon connection string
3. Redeploy. **Never commit the connection string itself into the GitHub repo** — always set it as an environment variable, not in code.

To run locally against the same Neon database instead of SQLite:
```
set DATABASE_URL=postgresql://...   (Windows)
export DATABASE_URL=postgresql://... (Mac/Linux)
python app.py
```


## What it does
- **Dashboard**: today's to-do (anything marked "P" for today, any subject) + live completion % (based on how many of the total chapters have at least one ✔).
- **Physics / Chemistry / Maths tabs**: full Jul 2026 – Apr 2027 calendar grid with month labels. Click a cell to cycle empty → P (planned) → ✔ (done) → empty.
- **Resource tabs**: NCERT / Exemplar+PYP+SP / O1 / JM checkboxes per chapter.
- All changes save to the database instantly and every open browser refreshes every 5 seconds — so it's shared/real-time across anyone with the link.
