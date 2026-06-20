"""多平台 API 用量查询模块 (DeepSeek + Anthropic)"""

import os
import httpx
from datetime import datetime, timedelta
from typing import Optional

from dotenv import load_dotenv

load_dotenv()

# ============================================================
# 平台配置
# ============================================================

PROVIDERS = {
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com",
        "env_key": "DEEPSEEK_API_KEY",
        "models": ["deepseek-chat", "deepseek-reasoner"],
        "auth_header": "Authorization",
        "auth_prefix": "Bearer ",
        "chat_endpoint": "/v1/chat/completions",
        "balance_endpoint": "/user/balance",  # DeepSeek 余额查询
    },
    "anthropic": {
        "name": "Anthropic",
        "base_url": "https://api.anthropic.com",
        "env_key": "ANTHROPIC_API_KEY",
        "models": [
            "claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5",
            "claude-fable-5",
        ],
        "auth_header": "x-api-key",
        "auth_prefix": "",
        "chat_endpoint": "/v1/messages",
        "api_version": "2023-06-01",
    },
}


def _get_client(provider: str) -> dict:
    """获取指定平台的配置和 API Key"""
    cfg = PROVIDERS.get(provider)
    if cfg is None:
        raise ValueError(f"未知平台: {provider}。支持: {', '.join(PROVIDERS.keys())}")

    api_key = os.getenv(cfg["env_key"], "")
    if not api_key:
        raise ValueError(
            f"未设置 {cfg['env_key']}。请在 .env 文件中设置或通过环境变量导出。"
        )

    return {"config": cfg, "api_key": api_key}


# ============================================================
# DeepSeek API
# ============================================================

