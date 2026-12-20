# Putting the Abyss website online

The site is `site/` (static pages) plus `server.py`, a tiny Python program (no installs needed) that
serves the pages, counts visits and downloads, and sends the download file.

## 1. Try it on your PC
    python server.py
Open http://localhost:8080 - visit counter goes up once per visitor per 30 minutes, download counter once per
visitor per 10 minutes. Totals are kept in `data/stats.json`.

## 2. Put it on the internet (pick one)
**Render.com / Railway / Fly.io (easiest, free tiers exist):** upload this folder to a GitHub repo, create a
"Web Service", start command `python server.py`. Set environment variables `SITE_URL=https://your-domain` and
`TRUST_PROXY=1`. Attach a **persistent disk** mounted at `data/` so counters survive redeploys.

**Your own VPS (DigitalOcean, Hetzner...):** copy the folder, run `SITE_URL=https://abyss.example.com TRUST_PROXY=1 python3 server.py --port 8080`
under systemd, and put nginx or Caddy in front for HTTPS (Caddy: `abyss.example.com { reverse_proxy localhost:8080 }`).

GitHub Pages / Netlify only serve static files, so the counters and download count would not work there.

## 3. Get found on Google
1. Buy a domain (Namecheap, Cloudflare...) and point it at your host. Use HTTPS.
2. Make sure `SITE_URL` is set - it fills in the canonical URL, sitemap and social-preview tags automatically.
3. Go to https://search.google.com/search-console, add your domain, then submit `https://your-domain/sitemap.xml`.
4. Indexing takes days to weeks. Ranking improves with links: post on Reddit (r/desktops, r/Python, r/Windows11),
   Product Hunt, Hacker News "Show HN", and your GitHub repo.
5. Optional: add a real screenshot or short video of the creature - it is the best thing for sharing.

## 4. Updating the download
Replace `downloads/Abyss-1.0.0-windows.zip` (keep the name or edit `FILE` in server.py). Update the SHA-256 shown
on the page: `certutil -hashfile Abyss-1.0.0-windows.zip SHA256` (Windows) or `sha256sum` (Linux).

## Honest notes
* Counters are totals only; visitor IPs are hashed with a random salt kept in memory and never written to disk.
* The page loads no external scripts, fonts or trackers, so it needs no cookie banner for its own functions.
* Anyone can inflate counters by using many IPs; this is fine for a public "popularity" number but not for accounting.
* Abyss 1.0.0 is labelled as an early release on the page because its Windows-specific features have not been verified on real machines yet. Update that FAQ answer once you've tested.
