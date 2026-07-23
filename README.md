# Kosovo Border Monitor

Live-ish border wait times + road conditions for Kosovo's border crossings,
scraped from the official Ministry of Internal Affairs site
(`mpb.rks-gov.net`) and shown bilingually (Albanian / English).

## How the automation works (no server needed, $0/month)

1. **`scraper.py`** fetches `mpb.rks-gov.net`, parses the two tables
   ("Fluksi në kufi" and "Gjendja e rrugëve"), and writes `data.json`.
2. **`.github/workflows/scrape.yml`** is a GitHub Actions workflow that runs
   `scraper.py` every 20 minutes and commits `data.json` back into the repo
   if it changed. This is the "automatic update" — no server, no cron box
   you have to babysit.
3. **`index.html`** is a static page that `fetch()`es `data.json` and
   renders it. It re-polls every 5 minutes so an open tab stays fresh.

Push this repo to GitHub, turn on **GitHub Pages** (Settings → Pages →
deploy from the `main` branch), and you have a live, self-updating site at
`https://YOUR_USERNAME.github.io/kosovo-border-monitor/` for free.

## Setup steps

```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/kosovo-border-monitor.git
git push -u origin main
```

Then:
1. Repo → Settings → Actions → General → Workflow permissions →
   **Read and write permissions** (so the Action can commit `data.json`).
2. Repo → Settings → Pages → Source: `main` branch, `/ (root)`.
3. Repo → Actions tab → run the "Scrape Kosovo border data" workflow once
   manually to confirm it works, then let the schedule take over.

## Things to double check before relying on this

- **Selectors may need adjusting.** The scraper matches tables by the text
  they contain ("Pikat e kalimit kufitar", "Magjistralja") rather than by
  CSS class, which is more resilient to a redesign — but open the page's
  dev tools once yourself and confirm the row/column counts still line up
  if the site changes.
- **Respect the source.** It's a public-service page meant for citizens to
  read, so scraping it for a free public tool is reasonable, but keep the
  polling interval sane (every 15–20 min matches how often *they* update
  it — hitting it every 30 seconds would just be rude and might get you
  blocked) and keep a real contact email in the `User-Agent` in
  `scraper.py`.
- **The site can go down or change structure.** The scraper is written to
  leave the last good `data.json` in place rather than overwrite it with
  an empty result if parsing fails — worth adding an alert (e.g. a failing
  GitHub Action sends you an email automatically) so you notice if it's
  been stale for days.
- **This isn't official.** Say so in the UI (already in the footer) —
  people should still double check at the border if it really matters
  (medical trip, flight to catch, etc).

## Nice next steps

- Add a small "stale data" banner if `scraped_at_utc` is more than ~2 hours
  old (site down, or Action stopped running).
- Push notifications ("tell me when Vërmicë drops under 15 min") — needs a
  tiny backend or a service like ntfy.sh, since GitHub Pages alone can't
  send notifications.
- Historical chart (worst times of day/week) — you already have a
  timestamped snapshot every 20 minutes, so this is just accumulating
  `data.json` snapshots into a small SQLite file over time instead of only
  keeping the latest one.
