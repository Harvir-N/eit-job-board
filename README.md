# EIT job board

A small website that lists engineer-in-training (EIT) and new-grad engineering postings in Alberta and lets you track your applications. It checks for new postings by itself once a day.

- `index.html` is the website.
- `jobs.json` is the list of postings the website shows.
- `update_jobs.py` searches Adzuna for new postings and adds them to `jobs.json`.
- `update.yml` tells GitHub to run that search every day.

## One-time setup (about 15 minutes)

Menu names on GitHub and Adzuna can change slightly over time. If a button is named a little differently, pick the closest match.

### 1. Get a free Adzuna key
1. Go to https://developer.adzuna.com and sign up.
2. Create an application (any name).
3. Copy the two values it gives you: the **App ID** and the **App Key**.

### 2. Create the GitHub repository
1. Sign up at https://github.com if you don't have an account.
2. Click **New repository**. Name it `eit-job-board`, choose **Public**, and click **Create repository**.

### 3. Upload the files
1. On the new repository's page, click **uploading an existing file**.
2. Drag in `index.html`, `jobs.json`, `update_jobs.py` and `README.md`.
3. Click **Commit changes**.

### 4. Add the daily schedule
1. Click **Add file**, then **Create new file**.
2. In the file name box type exactly: `.github/workflows/update.yml`
3. Open `update.yml` from this folder in Notepad or TextEdit, copy everything, and paste it into the big box.
4. Click **Commit changes**.

### 5. Add your Adzuna key
1. Go to **Settings**, then **Secrets and variables**, then **Actions**.
2. Click **New repository secret**. Name: `ADZUNA_APP_ID`. Value: your App ID. Save.
3. Click **New repository secret** again. Name: `ADZUNA_APP_KEY`. Value: your App Key. Save.

### 6. Turn on the website
1. Go to **Settings**, then **Pages**.
2. Under Source choose **Deploy from a branch**. Choose branch **main** and folder **/ (root)**. Click **Save**.
3. After a minute or two your site is at `https://YOUR-USERNAME.github.io/eit-job-board/`. Bookmark it.

### 7. Run the first update
1. Go to the **Actions** tab. If it asks you to enable workflows, say yes.
2. Click **Update job board**, then **Run workflow**.
3. Wait for the green check mark, then reload your site. New postings are marked **New**.

From now on it runs by itself every morning.

## Good to know

- **Your statuses and notes** are saved in your browser on the device you use. Use **Download a backup** on the site to keep a copy or move them to another device.
- **The repository is public**, so anyone with the link can see the list of postings. They cannot see your statuses or notes.
- **Postings can be out of date.** Always open the posting to confirm it is still accepting applications.
- **A posting is marked Closed** 45 days after the search last saw it, or after its closing date.

## Changing what it searches for

Open `update_jobs.py` on GitHub, click the pencil icon, and edit the settings near the top:

- `SEARCHES` is the list of search phrases. Each one uses one of your daily Adzuna requests.
- `WHERE` is the region (`"Alberta"`). Change it to another province or a city.
- `SKIP` lists words that exclude a posting when they appear in its title (for example `electrical` and `senior`).

## If something goes wrong

- **Red X in the Actions tab:** click the run to read the message. "Missing ADZUNA_APP_ID or ADZUNA_APP_KEY" means a secret name is misspelled or empty (step 5).
- **The site shows "could not be loaded":** check that `jobs.json` is in the repository next to `index.html`.
- **The schedule stopped:** GitHub can pause schedules on repositories with no activity for 60 days. The daily update normally counts as activity. If it does pause, open the Actions tab and click **Enable workflow**.
- **Runs start late:** GitHub's free scheduler can start a run later than the set time. The update still happens.
