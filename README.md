# GorillaBotV2V2

A lightweight Python website-monitoring bot. It checks the GorillaBot website continuously, logs status and response time, and can send Discord webhook alerts when the site goes offline or comes back online.

## Features

- Checks the configured website every 60 seconds by default.
- Logs HTTP status and response time.
- Detects UP/DOWN changes and avoids repeatedly alerting for the same outage.
- Optional Discord webhook notifications.
- Uses only the Python standard library; no packages to install.

## Run

Requires Python 3.10 or newer.

```bash
git clone https://github.com/jax78732-blip/gorillabotv2v2.git
cd gorillabotv2v2
cp .env.example .env
python3 monitor.py
```

The script reads environment variables directly. To enable Discord alerts, set `DISCORD_WEBHOOK_URL` before starting it. Do not commit real webhook URLs or other secrets.

Example:

```bash
export WATCH_URL="https://gorillabot.aclclouds.online"
export CHECK_INTERVAL=60
export DISCORD_WEBHOOK_URL="YOUR_PRIVATE_WEBHOOK_URL"
python3 monitor.py
```

On Windows CMD, use:

```bat
set WATCH_URL=https://gorillabot.aclclouds.online
set CHECK_INTERVAL=60
python monitor.py
```

Press Ctrl+C to stop it. The monitor writes to the console and to `monitor.log`.

## Status rules

HTTP 200–399 is considered UP. HTTP errors, connection failures, and timeouts are considered DOWN.

## Security

Keep `.env`, Discord webhook URLs, and any credentials private. The included `.gitignore` excludes `.env` and log files.
