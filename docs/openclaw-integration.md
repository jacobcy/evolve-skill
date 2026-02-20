# Evolve Skill for OpenClaw

## Description

This skill allows OpenClaw agents to monitor and interact with the evolve-skill Digital Life System.

## Endpoints

The evolve-skill container provides HTTP endpoints at `http://evolve-skill:8000`:

| Endpoint | Method | Description |
|----------|----------|-------------|
| `/api/status` | GET | Get current system status |
| `/api/health` | GET | Get health details |
| `/api/assets` | GET | Get asset information |
| `/api/assets/transactions` | GET | Get transaction history |
| `/api/ancestry` | GET | Get generational history |
| `/api/trigger` | GET | Get trigger state |
| `/api/activity-log` | GET | Get activity log |

## Usage

The agent can use this skill to:
1. Check the agent's health status
2. Monitor balance and survival costs
3. View transaction history
4. Check generational progress
5. Monitor activity patterns

## Example

```
User: How's my balance?
Agent: [Checks /api/assets] Your current balance is 99.5 tokens.

User: What's my health status?
Agent: [Checks /api/health] Your health score is 1.0 (healthy).
```
