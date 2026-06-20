"""本地 Token 计数模块 — 使用 tiktoken 精确计算 token 数量

DeepSeek 使用自研 tokenizer，但 token 密度与 cl100k_base 接近。
tiktoken 的 cl100k_base 可作为近似估算（误差通常在 ±5% 以内）。
"""

import tiktoken
from pathlib import Path


# 默认使用 cl100k_base（Claude/GPT-4 编码器，与 DeepSeek 近似兼容）
DEFAULT_ENCODING = "cl100k_base"

# 可选编码器列表
ENCODINGS = {
    "cl100k_base": "Claude / GPT-4 / DeepSeek (近似)",
    "o200k_base": "GPT-4o",
    "p50k_base": "GPT-3 (davinci)",
    "r50k_base": "GPT-3 (curie)",
}


def get_encoding(name: str = DEFAULT_ENCODING) -> tiktoken.Encoding:
    """获取 token 编码器"""
    return tiktoken.get_encoding(name)


def count_tokens(text: str, encoding_name: str = DEFAULT_ENCODING) -> int:
    """计算文本的 token 数量"""
    enc = get_encoding(encoding_name)
    return len(enc.encode(text))


def count_tokens_in_file(filepath: str, encoding_name: str = DEFAULT_ENCODING) -> int:
    """计算文件的 token 数量"""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"文件不存在: {filepath}")
    text = path.read_text(encoding="utf-8")
    return count_tokens(text, encoding_name)


def estimate_cost(
    input_tokens: int,
    output_tokens: int,
    model: str = "deepseek-chat",
) -> dict:
    """估算 API 调用费用（美元）"""
    # 模型定价 (每百万 token) — 2025年6月
    PRICING = {
        # DeepSeek
        "deepseek-chat":     {"input": 0.27, "output": 1.10},
        "deepseek-reasoner": {"input": 0.55, "output": 2.19},
        # Anthropic Claude
        "claude-opus-4-8":   {"input": 15.0, "output": 75.0},
        "claude-sonnet-4-6": {"input": 3.0,  "output": 15.0},
        "claude-haiku-4-5":  {"input": 0.8,  "output": 4.0},
        "claude-fable-5":    {"input": 15.0, "output": 75.0},
    }

    price = PRICING.get(model)
    if price is None:
        # 默认用 deepseek-chat 定价
        price = PRICING["deepseek-chat"]

    input_cost = (input_tokens / 1_000_000) * price["input"]
    output_cost = (output_tokens / 1_000_000) * price["output"]
    total = input_cost + output_cost

    return {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "input_cost": round(input_cost, 6),
        "output_cost": round(output_cost, 6),
        "total_cost": round(total, 6),
    }


def compare_texts(*texts: str) -> list[dict]:
    """比较多个文本的 token 数量"""
    enc = get_encoding()
    results = []
    for i, text in enumerate(texts):
        token_count = len(enc.encode(text))
        char_count = len(text)
        results.append({
            "index": i,
            "chars": char_count,
            "tokens": token_count,
            "ratio": round(token_count / max(char_count, 1), 4),
            "preview": text[:80] + ("..." if len(text) > 80 else ""),
        })
    return results
