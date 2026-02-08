---
name: ag-usage
description: Show Antigravity (google-antigravity) quota/usage per OAuth profile, highlighting gemini-3-flash.
user-invocable: true
metadata: {"openclaw":{"emoji":"📊","requires":{"bins":["openclaw"],"anyBins":["python3","python"]}}}
---

When the user runs `/ag-usage`, run the local script to print provider usage per configured google-antigravity OAuth profile.

The script implements a special "two-step" probe for your setup:
1. It iterates through all 13 Antigravity profiles.
2. For each, it forces a live probe (`models status --probe-profile`) to update the gateway's usage cache for that account.
3. It then captures the usage headers (`status --usage`) and maps them to the profile.

**Commands:**
- `/ag-usage` — Quick list of profiles.
- `/ag-usage --probe` — Full live probe of all accounts (takes ~2 minutes).
- `/ag-usage --models <model1>,<model2>` — Highlight specific models.

Exec tool invocation:
- `python3 "{baseDir}/ag_usage.py"`
