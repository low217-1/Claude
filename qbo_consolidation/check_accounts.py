#!/usr/bin/env python3
"""
Find QuickBooks Online accounts that are candidates for consolidation.

Two ways to run it:

1. Live API (default) - reads credentials from environment variables / a
   local .env file (see .env.example). Never paste secrets into chat -
   set them as real environment variables or in your own untracked .env.

     python check_accounts.py

2. Offline, from an exported Chart of Accounts CSV (Settings > Chart of
   Accounts > Export to Excel/CSV in QBO):

     python check_accounts.py --csv chart_of_accounts.csv

A "consolidation candidate" is flagged three ways:
  - exact duplicate names (case/whitespace-insensitive)
  - near-duplicate names (fuzzy match) within the same Account Type + Detail Type
  - accounts sharing the same Account Type + Detail Type that are inactive
    and/or carry a zero balance, which are usually safe to fold into a
    sibling account of the same type
"""
import argparse
import csv
import difflib
import os
import re
import sys
from collections import defaultdict

import requests
from dotenv import load_dotenv

FUZZY_THRESHOLD = 0.85


def normalize(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", name.lower()).strip()


def get_access_token(client_id, client_secret, refresh_token):
    resp = requests.post(
        "https://oauth.platform.intuit.com/oauth2/v1/tokens/bearer",
        auth=(client_id, client_secret),
        headers={"Accept": "application/json"},
        data={"grant_type": "refresh_token", "refresh_token": refresh_token},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def fetch_accounts_live():
    load_dotenv()
    client_id = os.environ.get("QBO_CLIENT_ID")
    client_secret = os.environ.get("QBO_CLIENT_SECRET")
    refresh_token = os.environ.get("QBO_REFRESH_TOKEN")
    realm_id = os.environ.get("QBO_REALM_ID")
    environment = os.environ.get("QBO_ENVIRONMENT", "production")

    missing = [
        name
        for name, val in [
            ("QBO_CLIENT_ID", client_id),
            ("QBO_CLIENT_SECRET", client_secret),
            ("QBO_REFRESH_TOKEN", refresh_token),
            ("QBO_REALM_ID", realm_id),
        ]
        if not val
    ]
    if missing:
        sys.exit(
            "Missing required environment variables: "
            + ", ".join(missing)
            + "\nCopy .env.example to .env, fill in your values, and re-run."
            "\n(Or use --csv to analyze an exported Chart of Accounts instead.)"
        )

    access_token = get_access_token(client_id, client_secret, refresh_token)

    base = (
        "https://sandbox-quickbooks.api.intuit.com"
        if environment == "sandbox"
        else "https://quickbooks.api.intuit.com"
    )

    accounts = []
    start_position = 1
    page_size = 200
    while True:
        query = f"SELECT * FROM Account ORDERBY Name STARTPOSITION {start_position} MAXRESULTS {page_size}"
        resp = requests.get(
            f"{base}/v3/company/{realm_id}/query",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Accept": "application/json",
            },
            params={"query": query},
            timeout=30,
        )
        resp.raise_for_status()
        batch = resp.json().get("QueryResponse", {}).get("Account", [])
        accounts.extend(batch)
        if len(batch) < page_size:
            break
        start_position += page_size

    return [
        {
            "id": a.get("Id"),
            "name": a.get("Name", ""),
            "type": a.get("AccountType", ""),
            "sub_type": a.get("AccountSubType", ""),
            "active": a.get("Active", True),
            "balance": float(a.get("CurrentBalance", 0) or 0),
        }
        for a in accounts
    ]


def fetch_accounts_csv(path):
    def pick(row, *candidates):
        for c in candidates:
            for key in row:
                if key and key.strip().lower() == c:
                    return row[key]
        return ""

    accounts = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = pick(row, "account", "name", "account name")
            if not name:
                continue
            balance_raw = pick(row, "balance", "current balance") or "0"
            balance_raw = re.sub(r"[,$]", "", balance_raw).strip()
            try:
                balance = float(balance_raw) if balance_raw else 0.0
            except ValueError:
                balance = 0.0
            active_raw = pick(row, "status", "active").strip().lower()
            active = active_raw not in ("inactive", "no", "false")
            accounts.append(
                {
                    "id": pick(row, "id") or name,
                    "name": name,
                    "type": pick(row, "type", "account type"),
                    "sub_type": pick(row, "detail type", "account sub type", "subtype"),
                    "active": active,
                    "balance": balance,
                }
            )
    return accounts


def find_exact_duplicates(accounts):
    groups = defaultdict(list)
    for a in accounts:
        groups[normalize(a["name"])].append(a)
    return {k: v for k, v in groups.items() if len(v) > 1}


def find_fuzzy_duplicates(accounts, already_flagged_ids):
    groups = []
    by_type = defaultdict(list)
    for a in accounts:
        if a["id"] in already_flagged_ids:
            continue
        by_type[(a["type"], a["sub_type"])].append(a)

    for _, bucket in by_type.items():
        used = set()
        for i, a in enumerate(bucket):
            if a["id"] in used:
                continue
            cluster = [a]
            for b in bucket[i + 1 :]:
                if b["id"] in used:
                    continue
                ratio = difflib.SequenceMatcher(
                    None, normalize(a["name"]), normalize(b["name"])
                ).ratio()
                if ratio >= FUZZY_THRESHOLD:
                    cluster.append(b)
                    used.add(b["id"])
            if len(cluster) > 1:
                used.add(a["id"])
                groups.append(cluster)
    return groups


def find_zero_balance_siblings(accounts, already_flagged_ids):
    groups = defaultdict(list)
    for a in accounts:
        if a["id"] in already_flagged_ids:
            continue
        if a["balance"] == 0:
            groups[(a["type"], a["sub_type"])].append(a)
    return {k: v for k, v in groups.items() if len(v) > 1}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--csv", help="Path to an exported QBO Chart of Accounts CSV/XLSX-as-CSV file"
    )
    args = parser.parse_args()

    accounts = fetch_accounts_csv(args.csv) if args.csv else fetch_accounts_live()

    if not accounts:
        print("No accounts found.")
        return

    print(f"Fetched {len(accounts)} accounts "
          f"({sum(1 for a in accounts if a['active'])} active, "
          f"{sum(1 for a in accounts if not a['active'])} inactive)\n")

    flagged_ids = set()

    exact = find_exact_duplicates(accounts)
    for name, group in exact.items():
        flagged_ids.update(a["id"] for a in group)

    fuzzy = find_fuzzy_duplicates(accounts, flagged_ids)
    for group in fuzzy:
        flagged_ids.update(a["id"] for a in group)

    zero_balance = find_zero_balance_siblings(accounts, flagged_ids)
    for _, group in zero_balance.items():
        flagged_ids.update(a["id"] for a in group)

    print("=" * 60)
    print(f"EXACT NAME DUPLICATES: {len(exact)} group(s), "
          f"{sum(len(g) for g in exact.values())} account(s)")
    print("=" * 60)
    for name, group in exact.items():
        print(f"  '{group[0]['name']}':")
        for a in group:
            print(f"    - id={a['id']} type={a['type']}/{a['sub_type']} "
                  f"active={a['active']} balance={a['balance']}")

    print()
    print("=" * 60)
    print(f"NEAR-DUPLICATE NAMES (same type, fuzzy match >= {FUZZY_THRESHOLD}): "
          f"{len(fuzzy)} group(s), {sum(len(g) for g in fuzzy)} account(s)")
    print("=" * 60)
    for group in fuzzy:
        names = ", ".join(f"'{a['name']}' (id={a['id']})" for a in group)
        print(f"  {group[0]['type']}/{group[0]['sub_type']}: {names}")

    print()
    print("=" * 60)
    print(f"SAME TYPE + ZERO BALANCE (review for merge): {len(zero_balance)} group(s), "
          f"{sum(len(g) for g in zero_balance.values())} account(s)")
    print("=" * 60)
    for (acc_type, sub_type), group in zero_balance.items():
        names = ", ".join(f"'{a['name']}' (id={a['id']})" for a in group)
        print(f"  {acc_type}/{sub_type}: {names}")

    total_candidates = len(flagged_ids)
    print()
    print("=" * 60)
    print(f"TOTAL: {total_candidates} of {len(accounts)} accounts "
          f"are consolidation candidates ({total_candidates / len(accounts):.0%})")
    print("=" * 60)


if __name__ == "__main__":
    main()
