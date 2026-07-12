#!/usr/bin/env python3
"""
NCD & Cardiometabolic Health (India) — Grant Watch Agent
=========================================================

What this does
--------------
Calls the Claude API (with the web_search tool switched on) once per
funding source below, asks it to find current/open grant calls relevant
to NCD or cardiometabolic health research in India, and asks for the
answer back as strict JSON. It then merges everything into one file:

    grants_data.json

which the dashboard (ncd_grants_dashboard.html) can read to refresh
itself with the latest calls, statuses, and deadlines.

Setup
-----
1. pip install anthropic --break-system-packages
2. export ANTHROPIC_API_KEY="sk-ant-..."
3. python ncd_grant_agent.py

Running it on a schedule
-------------------------
- Simplest: a weekly cron job / GitHub Actions workflow that runs this
  script and commits the refreshed grants_data.json.
- The dashboard HTML currently has the data hardcoded in a <script>
  block for portability; swap that block for a `fetch('grants_data.json')`
  call if you want the dashboard to load this file directly instead.
"""

import json
import os
import re
from datetime import date

from anthropic import Anthropic

# ---------------------------------------------------------------------
# 1. Sources to check. Add/remove funders here as your list evolves.
# ---------------------------------------------------------------------
SOURCES = [
    {
        "name": "ICMR (Indian Council of Medical Research)",
        "category": "india-gov",
        "seed_url": "https://www.icmr.gov.in/call-for-proposals",
    },
    {
        "name": "DBT (Department of Biotechnology, India)",
        "category": "india-gov",
        "seed_url": "https://dbtindia.gov.in/",
    },
    {
        "name": "DBT/Wellcome Trust India Alliance",
        "category": "india-gov",
        "seed_url": "https://www.indiaalliance.org/",
    },
    {
        "name": "GACD (Global Alliance for Chronic Diseases)",
        "category": "intl-partner",
        "seed_url": "https://www.gacd.org/funding/current-funding-calls",
    },
    {
        "name": "Novo Nordisk Foundation",
        "category": "intl-foundation",
        "seed_url": "https://novonordiskfonden.dk/en/",
    },
    {
        "name": "India Health Fund",
        "category": "intl-foundation",
        "seed_url": "https://www.indiahealthfund.org/",
    },
    {
        "name": "Wellcome Trust (global calls)",
        "category": "intl-foundation",
        "seed_url": "https://wellcome.org/grant-funding",
    },
    {
        "name": "NIH Fogarty International Center",
        "category": "intl-foundation",
        "seed_url": "https://www.fic.nih.gov/Grants/Search/Pages/default.aspx",
    },
    {
        "name": "SERB (Science and Engineering Research Board, DST, India)",
        "category": "india-gov",
        "seed_url": "https://serb.gov.in/",
    },
    {
        "name": "Horizon Europe — Cluster 1 Health (third-country/India-eligible topics)",
        "category": "intl-partner",
        "seed_url": "https://research-and-innovation.ec.europa.eu/funding/funding-opportunities/funding-programmes-and-open-calls/horizon-europe/cluster-1-health_en",
    },
]

MODEL = "claude-sonnet-4-6"

PROMPT_TEMPLATE = """You are a grant-intelligence researcher. Use web search to find CURRENT,
open (or soon-opening) research grant / fellowship calls from "{funder}" that are relevant to:
  - Non-communicable diseases (NCDs), and/or
  - Cardiometabolic health (cardiovascular disease, diabetes, obesity, metabolic syndrome)
  - AND that are eligible for researchers/institutions based in India (or explicitly include
    India as an eligible country / geography, even if the lead applicant is elsewhere).

Start from this page if useful: {seed_url}

Return ONLY a JSON array (no prose, no markdown fences) of objects with this exact shape:
[
  {{
    "title": "short call name",
    "funder": "{funder}",
    "desc": "1-2 sentence plain-English summary of scope and relevance to NCD/cardiometabolic + India",
    "amount": "funding amount/range as stated, or 'Not specified'",
    "deadline": "YYYY-MM-DD or null if rolling/unspecified",
    "deadline_label": "human-readable deadline text as shown on the source",
    "tags": ["2-4 short tags"],
    "link": "URL to the source page"
  }}
]

If you find nothing relevant after searching, return an empty array: []
Do not invent deadlines or amounts — use null / "Not specified" if the source doesn't state them.
"""


def fetch_grants_for_source(client, source):
    prompt = PROMPT_TEMPLATE.format(funder=source["name"], seed_url=source["seed_url"])
    response = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        tools=[{"type": "web_search_20250305", "name": "web_search"}],
        messages=[{"role": "user", "content": prompt}],
    )

    # Concatenate all text blocks (search tool calls appear as separate block types)
    text_out = "".join(
        block.text for block in response.content if getattr(block, "type", None) == "text"
    )

    # Strip any accidental code fences before parsing
    cleaned = re.sub(r"^```(json)?|```$", "", text_out.strip(), flags=re.MULTILINE).strip()

    try:
        items = json.loads(cleaned)
    except json.JSONDecodeError:
        print(f"  [warn] Could not parse JSON for {source['name']}, skipping.")
        return []

    for item in items:
        item["category"] = source["category"]
    return items


def main():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        raise SystemExit("Set ANTHROPIC_API_KEY before running this script.")

    client = Anthropic(api_key=api_key)

    all_grants = []
    for source in SOURCES:
        print(f"Checking {source['name']} ...")
        try:
            grants = fetch_grants_for_source(client, source)
            print(f"  -> {len(grants)} relevant call(s) found")
            all_grants.extend(grants)
        except Exception as e:
            print(f"  [error] {source['name']}: {e}")

    output = {
        "generated_on": date.today().isoformat(),
        "grants": all_grants,
    }

    with open("grants_data.json", "w") as f:
        json.dump(output, f, indent=2)

    print(f"\nDone. {len(all_grants)} total calls written to grants_data.json")


if __name__ == "__main__":
    main()
