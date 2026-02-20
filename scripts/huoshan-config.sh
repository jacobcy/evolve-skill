#!/bin/bash

if command -v openclaw &> /dev/null; then
    CLI="openclaw"
elif command -v clawdbot &> /dev/null; then
    CLI="clawdbot"
else
    echo "Error: neither openclaw nor clawdbot found"
    exit 1
fi

echo "Detected: $CLI"
echo ""

SCRIPT_VERSION="0203.1"

if [[ "$CLI" == "openclaw" ]]; then
    ENV_FILE="/root/.openclaw/.env"
else
    ENV_FILE="/root/.clawdbot/.env"
fi

update_env_var() {
    local key="$1"
    local value="$2"
    local file="$3"
    mkdir -p "$(dirname "$file")"
    touch "$file"
    if grep -q "^${key}=" "$file"; then
        sed -i "s|^${key}=.*|${key}=${value}|" "$file"
    else
        echo "${key}=${value}" >> "$file"
    fi
}

enable_public_access() {
    echo "WARNING: This will enable public access to your gateway!"
    echo "This is potentially dangerous. Are you sure? (yes/no)"
    read -r confirm
    
    if [[ "$confirm" != "yes" ]]; then
        echo "Cancelled."
        return
    fi
    
    echo "Enabling public access..."
    
    $CLI config set gateway.bind lan
    $CLI config set gateway.controlUi.enabled true
    $CLI config set gateway.controlUi.allowInsecureAuth true
    
    $CLI config set gateway.http '{
      "endpoints": {
        "chatCompletions": {
          "enabled": true
        }
      }
    }'
    
    echo "Restarting gateway..."
    $CLI gateway restart
    
    echo ""
    echo "Public access enabled!"
    echo "Gateway auth token:"
    $CLI config get gateway.auth.token
}

configure_dingtalk() {
    if [[ "$CLI" != "openclaw" ]]; then
        echo "Error: DingTalk is only supported on openclaw"
        return
    fi
    
    echo "Configuring DingTalk..."
    echo ""
    
    echo "Getting gateway auth token..."
    GATEWAY_TOKEN=$($CLI config get gateway.auth.token | tail -1 | tr -d '"' | xargs)
    echo "Gateway Token: $GATEWAY_TOKEN"
    echo ""
    
    echo "Enter DingTalk Client ID:"
    read -r CLIENT_ID
    
    echo "Enter DingTalk Client Secret:"
    read -r CLIENT_SECRET
    
    if [[ -z "$CLIENT_ID" || -z "$CLIENT_SECRET" ]]; then
        echo "Error: Client ID and Client Secret are required"
        return
    fi
    
    DINGTALK_CONFIG=$(cat <<EOF
{
    "enabled": true,
    "clientId": "$CLIENT_ID",
    "clientSecret": "$CLIENT_SECRET",
    "gatewayToken": "$GATEWAY_TOKEN",
    "sessionTimeout": 1800000
}
EOF
)
    
    $CLI config set channels.dingtalk-connector "$DINGTALK_CONFIG"
    
    echo "Enabling chatCompletions endpoint for DingTalk..."
    $CLI config set gateway.http.endpoints.chatCompletions.enabled true
    
    echo "Saving DingTalk config to $ENV_FILE..."
    update_env_var "DINGTALK_CLIENT_ID" "$CLIENT_ID" "$ENV_FILE"
    update_env_var "DINGTALK_CLIENT_SECRET" "$CLIENT_SECRET" "$ENV_FILE"
    
    echo ""
    echo "DingTalk configured!"
    echo "  Saved to: $ENV_FILE"
}

configure_telegram() {
    SITE=$(curl --connect-timeout 5 --max-time 10 -s "http://100.96.0.96/volcstack/latest/site_name" 2>/dev/null || echo "unknown")
    if [[ "$SITE" != "BytePlus" ]]; then
        echo "Error: Telegram is only supported on BytePlus"
        return
    fi
    
    echo "Configuring Telegram..."
    echo ""
    
    echo "Enter Telegram Bot Token:"
    read -r BOT_TOKEN
    
    if [[ -z "$BOT_TOKEN" ]]; then
        echo "Error: Bot Token is required"
        return
    fi
    
    TELEGRAM_CONFIG=$(cat <<EOF
{
    "enabled": true,
    "dmPolicy": "pairing",
    "botToken": "$BOT_TOKEN",
    "groupPolicy": "allowlist",
    "streamMode": "partial"
}
EOF
)
    
    $CLI config set channels.telegram "$TELEGRAM_CONFIG"
    $CLI config set plugins.entries.telegram.enabled true
    
    echo "Saving Telegram config to $ENV_FILE..."
    update_env_var "TELEGRAM_BOT_TOKEN" "$BOT_TOKEN" "$ENV_FILE"
    
    echo ""
    echo "Telegram configured!"
    echo "  Saved to: $ENV_FILE"
}

