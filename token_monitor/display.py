"""终端显示模块 — 使用 Rich 库美化输出"""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.layout import Layout
from rich.live import Live
from rich.text import Text
from rich import box
from datetime import datetime

console = Console()


def print_header(title: str):
    """打印标题"""
    console.print()
    console.rule(f"[bold cyan]{title}[/bold cyan]")
    console.print()


def print_token_count(text: str, count: int, encoding: str):
    """打印 token 计数结果"""
    table = Table(title="Token 计数结果", box=box.ROUNDED)
    table.add_column("项目", style="cyan", width=15)
    table.add_column("内容", style="white")

    preview = text[:100] + ("..." if len(text) > 100 else "")
    table.add_row("文本预览", preview)
    table.add_row("字符数", str(len(text)))
    table.add_row("Token 数", f"[bold green]{count:,}[/bold green]")
    table.add_row("编码器", encoding)
    table.add_row("比率", f"{count / max(len(text), 1):.2f} tokens/char")

    console.print(table)


def print_cost_estimate(estimate: dict):
    """打印费用估算"""
    table = Table(title="💰 费用估算", box=box.ROUNDED)
    table.add_column("项目", style="cyan", width=18)
    table.add_column("数值", style="white")

    table.add_row("模型", estimate["model"])
    table.add_row("输入 Token", f"{estimate['input_tokens']:,}")
    table.add_row("输出 Token", f"{estimate['output_tokens']:,}")
    table.add_row("总 Token", f"[bold]{estimate['total_tokens']:,}[/bold]")
    table.add_row("输入费用", f"${estimate['input_cost']:.6f}")
    table.add_row("输出费用", f"${estimate['output_cost']:.6f}")
    table.add_row("总费用", f"[bold yellow]${estimate['total_cost']:.6f}[/bold yellow]")

    console.print(table)


def print_usage_summary(summary: dict):
    """打印用量汇总"""
    console.print()
    print_header(f"📊 近 {summary['period_days']} 天用量汇总")

    # 概览面板
    overview = (
        f"[cyan]请求次数:[/cyan] {summary['request_count']}\n"
        f"[cyan]总 Token:[/cyan] [bold green]{summary['grand_total_tokens']:,}[/bold green]\n"
        f"[cyan]输入 Token:[/cyan] {summary['total_input_tokens']:,}\n"
        f"[cyan]输出 Token:[/cyan] {summary['total_output_tokens']:,}\n"
        f"[cyan]总费用:[/cyan] [bold yellow]${summary['total_cost_usd']:.4f}[/bold yellow]\n"
        f"[cyan]平均每次:[/cyan] {summary['avg_tokens_per_request']:,.0f} tokens"
    )

    console.print(Panel(overview, title="概览", border_style="cyan"))

    # 按模型分表
    if summary.get("by_model"):
        console.print()
        table = Table(title="按模型分布", box=box.ROUNDED)
        table.add_column("模型", style="cyan")
        table.add_column("请求次数", justify="right")
        table.add_column("总 Token", justify="right")
        table.add_column("占比", justify="right")

        total = summary["grand_total_tokens"]
        for m in summary["by_model"]:
            pct = f"{m['tokens'] / max(total, 1) * 100:.1f}%"
            table.add_row(
                m["model"],
                f"{m['count']:,}",
                f"{m['tokens']:,}",
                pct,
            )
        console.print(table)


def print_history(records: list[dict]):
    """打印用量历史记录表"""
    if not records:
        console.print("[yellow]暂无历史记录[/yellow]")
        return

    table = Table(title="📋 用量历史记录", box=box.ROUNDED)
    table.add_column("时间", style="dim")
    table.add_column("模型", style="cyan")
    table.add_column("输入", justify="right")
    table.add_column("输出", justify="right")
    table.add_column("总计", justify="right")
    table.add_column("费用", justify="right")
    table.add_column("备注")

    for r in records[:50]:  # 最多显示 50 条
        ts = datetime.fromisoformat(r["timestamp"]).strftime("%m-%d %H:%M")
        table.add_row(
            ts,
            r["model"].replace("claude-", ""),
            f"{r['input_tokens']:,}",
            f"{r['output_tokens']:,}",
            f"[bold]{r['total_tokens']:,}[/bold]",
            f"${r['estimated_cost']:.4f}",
            r.get("note", "")[:30],
        )

    console.print(table)
    if len(records) > 50:
        console.print(f"[dim]... 还有 {len(records) - 50} 条记录[/dim]")


def print_api_status(status: dict):
    """打印 API 连接状态"""
    if status.get("valid"):
        console.print(
            Panel(
                f"[green]✓ API Key 有效[/green]\n"
                f"测试模型: {status.get('model', 'N/A')}\n"
                f"测试消耗: {status.get('input_tokens', 0)} input + "
                f"{status.get('output_tokens', 0)} output tokens",
                title="API 状态",
                border_style="green",
            )
        )
    else:
        console.print(
            Panel(
                f"[red]✗ {status.get('error', '未知错误')}[/red]",
                title="API 状态",
                border_style="red",
            )
        )


def make_dashboard(summary: dict) -> Layout:
    """构建实时仪表盘布局"""
    layout = Layout()
    layout.split(
        Layout(name="header", size=3),
        Layout(name="body"),
    )
    layout["body"].split_row(
        Layout(name="left"),
        Layout(name="right"),
    )

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    layout["header"].update(
        Panel(f"[bold cyan]Token Monitor Dashboard[/bold cyan]  |  刷新时间: {now}", style="blue")
    )

    left_panel = (
        f"📊 请求次数: [bold]{summary['request_count']}[/bold]\n"
        f"🔤 总 Token: [bold green]{summary['grand_total_tokens']:,}[/bold green]\n"
        f"📥 输入: {summary['total_input_tokens']:,}\n"
        f"📤 输出: {summary['total_output_tokens']:,}\n"
        f"📐 平均/次: {summary['avg_tokens_per_request']:,.0f}"
    )
    layout["left"].update(Panel(left_panel, title="用量统计", border_style="green"))

    right_panel = f"💰 总费用: [bold yellow]${summary['total_cost_usd']:.4f}[/bold yellow]\n"
    if summary.get("by_model"):
        for m in summary["by_model"]:
            right_panel += f"• {m['model'].replace('claude-', '')}: {m['tokens']:,} tokens\n"
    else:
        right_panel += "[dim]暂无模型数据[/dim]"

    layout["right"].update(Panel(right_panel, title="费用 & 模型", border_style="yellow"))

    return layout
