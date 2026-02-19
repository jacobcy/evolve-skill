# Notification System Documentation

This document describes the notification system for the OpenClaw Evolution project.

## Overview

The notification system provides real-time alerts when important events occur in the digital life system. It supports multiple notification channels and includes rate limiting to prevent notification spam.

## Architecture

```
Event Sources          Event Bus              Notification Channels
─────────────         ──────────             ─────────────────────

Health Monitor  ──┐
                  │    ┌─────────────┐       ┌─────────────┐
Trigger Monitor ──┼───▶│ Event Bus   │──────▶│  Webhook    │
                  │    │ (asyncio)   │       ├─────────────┤
Economy Engine ───┤    │             │       │  Telegram   │
                  │    │ Events:     │──────▶├─────────────┤
Docker Spawner ───┘    │ - health_*  │       │   Email     │
                       │ - balance_* │──────▶├─────────────┤
                       │ - evolution_*│      │   Slack     │
                       │ - container_*│─────▶└─────────────┘
                       └─────────────┘
```

## Supported Events

| Event Type | Trigger Condition | Severity |
|-----------|-------------------|----------|
| `health_declining` | Health score < 0.7 or idle > 6h | Warning |
| `health_stuck` | Status becomes stuck (idle > 24h) | Critical |
| `balance_low` | Balance < 10 | Warning |
| `balance_critical` | Balance < 1 | Critical |
| `evolution_triggered` | Evolution started | Info |
| `evolution_success` | Evolution completed | Success |
| `evolution_failed` | Evolution failed | Critical |
| `idle_too_long` | No activity > 12h | Warning |
| `container_down` | Target container stopped | Critical |

## Notification Channels

### 1. Webhook (Recommended for Integrations)

Generic HTTP POST notifications that can integrate with any service.

**Configuration:**

```yaml
# config/notifications.yaml
webhook:
  enabled: true
  url: ${WEBHOOK_URL}
  headers:
    Authorization: Bearer ${WEBHOOK_SECRET}
  timeout: 10
```

**Payload Format:**

```json
{
  "event_type": "health_stuck",
  "severity": "critical",
  "title": "Agent Stuck",
  "message": "Agent has been idle for 24.5 hours",
  "data": {
    "idle_hours": 24.5,
    "health_score": 0.2
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

**Integration Examples:**

- **n8n**: Create webhook trigger workflow
- **Zapier**: Use Webhooks by Zapier
- **企业微信/钉钉**: Use robot webhook URLs
- **Custom**: Build your own webhook receiver

### 2. Telegram Bot (Recommended for Personal Use)

Free, reliable, and easy to set up.

**Setup:**

1. **Create Bot**: Message [@BotFather](https://t.me/BotFather) with `/newbot`
2. **Get Chat ID**:
   - Message your bot
   - Visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
   - Find `chat.id` in the response

**Configuration:**

```yaml
# config/notifications.yaml
telegram:
  enabled: true
  bot_token: ${TELEGRAM_BOT_TOKEN}
  chat_id: ${TELEGRAM_CHAT_ID}
  timeout: 10
```

**Message Format:**

```
🚨 *Agent Stuck*

Agent has been idle for 24.5 hours

_Severity: CRITICAL_
_Event: health_stuck_

*Details:*
• idle_hours: `24.5`
• health_score: `0.2`
```

### 3. Email (For Critical Alerts)

Traditional but reliable, good for critical alerts.

**Configuration:**

```yaml
# config/notifications.yaml
email:
  enabled: true
  smtp_host: ${SMTP_HOST}
  smtp_port: ${SMTP_PORT:-587}
  smtp_user: ${SMTP_USER}
  smtp_password: ${SMTP_PASSWORD}
  use_tls: true
  from_address: ${EMAIL_FROM}
  to_addresses:
    - ${ADMIN_EMAIL}
