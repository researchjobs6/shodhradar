# ShodhRadar: step-by-step setup guide (no coding needed)

**ShodhRadar** ("Shodh" = research) is your own website listing JRF, SRF, project, RA, postdoc and PhD-admission vacancies from official Indian institute websites, plus **international** postdoc/PhD positions and a **fellowships** section (N-PDF, DBT-RA, CSIR-RA, JSPS, MSCA, EMBO, Humboldt and more). Visitors switch between **India / International / Fellowships** tabs, and the Subject filter works in all three. A free robot on GitHub visits every institute page **twice a day** (6:10 am and 4:10 pm IST), adds new vacancies, removes old ones, and can post new ones to your Telegram channel automatically.

Total cost to start: **₹0**. A custom domain (optional but needed for AdSense) costs a few hundred rupees a year.

---

## Part A: Put the website online (about 20 minutes)

### 1. Create a GitHub account
1. Go to **github.com** and click **Sign up**.
2. Use your email, choose a username (e.g. `ankurdas-research`), and verify your email.
3. Your free site address will be `https://YOUR-USERNAME.github.io/shodhradar`.

### 2. Create the repository (the folder that holds the site)
1. Click **+** (top right), then **New repository**.
2. Repository name: `shodhradar`
3. Choose **Public** (free hosting needs it).
4. Click **Create repository**.

### 3. Upload the files
1. Unzip `shodhradar.zip` on your computer.
2. On the new repository page, click **uploading an existing file**.
3. Open the unzipped `shodhradar` folder, select **everything inside it** (index.html, assets, data, scraper, .github, etc.) and drag it onto the GitHub page.
4. Click **Commit changes**.

> ⚠️ **Check the `.github` folder got uploaded.** It holds the daily robot. On a Mac it's hidden: press **Cmd + Shift + .** in Finder to see it. If it's missing after upload:
> click **Add file → Create new file**, type the name `.github/workflows/update.yml`, paste in the contents of that file from the zip, and click **Commit changes**.

### 4. Turn on the website
1. In the repository, go to **Settings → Pages**.
2. Under **Build and deployment → Source**, choose **Deploy from a branch**.
3. Branch: **main**, folder: **/ (root)**. Click **Save**.
4. Wait 1–2 minutes. Your site is live at `https://YOUR-USERNAME.github.io/shodhradar`.

### 5. Allow the robot to save updates
1. **Settings → Actions → General**.
2. Scroll to **Workflow permissions** and select **Read and write permissions**. Click **Save**.

### 6. Tell the robot your site address
1. **Settings → Secrets and variables → Actions → Variables tab → New repository variable**.
2. Name: `SITE_URL`  Value: `https://YOUR-USERNAME.github.io/shodhradar` (or your own domain later).

### 7. Run the robot for the first time
1. Open the **Actions** tab. If asked, click **I understand my workflows, go ahead and enable them**.
2. Click **Daily vacancy update** → **Run workflow** → **Run workflow**.
3. After 2–4 minutes it shows a green tick ✅. Refresh your website: the vacancies appear.
4. From now on it runs by itself every day.

### 8. Personalise
Open `assets/config.js` on GitHub (click it, then the ✏️ pencil), fill in your email, Telegram link etc., and click **Commit changes**. That's the only file you need to edit.

---

## Part B: Check and grow the list of institutes

- After each run, open `data/status.json`. Every institute shows `"ok": true` with how many links it found, or an error.
- If one shows an error or `"found": 0` for several days, its recruitment page has moved or loads by JavaScript. Find the institute's current **"Careers / Project positions / Recruitment"** page and replace the URL in `scraper/sources.json`, or set `"enabled": false`.
- **To add an institute**, copy one line in `scraper/sources.json` and change it, e.g.
  ```json
  {"name": "NIT Silchar", "type": "NIT / IIIT", "state": "Assam", "city": "Silchar", "subject": "Engineering", "url": "https://PASTE-THE-RECRUITMENT-PAGE-URL"},
  ```
  Use the page that lists the vacancies (the table of notices), not the home page. Keep the commas correct: every line ends with `,` except the last one.
- Aim to add 5–10 institutes a week (NITs, IIITs, state universities, AIIMS, other CSIR labs). More institutes means more visitors.

The starting list has 31 Indian institute sources plus 4 Indian fellowship portals (CSIR-HRDG, DBT-RA, ANRF, India Science & Technology portal). Some aggregate many institutes: the ICMR page covers all ICMR institutes and the DBT page covers DBT/BRIC institutes.

---

## Part B2: International vacancies and fellowships

### Turn on the jobs.ac.uk feeds (5 minutes, do this once)
jobs.ac.uk publishes official RSS feeds for exactly this purpose: showing their listings on other websites. In `scraper/sources.json` there are 10 jobs.ac.uk entries (Biological Sciences, Chemistry, Physics, Environmental Sciences, Engineering, Computer Sciences, Agriculture, Health, Maths, Social Sciences). They're switched off until you add their links:
1. Go to **jobs.ac.uk/feeds** and choose **Jobs by Subject Area**.
2. Open a subject (e.g. Biological Sciences). Next to each subcategory there is an **RSS Feed** link. **Right-click → Copy link address.**
3. In `sources.json`, find the matching entry, replace `PASTE-RSS-LINK-FROM-jobs.ac.uk/feeds` with the copied link, and change `"enabled": false` to `"enabled": true`.
4. You can make several entries for one subject (e.g. Molecular Biology and Plant Sciences as two lines). Copy an entry and change the name and link.

