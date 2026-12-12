#!/usr/bin/env python3
"""Daily update for the EIT job board.

Asks the Adzuna job search API for new engineer-in-training postings in Alberta
and merges them into jobs.json. Uses only Python's standard library.

Needs two environment variables (set as GitHub repository secrets):
    ADZUNA_APP_ID, ADZUNA_APP_KEY

Test without a key:  python3 update_jobs.py --sample sample_response.json
"""
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# ----------------------------------------------------------------- settings
COUNTRY = "ca"
WHERE = "Alberta"
SEARCHES = [            # each line is one API request per run
    "engineer in training",
    "engineer-in-training",
    "EIT engineer",
    "graduate engineer",
    "junior engineer",
]
RESULTS_PER_SEARCH = 50
MAX_AGE_DAYS = 30       # ignore postings older than this when first seen
# A posting is kept only if its title matches KEEP and does not match SKIP.
KEEP = re.compile(r"\b(e\.?i\.?t\.?|engineer[\s-]*in[\s-]*training|engineering[\s-]*in[\s-]*training|"
                  r"graduate\b.*\bengineer|new\s+grad\b.*\bengineer|junior\b.*\bengineer|entry[\s-]*level\b.*\bengineer)", re.I)
SKIP = re.compile(r"\b(electrical|electronics|instrumentation|software|firmware|data engineer|devops|"
                  r"senior|sr\.?|intermediate|principal|lead|manager|technologist|technician|intern|co-?op)\b", re.I)
HIDE_AFTER_DAYS = 45    # mark a posting closed this long after it was last seen
DROP_AFTER_DAYS = 120   # remove closed postings this long after they were found
JOBS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "jobs.json")
API = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"
# ---------------------------------------------------------------------------

FIELDS = [  # first match wins
    ("Water", r"water|wastewater|stormwater|hydro|drainage"),
    ("Geotechnical", r"geotech|materials testing"),
    ("Process", r"process|chemical|facilities"),
    ("Mechanical", r"mechanical|hvac|piping|pipeline|integrity|rotating|applications engineer"),
    ("Buildings", r"building|enclosure|envelope"),
    ("Civil", r"civil|municipal|structural|transportation|bridge|land development"),
    ("Construction", r"project|construction|coordinator|field engineer|estimat"),
]


def today():
    return dt.date.today()


def parse_day(text):
    try:
        return dt.date.fromisoformat(str(text)[:10])
    except ValueError:
        return None


def norm(text):
    return re.sub(r"[^a-z0-9]+", " ", str(text or "").lower()).strip()


def fetch(what, app_id, app_key):
    params = {"app_id": app_id, "app_key": app_key, "what": what, "where": WHERE,
              "results_per_page": RESULTS_PER_SEARCH, "sort_by": "date", "content-type": "application/json"}
    for attempt in (1, 2):
        url = API.format(country=COUNTRY) + "?" + urllib.parse.urlencode(params)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"Accept": "application/json"}), timeout=30) as r:
                return json.load(r).get("results", [])
        except urllib.error.HTTPError as e:
            if e.code == 400 and "sort_by" in params:      # retry once without sorting
                params.pop("sort_by")
                continue
            print(f"  '{what}': HTTP {e.code} from Adzuna, skipped", file=sys.stderr)
            return None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as e:
            print(f"  '{what}': {e}, skipped", file=sys.stderr)
            return None
    return None


def field_for(title):
    for name, pattern in FIELDS:
        if re.search(pattern, title, re.I):
            return name
    return "General"


def area_for(place):
    p = place.lower()
    return "Calgary" if "calgary" in p else "Edmonton" if "edmonton" in p else "Other"