def deepseek_check_balance() -> dict:
    """查询 DeepSeek 账户余额"""
    info = _get_client("deepseek")
    cfg = info["config"]
    headers = {
        cfg["auth_header"]: cfg["auth_prefix"] + info["api_key"],
        "content-type": "application/json",
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.get(
                f"{cfg['base_url']}{cfg['balance_endpoint']}",
                headers=headers,
            )
        if r.status_code == 200:
            data = r.json()
            return {
                "provider": "deepseek",
                "status": "ok",
                "balance": data,
                "raw": data,
            }
        elif r.status_code == 401:
            return {"provider": "deepseek", "status": "error", "error": "API Key 无效或已过期"}
        elif r.status_code == 404:
            return {
                "provider": "deepseek",
                "status": "ok",
                "balance": {"note": "余额接口暂不可用，但 Key 有效"},
            }
        else:
            return {
                "provider": "deepseek",
                "status": "error",
                "error": f"HTTP {r.status_code}: {r.text[:300]}",
            }
    except httpx.ConnectError:
        return {"provider": "deepseek", "status": "error", "error": "无法连接到 api.deepseek.com"}
    except Exception as e:
        return {"provider": "deepseek", "status": "error", "error": str(e)}


def deepseek_verify_key() -> dict:
    """验证 DeepSeek API Key 是否有效"""
    info = _get_client("deepseek")
    cfg = info["config"]
    headers = {
        cfg["auth_header"]: cfg["auth_prefix"] + info["api_key"],
        "content-type": "application/json",
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.post(
                f"{cfg['base_url']}{cfg['chat_endpoint']}",
                headers=headers,
                json={
                    "model": "deepseek-chat",
                    "max_tokens": 1,
                    "messages": [{"role": "user", "content": "hi"}],
                },
            )

        if r.status_code == 200:
            data = r.json()
            usage = data.get("usage", {})
            return {
                "provider": "deepseek",
                "valid": True,
                "model": data.get("model", "unknown"),
                "input_tokens": usage.get("prompt_tokens", 0),
                "output_tokens": usage.get("completion_tokens", 0),
                "total_tokens": usage.get("total_tokens", 0),
            }
        elif r.status_code == 401:
            return {"provider": "deepseek", "valid": False, "error": "API Key 无效或已过期"}
        elif r.status_code == 429:
            return {"provider": "deepseek", "valid": True, "error": "请求频率超限 (429)，Key 有效"}
        elif r.status_code == 402:
            return {"provider": "deepseek", "valid": True, "error": "账户余额不足 (402)，Key 有效"}
        else:
            return {
                "provider": "deepseek",
                "valid": False,
                "error": f"HTTP {r.status_code}: {r.text[:200]}",
            }

    except httpx.ConnectError:
        return {"provider": "deepseek", "valid": False, "error": "无法连接到 api.deepseek.com"}
    except Exception as e:
        return {"provider": "deepseek", "valid": False, "error": str(e)}


# ============================================================
# Anthropic API
# ============================================================

def anthropic_verify_key() -> dict:
    """验证 Anthropic API Key 是否有效"""
    info = _get_client("anthropic")
    cfg = info["config"]
    headers = {
        cfg["auth_header"]: cfg["auth_prefix"] + info["api_key"],
        "anthropic-version": cfg["api_version"],
        "content-type": "application/json",
    }

    try:
        with httpx.Client(timeout=30.0) as client:
            r = client.post(
                f"{cfg['base_url']}{cfg['chat_endpoint']}",
                headers=headers,
                json={
                    "model": "claude-haiku-4-5",
                    "max_tokens": 1,
                    "messages": [{"role": "user", "content": "hi"}],
                },
            )

        if r.status_code == 200:
            data = r.json()
            usage = data.get("usage", {})
            return {
                "provider": "anthropic",
                "valid": True,
                "model": data.get("model", "unknown"),
                "input_tokens": usage.get("input_tokens", 0),
                "output_tokens": usage.get("output_tokens", 0),
            }
        elif r.status_code == 401:
            return {"provider": "anthropic", "valid": False, "error": "API Key 无效或已过期"}
        elif r.status_code == 429:
            return {"provider": "anthropic", "valid": True, "error": "请求频率超限 (429)"}
        else:
            return {
                "provider": "anthropic",
                "valid": False,
                "error": f"HTTP {r.status_code}: {r.text[:200]}",
            }

    except httpx.ConnectError:
        return {"provider": "anthropic", "valid": False, "error": "无法连接到 api.anthropic.com"}
    except Exception as e:
        return {"provider": "anthropic", "valid": False, "error": str(e)}


# ============================================================
# 统一查询接口
# ============================================================

def get_usage_summary(provider: str = "deepseek") -> dict:
    """查询指定平台的用量/余额摘要"""
    if provider == "deepseek":
        balance = deepseek_check_balance()
        verify = deepseek_verify_key()
        return {
            "provider": "deepseek",
            "key_valid": verify.get("valid", False),
            "test_tokens": verify.get("total_tokens", 0),
            "balance": balance.get("balance"),
        }
    elif provider == "anthropic":
        verify = anthropic_verify_key()
        return {
            "provider": "anthropic",
            "key_valid": verify.get("valid", False),
            "test_tokens": verify.get("input_tokens", 0) + verify.get("output_tokens", 0),
            "message": (
                "Anthropic 通过 Console (https://console.anthropic.com) 提供详细用量。"
                "此工具在本地追踪每次调用。"
            ),
        }
    else:
        return {"error": f"未知平台: {provider}"}


def verify_api_key(provider: str = "deepseek") -> dict:
    """验证 API Key（自动选择平台）"""
    if provider == "deepseek":
        return deepseek_verify_key()
    elif provider == "anthropic":
        return anthropic_verify_key()
    else:
        # 自动检测：先试 DeepSeek，再试 Anthropic
        for p in ["deepseek", "anthropic"]:
            cfg = PROVIDERS[p]
            if os.getenv(cfg["env_key"], ""):
                return verify_api_key(p)
        return {"valid": False, "error": "未配置任何 API Key。请在 .env 中设置 DEEPSEEK_API_KEY 或 ANTHROPIC_API_KEY"}
