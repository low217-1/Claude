# QBO Account Consolidation Checker

Scans your QuickBooks Online Chart of Accounts and flags accounts that
look like candidates for consolidation (merging).

## Setup

```bash
cd qbo_consolidation
pip install -r requirements.txt
```

## Option A: run against the live QBO API

1. Create an app at https://developer.intuit.com and complete the
   OAuth2 "Connect to QuickBooks" flow for your company to get a
   refresh token and realm (company) ID.
2. `cp .env.example .env` and fill in `QBO_CLIENT_ID`, `QBO_CLIENT_SECRET`,
   `QBO_REFRESH_TOKEN`, `QBO_REALM_ID`, `QBO_ENVIRONMENT`.
   **Never commit `.env` or paste its contents anywhere** - it's already
   in `.gitignore`.
3. Run:

   ```bash
   python check_accounts.py
   ```

## Option B: run against an exported CSV (no API credentials needed)

1. In QBO: Settings (gear icon) -> Chart of Accounts -> Export icon ->
   Export to Excel, then save/convert it as CSV.
2. Run:

   ```bash
   python check_accounts.py --csv chart_of_accounts.csv
   ```

## What it flags

- **Exact name duplicates** - same account name (case/whitespace
  insensitive) used more than once.
- **Near-duplicate names** - accounts of the same Type + Detail Type
  whose names are very similar (e.g. "Office Supplies" vs
  "Office Supply"), likely created by accident.
- **Same type, zero balance** - multiple inactive/zero-balance accounts
  sharing a Type + Detail Type, which are usually safe to fold into one.

The final line reports how many accounts, out of the total, are
consolidation candidates.

## Actually merging accounts in QBO

QBO doesn't have a bulk "merge" API/button. To merge two accounts,
rename the one you want to remove to *exactly* match the name (and
same sub-account parent, if any) of the one you want to keep, then
confirm the merge prompt. This is irreversible, so review each
flagged group manually before merging - the script only identifies
candidates, it does not merge anything.
