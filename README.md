# NCD & Cardiometabolic Grant Watch — India

Automated tracker for research grant/fellowship calls relevant to
non-communicable disease and cardiometabolic health research in India.

## What's in here
- `ncd_grants_dashboard.html` — the dashboard. Open it directly, or host it (see below).
- `ncd_grant_agent.py` — the agent. Calls the Claude API (with web search on) against a
  list of funders and writes `grants_data.json`.
- `.github/workflows/refresh-grants.yml` — runs the agent every Monday automatically,
  commits the refreshed data, and republishes the dashboard to GitHub Pages.

## One-time setup (10 minutes)
1. Create a new GitHub repo and push these files (keep the folder structure —
   the workflow file must stay at `.github/workflows/refresh-grants.yml`).
2. In the repo: **Settings → Secrets and variables → Actions → New repository secret**
   - Name: `ANTHROPIC_API_KEY`
   - Value: your Anthropic API key
3. In the repo: **Settings → Pages → Source → GitHub Actions**
4. In the repo: **Actions tab → Refresh NCD/Cardiometabolic Grant Data (India) → Run workflow**
   (this does the first run manually; after that it runs itself every Monday)
5. Your live dashboard will be at `https://<your-username>.github.io/<repo-name>/`

## Editing the funder list
Open `ncd_grant_agent.py` and edit the `SOURCES` list near the top — add or remove
funders, or change the `seed_url` if a funder reorganizes their site.

## Running it locally instead (no GitHub needed)
    pip install anthropic --break-system-packages
    export ANTHROPIC_API_KEY="sk-ant-..."
    python ncd_grant_agent.py
Then open `ncd_grants_dashboard.html` — it will auto-load `grants_data.json`
if the two files sit in the same folder.