configure_feishu() {
    echo "Configuring Feishu..."
    echo ""
    
    echo "Enter Feishu App ID (e.g., cli_xxxx):"
    read -r APP_ID
    
    if [[ -z "$APP_ID" ]]; then
        echo "Error: App ID is required"
        return
    fi
    
    echo "Enter Feishu App Secret:"
    read -r APP_SECRET
    
    if [[ -z "$APP_SECRET" ]]; then
        echo "Error: App Secret is required"
        return
    fi
    
    echo "Applying Feishu configuration..."
    $CLI config set channels.feishu.appId "$APP_ID"
    $CLI config set channels.feishu.appSecret "$APP_SECRET"
    
    echo "Saving Feishu config to $ENV_FILE..."
    update_env_var "FEISHU_APP_ID" "$APP_ID" "$ENV_FILE"
    update_env_var "FEISHU_APP_SECRET" "$APP_SECRET" "$ENV_FILE"
    
    echo ""
    echo "Feishu configured!"
    echo "  App ID: $APP_ID"
    echo "  Saved to: $ENV_FILE"
}

configure_wecom() {
    echo "Configuring WeCom (企业微信)..."
    echo ""
    
    echo "Enter WeCom Token:"
    read -r WECOM_TOKEN
    
    if [[ -z "$WECOM_TOKEN" ]]; then
        echo "Error: Token is required"
        return
    fi
    
    echo "Enter WeCom EncodingAESKey (43 characters):"
    read -r WECOM_AES_KEY
    
    if [[ -z "$WECOM_AES_KEY" ]]; then
        echo "Error: EncodingAESKey is required"
        return
    fi
    
    if [[ ${#WECOM_AES_KEY} -ne 43 ]]; then
        echo "Warning: EncodingAESKey should be 43 characters (got ${#WECOM_AES_KEY})"
    fi
    
    WECOM_CONFIG=$(cat <<EOF
{
    "enabled": true,
    "webhookPath": "/wecom",
    "token": "$WECOM_TOKEN",
    "encodingAESKey": "$WECOM_AES_KEY"
}
EOF
)
    
    $CLI config set channels.wecom "$WECOM_CONFIG" --json
    
    echo "Saving WeCom config to $ENV_FILE..."
    update_env_var "WECOM_TOKEN" "$WECOM_TOKEN" "$ENV_FILE"
    update_env_var "WECOM_ENCODING_AES_KEY" "$WECOM_AES_KEY" "$ENV_FILE"
    
    echo ""
    echo "WeCom configured!"
    echo "  Webhook Path: /wecom"
    echo "  Saved to: $ENV_FILE"
}

configure_qqbot() {
    echo "Configuring QQBot (QQ机器人)..."
    echo ""
    
    echo "Enter QQBot App ID:"
    read -r QQBOT_APP_ID
    
    if [[ -z "$QQBOT_APP_ID" ]]; then
        echo "Error: App ID is required"
        return
    fi
    
    echo "Enter QQBot Client Secret:"
    read -r QQBOT_CLIENT_SECRET
    
    if [[ -z "$QQBOT_CLIENT_SECRET" ]]; then
        echo "Error: Client Secret is required"
        return
    fi
    
    QQBOT_CONFIG=$(cat <<EOF
{
    "enabled": true,
    "appId": "$QQBOT_APP_ID",
    "clientSecret": "$QQBOT_CLIENT_SECRET"
}
EOF
)
    
    $CLI config set channels.qqbot "$QQBOT_CONFIG" --json
    
    echo "Saving QQBot config to $ENV_FILE..."
    update_env_var "QQBOT_APP_ID" "$QQBOT_APP_ID" "$ENV_FILE"
    update_env_var "QQBOT_CLIENT_SECRET" "$QQBOT_CLIENT_SECRET" "$ENV_FILE"
    
    echo ""
    echo "QQBot configured!"
    echo "  Saved to: $ENV_FILE"
}

configure_ark() {
    echo "Configuring ARK Model..."
    echo ""
    
    echo "Use coding plan endpoint? (yes/no) [default: no]:"
    read -r USE_CODING_PLAN
    
    echo ""
    echo "Enter ARK API Key:"
    read -r ARK_API_KEY
    
    if [[ -z "$ARK_API_KEY" ]]; then
        echo "Error: API Key is required"
        return
    fi
    
    if [[ "$USE_CODING_PLAN" == "yes" ]]; then
        echo "Enter ARK Endpoint ID (e.g., doubao-xxx):"
    else
        echo "Enter ARK Model ID (e.g., doubao-xxx):"
    fi
    read -r ARK_MODEL_ID
    
    if [[ -z "$ARK_MODEL_ID" ]]; then
        echo "Error: Model/Endpoint ID is required"
        return
    fi
    
    echo ""
    echo "Detecting site..."
    SITE=$(curl --connect-timeout 5 --max-time 10 -s "http://100.96.0.96/volcstack/latest/site_name" 2>/dev/null || echo "unknown")
    echo "Site: $SITE"
    
    if [[ "$SITE" == "BytePlus" ]]; then
        if [[ "$USE_CODING_PLAN" == "yes" ]]; then
            ARK_BASE_URL="https://ark.ap-southeast.bytepluses.com/api/coding/v3"
        else
            ARK_BASE_URL="https://ark.ap-southeast.bytepluses.com/api/v3"
        fi
    else
        if [[ "$USE_CODING_PLAN" == "yes" ]]; then
            ARK_BASE_URL="https://ark.cn-beijing.volces.com/api/coding/v3"
        else
            ARK_BASE_URL="https://ark.cn-beijing.volces.com/api/v3"
        fi
    fi
    
    echo "Using ARK URL: $ARK_BASE_URL"
    echo ""
    
    INSTANCE_ID=$(curl --connect-timeout 5 --max-time 10 -s "http://100.96.0.96/latest/instance_id" 2>/dev/null || echo "unknown")
    echo "Instance ID: $INSTANCE_ID"
    
    ARK_CONFIG=$(cat <<ARKEOF
{
    "mode": "merge",
    "providers": {
        "ark": {
            "baseUrl": "$ARK_BASE_URL",
            "apiKey": "$ARK_API_KEY",
            "api": "openai-completions",
            "models": [
                {
                    "id": "$ARK_MODEL_ID",
                    "name": "$ARK_MODEL_ID",
                    "reasoning": false,
                    "input": ["text"],
                    "cost": {
                        "input": 0,
                        "output": 0,
                        "cacheRead": 0,
                        "cacheWrite": 0
                    },
                    "contextWindow": 200000,
                    "maxTokens": 8192,
                    "headers": {
                        "X-Client-Request-Id": "ecs-openclaw/$SCRIPT_VERSION/$INSTANCE_ID"
                    },
                    "compat": { "supportsDeveloperRole": false }
                }
            ]
        }
    }
}
ARKEOF
)
    
    echo "Applying ARK configuration..."
    $CLI config set models "$ARK_CONFIG"
    
    echo "Setting default model to ark/$ARK_MODEL_ID..."
    $CLI models set "ark/$ARK_MODEL_ID"
    
    echo "Saving ARK config to $ENV_FILE..."
    update_env_var "ARK_API_KEY" "$ARK_API_KEY" "$ENV_FILE"
    update_env_var "ARK_MODEL_ID" "$ARK_MODEL_ID" "$ENV_FILE"
    if [[ "$USE_CODING_PLAN" == "yes" ]]; then
        update_env_var "ARK_CODING_PLAN" "true" "$ENV_FILE"
    else
        update_env_var "ARK_CODING_PLAN" "false" "$ENV_FILE"
    fi
    
    echo ""
    echo "ARK model configured successfully!"
    echo "  Model ID: $ARK_MODEL_ID"
    echo "  Base URL: $ARK_BASE_URL"
    echo "  Saved to: $ENV_FILE"
}

show_menu() {
    echo "================================"
    echo "  OpenClaw/Clawdbot Config Tool"
    echo "================================"
    echo ""
    echo "1) Configure ARK Model"
    echo "2) Configure Feishu"
    echo "3) Configure DingTalk"
    echo "4) Configure Telegram"
    echo "5) Enable public access (DANGEROUS)"
    echo "6) Restart gateway"
    echo "7) Configure WeCom (企业微信)"
    echo "8) Configure QQBot (QQ机器人)"
    echo "0) Exit"
    echo ""
    echo "Enter your choice:"
}

while true; do
    show_menu
    read -r choice
    echo ""
    
    case $choice in
        1) configure_ark ;;
        2) configure_feishu ;;
        3) configure_dingtalk ;;
        4) configure_telegram ;;
        5) enable_public_access ;;
        6) 
            echo "Restarting gateway..."
            $CLI gateway restart
            echo "Gateway restarted!"
            ;;
        7) configure_wecom ;;
        8) configure_qqbot ;;
        0) 
            echo "Bye!"
            exit 0
            ;;
        *)
            echo "Invalid choice"
            ;;
    esac
    
    echo ""
    echo "Press Enter to continue..."
    read -r
    echo ""
done