def to_job(r):
    """Turn one Adzuna result into a job-board entry, or None if it should be skipped."""
    title = re.sub(r"<[^>]+>", "", str(r.get("title") or "")).strip()
    if not title or not KEEP.search(title) or SKIP.search(title):
        return None
    loc = r.get("location") or {}
    areas = [str(a) for a in (loc.get("area") or [])]
    place = str(loc.get("display_name") or "")
    if "alberta" not in " ".join(areas + [place]).lower():
        return None
    created = parse_day(r.get("created"))
    if created and (today() - created).days > MAX_AGE_DAYS:
        return None
    url = str(r.get("redirect_url") or "")
    if url.startswith("http://"):
        url = "https://" + url[len("http://"):]
    if not url.startswith("https://"):
        return None
    job = {
        "id": "adz-" + re.sub(r"[^A-Za-z0-9]", "", str(r.get("id") or "")),
        "company": str((r.get("company") or {}).get("display_name") or "Company not listed").strip(),
        "title": title,
        "city": place.split(",")[0].strip() or "Alberta",
        "area": area_for(place),
        "field": field_for(title),
        "url": url,
        "source": "Adzuna",
        "exp": "New grad" if re.search(r"graduate|new grad|junior|entry", title, re.I) else "EIT",
        "note": "",
        "foundOn": today().isoformat(),
        "lastSeen": today().isoformat(),
        "active": True,
    }
    if created:
        job["posted"] = created.strftime("%b %-d, %Y") if os.name != "nt" else created.strftime("%b %d, %Y")
    lo, hi = r.get("salary_min"), r.get("salary_max")
    if lo and hi and str(r.get("salary_is_predicted")) != "1":
        job["salary"] = f"${int(lo):,} to ${int(hi):,}" if int(lo) != int(hi) else f"${int(lo):,}"
    return job if job["id"] != "adz-" else None


def merge(data, found):
    jobs = data.setdefault("jobs", [])
    by_id = {j.get("id"): j for j in jobs}
    by_key = {(norm(j.get("company")), norm(j.get("title")), norm(j.get("city"))): j for j in jobs}
    added = 0
    for job in found:
        key = (norm(job["company"]), norm(job["title"]), norm(job["city"]))
        old = by_id.get(job["id"]) or by_key.get(key)
        if old:                                   # already listed: note that it is still up
            old["lastSeen"] = today().isoformat()
            if old.get("source") == "Adzuna":
                old["active"] = True
            continue
        jobs.append(job)
        by_id[job["id"]], by_key[key] = job, job
        added += 1
    closed = 0
    for j in jobs:                                # age out postings that stopped showing up
        seen = parse_day(j.get("lastSeen")) or parse_day(j.get("foundOn")) or today()
        ends = parse_day(j.get("closes"))
        if j.get("active", True) and ((today() - seen).days > HIDE_AFTER_DAYS or (ends and ends < today())):
            j["active"] = False
            closed += 1
    keep = [j for j in jobs if j.get("active", True)
            or (today() - (parse_day(j.get("foundOn")) or today())).days <= DROP_AFTER_DAYS]
    dropped = len(jobs) - len(keep)
    data["jobs"] = keep
    return added, closed, dropped


def main():
    with open(JOBS_FILE, encoding="utf-8") as f:
        data = json.load(f)
    results, ok = [], 0
    if "--sample" in sys.argv:                    # offline test with a saved API response
        with open(sys.argv[sys.argv.index("--sample") + 1], encoding="utf-8") as f:
            results, ok = json.load(f).get("results", []), 1
    else:
        app_id, app_key = os.environ.get("ADZUNA_APP_ID", "").strip(), os.environ.get("ADZUNA_APP_KEY", "").strip()
        if not app_id or not app_key:
            sys.exit("Missing ADZUNA_APP_ID or ADZUNA_APP_KEY. Add both as repository secrets (see README).")
        for what in SEARCHES:
            got = fetch(what, app_id, app_key)
            if got is not None:
                ok += 1
                results += got
                print(f"  '{what}': {len(got)} results")
            time.sleep(1.5)
        if ok == 0:
            sys.exit("Every Adzuna request failed. Check the two secrets, then run the workflow again.")
    found, seen_ids = [], set()
    for r in results:
        job = to_job(r)
        if job and job["id"] not in seen_ids:
            seen_ids.add(job["id"])
            found.append(job)
    added, closed, dropped = merge(data, found)
    data["lastChecked"] = today().isoformat()
    data["lastResult"] = f"{added} new, {closed} marked closed"
    with open(JOBS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"{len(results)} results read, {len(found)} matched, {added} added, {closed} marked closed, "
          f"{dropped} removed. {len(data['jobs'])} postings on the board.")


if __name__ == "__main__":
    main()
