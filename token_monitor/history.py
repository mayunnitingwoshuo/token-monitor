"""本地用量历史记录模块 — 使用 SQLite 存储"""

import sqlite3
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional


DB_PATH = Path(__file__).resolve().parent.parent / "usage_history.db"


def get_db() -> sqlite3.Connection:
    """获取数据库连接并初始化表"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            model TEXT NOT NULL,
            input_tokens INTEGER NOT NULL,
            output_tokens INTEGER NOT NULL,
            total_tokens INTEGER NOT NULL,
            estimated_cost REAL NOT NULL DEFAULT 0.0,
            source TEXT DEFAULT 'manual',
            note TEXT DEFAULT ''
        )
    """)
    conn.commit()
    return conn


def add_usage(
    input_tokens: int,
    output_tokens: int,
    model: str = "claude-opus-4-8",
    cost: float = 0.0,
    source: str = "manual",
    note: str = "",
) -> int:
    """记录一条用量数据，返回记录 ID"""
    conn = get_db()
    total = input_tokens + output_tokens
    cursor = conn.execute(
        """INSERT INTO usage_logs
           (timestamp, model, input_tokens, output_tokens, total_tokens, estimated_cost, source, note)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            datetime.now().isoformat(),
            model,
            input_tokens,
            output_tokens,
            total,
            round(cost, 6),
            source,
            note,
        ),
    )
    conn.commit()
    conn.close()
    return cursor.lastrowid


def get_history(days: int = 7) -> list[dict]:
    """获取最近 N 天的用量记录"""
    conn = get_db()
    since = (datetime.now() - timedelta(days=days)).isoformat()
    rows = conn.execute(
        "SELECT * FROM usage_logs WHERE timestamp >= ? ORDER BY timestamp DESC",
        (since,),
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_summary(days: int = 7) -> dict:
    """获取用量汇总统计"""
    conn = get_db()
    since = (datetime.now() - timedelta(days=days)).isoformat()

    row = conn.execute(
        """SELECT
            COUNT(*) as request_count,
            COALESCE(SUM(input_tokens), 0) as total_input,
            COALESCE(SUM(output_tokens), 0) as total_output,
            COALESCE(SUM(total_tokens), 0) as grand_total,
            COALESCE(SUM(estimated_cost), 0.0) as total_cost,
            COALESCE(AVG(total_tokens), 0) as avg_tokens_per_request
         FROM usage_logs WHERE timestamp >= ?""",
        (since,),
    ).fetchone()

    row2 = conn.execute(
        """SELECT model, COUNT(*) as count, SUM(total_tokens) as tokens
         FROM usage_logs WHERE timestamp >= ?
         GROUP BY model ORDER BY tokens DESC""",
        (since,),
    ).fetchall()

    conn.close()

    return {
        "period_days": days,
        "request_count": row["request_count"],
        "total_input_tokens": row["total_input"],
        "total_output_tokens": row["total_output"],
        "grand_total_tokens": row["grand_total"],
        "total_cost_usd": round(row["total_cost"], 6),
        "avg_tokens_per_request": round(row["avg_tokens_per_request"], 1),
        "by_model": [dict(r) for r in row2],
    }


def export_csv(filepath: str = "usage_export.csv") -> str:
    """导出用量记录为 CSV 文件"""
    import csv

    conn = get_db()
    rows = conn.execute("SELECT * FROM usage_logs ORDER BY timestamp DESC").fetchall()
    conn.close()

    with open(filepath, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([col[0] for col in rows[0].keys()] if rows else [])
        for row in rows:
            writer.writerow(list(row))

    return filepath


def clear_history() -> int:
    """清除所有历史记录，返回删除条数"""
    conn = get_db()
    count = conn.execute("DELETE FROM usage_logs").rowcount
    conn.commit()
    conn.close()
    return count
