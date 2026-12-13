# Security

This repository is public. Anything committed to Git history stays there, even if the file is deleted in a later commit.

## What never goes into the repository

- Database passwords, API keys, tokens and private keys. Keep them in a local `.env` file and in GitHub Actions secrets. Only `.env.example`, with placeholder values, is committed.
- Personal information, such as student numbers, phone numbers and email addresses.

GitHub push protection and CI scan for known secret formats before a merge, but they cannot catch everything.

## If a secret was committed

1. Revoke the secret immediately and create a new one. This is the most important step: deleting the file does not make a leaked secret safe.
2. Put the new secret only in `.env` or in repository secrets, and remove the file from your branch.
3. Tell your team's coach. If the secret belongs to a staff-owned service or account, also tell the course staff.
