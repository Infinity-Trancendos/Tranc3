# Cryptex capability plan

Lead AI: Renik. Licence tracker: `config/cryptex/tool_register.yaml`.

## The three modes

| Mode | Does | Built | Next |
|---|---|---|---|
| Web | Watches the platform and domain | CVE scan, threat signals, lookalike domains | Subdomain and open-port inventory |
| Local online | Protects one machine or network | nothing yet | Headscale private network; ClamAV scans |
| Offline | Works with no network | lookalike candidate list | File hashing and ClamAV with stored signatures |

## Lookalike domains

    CRYPTEX_OWNED_DOMAINS=example.com python -m src.cryptex.lookalike

Prints only names not seen before. Exit 1 means something new; exit 2 means the
check could not run, which is not the same as clean. A resolving name is a
lead to look at, not proof of abuse.

## Order of work

1. Done: with `CRYPTEX_OWNED_DOMAINS` set, the app checks daily and records new
   names in The Observatory; admins can also ask `GET /cryptex/lookalikes`.
2. Subdomain inventory (subfinder) and port inventory (naabu), owned domains only.
3. Headscale in Compose, so admin services need no public address.
4. Local and offline modes on phone and PC.

## Catalogue idea

A tool list with categories, a verified mark and a Works / Mixed / Broken status
filter would suit The Artifactory and Cryptex screens. Status should come from a
daily check, not be typed by hand.
