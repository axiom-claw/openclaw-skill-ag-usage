#!/usr/bin/env python3
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

PROVIDER_DEFAULT = "google-antigravity"

def run_cmd_json(cmd: List[str]) -> Optional[Any]:
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False)
        stdout = (p.stdout or "").strip()
        start = stdout.find('{')
        end = stdout.rfind('}')
        if start == -1 or end == -1: return None
        return json.loads(stdout[start:end+1])
    except Exception:
        return None

def get_profiles(provider: str) -> List[str]:
    data = run_cmd_json(["openclaw", "models", "status", "--json"])
    if not data: return []
    
    profiles = []
    auth = data.get("auth", {})
    p_list = auth.get("providers", [])
    for p_entry in p_list:
        if p_entry.get("provider") == provider:
            for label in p_entry.get("profiles", {}).get("labels", []):
                if "=" in label:
                    pid = label.split("=")[0]
                    if pid.startswith(provider + ":"):
                        profiles.append(pid)
    
    # Also check oauth profiles list
    oauth = auth.get("oauth", {})
    for p in oauth.get("profiles", []):
        pid = p.get("profileId")
        if pid and pid.startswith(provider + ":"):
            profiles.append(pid)
            
    return sorted(list(set(profiles)))

def get_usage_snapshot() -> Dict[str, Any]:
    data = run_cmd_json(["openclaw", "status", "--usage", "--json"])
    if not data: return {}
    
    usage_map = {}
    for p in data.get("usage", {}).get("providers", []):
        if p.get("provider") == PROVIDER_DEFAULT:
            for window in p.get("windows", []):
                usage_map[window["label"]] = window
    return usage_map

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", default="gemini-3-flash", help="Models to highlight (comma-separated)")
    ap.add_argument("--probe", action="store_true", help="Run live probes per profile")
    args = ap.parse_args()

    target_models = [m.strip() for m in args.models.split(",")]
    profiles = get_profiles(PROVIDER_DEFAULT)

    if not profiles:
        print(f"No profiles found for {PROVIDER_DEFAULT}.")
        return

    results = []

    if args.probe:
        print(f"Probing {len(profiles)} profiles... (est. {len(profiles)*10}s)", file=sys.stderr)
        for pid in profiles:
            # Step 1: Force a live probe for this specific profile
            subprocess.run([
                "openclaw", "models", "status", "--probe", 
                "--probe-profile", pid, 
                "--probe-max-tokens", "1",
                "--probe-timeout", "10000"
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            
            # Step 2: Capture the global usage snapshot which now contains this profile's data
            snap = get_usage_snapshot()
            
            usage_lines = []
            for m in target_models:
                if m in snap:
                    w = snap[m]
                    usage_lines.append(f"{m}: {100 - w['usedPercent']}% left")
            
            results.append({
                "profile": pid,
                "usage": "<br>".join(usage_lines) if usage_lines else "_(no data surfaced)_",
                "notes": ""
            })
    else:
        for pid in profiles:
            results.append({
                "profile": pid,
                "usage": "_(use --probe)_",
                "notes": "run with --probe for live data"
            })

    # Print Markdown table
    now = datetime.now().strftime("%Y-%m-%d %H:%M UTC")
    print(f"### Antigravity Usage by Profile ({PROVIDER_DEFAULT})")
    print(f"_Generated: {now}_")
    print("| Profile | Usage (Highlights) | Notes |")
    print("|---|---|---|")
    for r in results:
        print(f"| `{r['profile']}` | {r['usage']} | {r['notes']} |")
    
    print("\nTip: `--models` controls what’s highlighted. Default is `gemini-3-flash`.")
    print("Tip: add `--probe` to force a live check for every account (this is slow).")

if __name__ == "__main__":
    main()