```

### 4. Slack (For Team Notifications)

Webhook-based integration with Slack.

**Configuration:**

```yaml
# config/notifications.yaml
slack:
  enabled: true
  webhook_url: ${SLACK_WEBHOOK_URL}
  channel: ${SLACK_CHANNEL:-#openclaw-alerts}
  username: OpenClaw Bot
```

## Rate Limiting

The system includes built-in rate limiting to prevent notification spam:

- **Default**: Same event type limited to 1 notification per 5 minutes
- **Critical Events**: Bypass rate limiting (always sent immediately)
- **Configurable**: Adjust via `rate_limit_minutes` in config

**Configuration:**

```yaml
# config/notifications.yaml
rate_limiting:
  enabled: true
  rate_limit_minutes: 5
  bypass_for_critical: true
```

## Event Routing

Configure which notification channels receive which events:

```yaml
# config/notifications.yaml
event_routing:
  health_stuck:
    - webhook
    - telegram
    - email
  health_declining:
    - webhook
    - telegram
  balance_critical:
    - webhook
    - telegram
    - email
  balance_low:
    - telegram
  evolution_triggered:
    - webhook
    - telegram
  evolution_failed:
    - webhook
    - telegram
    - email
  container_down:
    - webhook
    - telegram
    - email
  idle_too_long:
    - telegram
```

## Environment Variables

All configuration supports environment variable substitution:

| Variable | Description | Required |
|----------|-------------|----------|
| `WEBHOOK_URL` | Webhook endpoint URL | If webhook enabled |
| `WEBHOOK_SECRET` | Authorization secret | Optional |
| `TELEGRAM_BOT_TOKEN` | Bot token from @BotFather | If telegram enabled |
| `TELEGRAM_CHAT_ID` | Target chat/channel ID | If telegram enabled |
| `SMTP_HOST` | SMTP server hostname | If email enabled |
| `SMTP_PORT` | SMTP server port | Optional (default: 587) |
| `SMTP_USER` | SMTP username | If email enabled |
| `SMTP_PASSWORD` | SMTP password | If email enabled |
| `ADMIN_EMAIL` | Recipient email | If email enabled |
| `SLACK_WEBHOOK_URL` | Slack webhook URL | If slack enabled |

## Testing Notifications

### Test Webhook

```bash
# Using curl to test webhook
curl -X POST https://your-webhook.com/endpoint \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your-secret" \
  -d '{"event_type":"test","title":"Test","message":"Testing notifications"}'
```

### Test Telegram

```bash
# Using curl to test Telegram
curl -X POST "https://api.telegram.org/bot<TOKEN>/sendMessage" \
  -H "Content-Type: application/json" \
  -d '{"chat_id":"<CHAT_ID>","text":"Test notification"}'
```

## Troubleshooting

### No Notifications Received

1. **Check environment variables**: Ensure all required variables are set
2. **Check configuration**: Verify `enabled: true` for desired channels
3. **Check rate limiting**: Wait for rate limit window to expire
4. **Check logs**: Look for error messages in application logs

### Telegram Bot Not Working

1. Ensure bot token is correct
2. Ensure you've messaged the bot at least once
3. Verify chat ID matches your user/channel ID

### Webhook Failing

1. Verify URL is correct and accessible
2. Check authorization header format
3. Verify server is accepting POST requests

## Advanced Usage

### Custom Event Types

You can emit custom events from your code:

```python
from core.events import EventBus, Event

event_bus = EventBus()
await event_bus.emit(Event("custom_event", {
    "severity": "info",
    "title": "Custom Event",
    "message": "Something happened",
    "custom_data": "value"
}))
```

### Multiple Notification Channels

You can configure multiple channels of the same type:

```yaml
webhooks:
  primary:
    url: ${PRIMARY_WEBHOOK_URL}
  backup:
    url: ${BACKUP_WEBHOOK_URL}
```

Note: This requires extending the notification dispatcher.