Only research-level posts (postdoc, research fellow/associate, PhD studentship, etc.) are kept. Lecturer, admin and finance jobs are filtered out.

### Other international sources already included
- **University of Bath (Chemistry)**: an official university RSS feed. Many UK universities offer RSS on their jobs pages (look for "RSS"); add them the same way with `"kind": "rss"`.
- **EMBL**, **Max Planck Society job board** and **MSCA-funded PhD/postdoc jobs**, read from their career pages. If `status.json` shows 0 for one of these, its page loads by JavaScript; set it to `"enabled": false`.

To add any international career page or feed, copy an entry and set `"region": "International"` and `"country"`.

> Only use official feeds and pages the site publishes for the public, and don't add commercial job boards that forbid copying in their terms. Keep the short title + link format.

### Keep the Fellowships tab up to date (`data/fellowships.json`)
The robot doesn't change this file. You edit it by hand, which is why the dates are reliable:
- When a call opens (e.g. N-PDF in January), set `"open_date"` and `"last_date"` (format `2027-02-17`). The card then shows a green **Call open** badge and a countdown.
- `"rolling": true` shows **Open all year**.
- Add a fellowship by copying a block and changing the fields. Check the official page first.
- Post each newly opened call on your Telegram channel. Fellowship deadline reminders are a strong reason to subscribe to premium alerts.

---

## Part C: Earn money

### 1. Telegram channel with automatic posting (start here: fastest income driver)
1. In Telegram, create a **public channel**, e.g. `@shodhradar` ("ShodhRadar – JRF & PhD Vacancies").
2. Message **@BotFather** → `/newbot` → give it a name → copy the **token** it gives you.
3. Add your new bot to the channel as an **Administrator** (allow "Post messages").
4. On GitHub: **Settings → Secrets and variables → Actions → Secrets → New repository secret**
   - `TELEGRAM_BOT_TOKEN` = the token
   - `TELEGRAM_CHAT_ID` = `@shodhradar` (your channel's @username)
5. Put the channel link in `assets/config.js` → `telegramUrl`.

Every run now posts each new vacancy (up to 25 per run) to the channel with the official link and your website link. A big channel can later earn through paid promotions from coaching centres.

### 2. Google AdSense
- AdSense generally needs **your own domain** (e.g. `shodhradar.in`), not a `github.io` address. Buy one from any registrar (GoDaddy, Hostinger, Namecheap, BigRock; check it's available).
- Connect it: **Settings → Pages → Custom domain**, type your domain, and follow GitHub's DNS instructions. Tick **Enforce HTTPS**. Update `SITE_URL` (Part A step 6) and the address in `robots.txt`.
- Apply at **adsense.google.com**. The site already has the About, Contact, Privacy policy and Disclaimer pages AdSense expects. Approval can take days to a few weeks, and the site should have some traffic and a few weeks of history first.
- When approved, paste your `ca-pub-…` ID and ad-slot IDs into `assets/config.js`. Ads appear in the grey "Advertisement" boxes automatically.
- Also submit your site and `sitemap.xml` to **Google Search Console** so Google finds it.

### 3. Premium subject alerts (₹49/month suggested)
- Simplest start: make a **Razorpay Payment Page** or **Instamojo** link (both accept UPI), plus a Google Form asking for subjects and states. Put the payment link in `premiumUrl` in `config.js`.
- Each morning, filter the site by each subscriber's subject and state and send the list by email or WhatsApp broadcast. When you have more subscribers, this can be automated.

### 4. Sponsored / featured listings
- PIs, private universities and coaching centres pay to be pinned at the top (prices are on `advertise.html`; change them as you like).
- To feature a vacancy: open `data/jobs.json`, find the listing and change `"sponsored": false` to `"sponsored": true` (or add the line). It stays pinned with a gold "Featured" badge until it expires. Remove it when the paid period ends.

---

## Good to know
- **Always link, never copy.** The site only shows a short title and links to the official notice. Keep it that way; don't re-upload institutes' PDFs.
- **Dates are read automatically** and labelled "~" (approximate). The disclaimer tells users to check the official notice.
- If GitHub emails you that a scheduled workflow was disabled for inactivity, open the **Actions** tab and click **Enable workflow**.
- To change the update times, edit the two `cron:` lines in `.github/workflows/update.yml` (times are in UTC; IST = UTC + 5:30).
- Settings inside `scraper/scrape.py` (top of file): `KEEP_DAYS` (how long listings stay, default 45 days) and `TELEGRAM_MAX_POSTS`.

## What's in the folder
| File | What it does |
|---|---|
| `index.html` | Main vacancy page (search, filters, ads, alerts) |
| `alerts.html`, `advertise.html`, `about.html`, `privacy.html` | Premium plans, sponsor rates, about/contact/disclaimer, privacy policy |
| `assets/config.js` | **Your settings** (links, AdSense, prices) |
| `assets/style.css`, `assets/app.js` | Design and page logic |
| `data/jobs.json` | The vacancy list (the robot updates it) |
| `data/status.json` | Which institute pages worked in the last run |
| `data/fellowships.json` | **Fellowships list (edited by hand)** |
| `scraper/sources.json` | **List of institute pages to check** |
| `scraper/scrape.py` | The robot |
| `.github/workflows/update.yml` | Schedule that runs the robot daily |
| `feed.xml`, `sitemap.xml` | RSS feed and Google sitemap (auto-generated) |
