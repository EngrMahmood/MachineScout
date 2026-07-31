# MachineScout

Automates the daily "search used-machinery sites for a specific machine" chore:
you define which websites to scrape and what criteria count as a match, it
scrapes on a schedule, remembers what it's already shown you, and only emails
you about genuinely new listings.

## Running it

```
D:\Development\MachineScout\venv\Scripts\python.exe manage.py runserver
```

Then open http://localhost:8000/. An admin user was created for you:
username `admin`, password `admin12345` — change this in production
(`/admin/` has Django's built-in admin if you ever need to edit data directly).

## Setting up email alerts

By default, with no email configured, MachineScout prints the alert email to
the console instead of sending it (so it never crashes a scrape run). To send
real emails, set two environment variables before starting the server:

```
setx MACHINESCOUT_EMAIL_USER "your.gmail@gmail.com"
setx MACHINESCOUT_EMAIL_PASSWORD "your-16-char-app-password"
```

The password must be a Gmail **App Password** (Google Account → Security →
2-Step Verification → App passwords), not your normal Gmail password.

## Adding a website to scrape

1. Go to **Websites → Add website**.
2. Fill in a search URL template with `{query}` where keywords should go,
   e.g. `https://example.com/search?q={query}`.
3. Use your browser's "Inspect Element" on that site's search results page to
   find a CSS selector matching one result card (`item_selector`), then the
   selectors for title/price/link/image/location *relative to that card*.
4. Save, then use **test** from the website list to fetch the page and see
   exactly what gets extracted before relying on it in a saved search.

## Bot protection (e.g. Machinio) — resolved

Machinio initially returned `403 Access Denied` (Akamai bot protection) to a
plain `requests` call — the block happens at the TLS handshake level, before
headers even matter, so no amount of header-tweaking with `requests` fixes it.
The fix: `scout/scraping.py` uses `curl_cffi` instead of `requests`, which
impersonates a real Chrome TLS fingerprint (`impersonate="chrome"`). That
alone was enough to get past Machinio's protection — no Playwright or paid
scraping API needed.

Separately, Machinio's `/listings?q=...` URL turned out to be a dead
client-side-only route that never renders results server-side. The working,
server-rendered search URL is `/listings?search=...` (param name `search`,
found by inspecting the actual `<form>` on machinio.com) — that's what's
configured in the app's Machinio `Website` entry, along with the real
`.anvil-listing-card` CSS selectors used by their current listing cards.

If you add another site later that still returns 403 even through
`curl_cffi`, that's a sign it needs a full headless browser (Playwright) or a
paid scraping API (ScraperAPI, Bright Data) — worth trying `curl_cffi` first
since it's free and was sufficient for Machinio.

Verified end-to-end against **live Machinio data**: a "Picanol Loom 340cm
Dobby" saved search returned 6 real matches on first run, 0 on a second run
(dedup working), with a correctly formatted email digest.

## Saved searches

Each saved search has: keywords (all must appear in a listing title),
optional exclude-keywords, optional price range, which website(s) to scrape,
how often to run (1h/6h/12h/24h/weekly), and the email to notify. It runs
automatically in the background at its configured interval as long as the
server is running (via APScheduler) — no external Task Scheduler/cron needed.
Use "run now" on the Saved Searches page to trigger an immediate run.
