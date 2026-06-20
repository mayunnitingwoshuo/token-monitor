"""CLI 入口 — 使用 Click 框架构建命令行界面"""

import time
import click
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich import box

from .counter import (
    count_tokens,
    count_tokens_in_file,
    estimate_cost,
    compare_texts,
    ENCODINGS,
)
from .api import (
    get_usage_summary,
    verify_api_key,
    deepseek_check_balance,
    deepseek_verify_key,
    anthropic_verify_key,
    PROVIDERS,
)
from .history import add_usage, get_history, get_summary, export_csv, clear_history
from .display import (
    print_header,
    print_token_count,
    print_cost_estimate,
    print_usage_summary,
    print_history,
    print_api_status,
    make_dashboard,
    console,
)


@click.group()
@click.version_option(version="0.2.0", prog_name="token-monitor")
def cli():
    """Token Monitor -- 监测 DeepSeek / Claude API Token 用量"""


@cli.command()
@click.argument("text")
@click.option(
    "-e", "--encoding",
    default="cl100k_base",
    type=click.Choice(list(ENCODINGS.keys())),
    help="Token 编码器",
)
def count(text: str, encoding: str):
    """计算文本的 Token 数量（DeepSeek 近似值）"""
    result = count_tokens(text, encoding)
    print_token_count(text, result, encoding)


@cli.command()
@click.argument("filepath", type=click.Path(exists=True))
@click.option(
    "-e", "--encoding",
    default="cl100k_base",
    type=click.Choice(list(ENCODINGS.keys())),
    help="Token 编码器",
)
def count_file(filepath: str, encoding: str):
    """计算文件的 Token 数量"""
    result = count_tokens_in_file(filepath, encoding)
    from pathlib import Path
    text = Path(filepath).read_text(encoding="utf-8")
    print_token_count(text, result, encoding)
    console.print(f"[dim]文件: {filepath}[/dim]")


@cli.command()
@click.argument("texts", nargs=-1)
def compare(texts: tuple[str]):
    """比较多个文本的 Token 数量"""
    if len(texts) < 2:
        console.print("[yellow]请提供至少 2 个文本进行比较[/yellow]")
        return

    results = compare_texts(*texts)

    table = Table(title="Token 对比", box=box.ROUNDED)
    table.add_column("#", style="dim")
    table.add_column("预览", style="white", max_width=40)
    table.add_column("字符数", justify="right")
    table.add_column("Token数", justify="right")
    table.add_column("比率", justify="right")

    for r in results:
        table.add_row(
            str(r["index"] + 1),
            r["preview"],
            str(r["chars"]),
            f"[bold green]{r['tokens']:,}[/bold green]",
            f"{r['ratio']:.4f}",
        )

    console.print(table)


@cli.command()
@click.option("-i", "--input-tokens", type=int, required=True, help="输入 Token 数")
@click.option("-o", "--output-tokens", type=int, required=True, help="输出 Token 数")
@click.option(
    "-m", "--model",
    default="deepseek-chat",
    help="模型名称 (deepseek-chat / deepseek-reasoner / claude-opus-4-8 等)",
)
def estimate(input_tokens: int, output_tokens: int, model: str):
    """估算 API 调用费用"""
    result = estimate_cost(input_tokens, output_tokens, model)
    print_cost_estimate(result)


@cli.command()
@click.option(
    "-p", "--provider",
    default="auto",
    type=click.Choice(["auto", "deepseek", "anthropic"]),
    help="平台选择 (默认自动检测)",
)
def verify(provider: str):
    """验证 API Key 是否有效"""
    with console.status("正在验证 API Key..."):
        if provider == "auto":
            result = verify_api_key()
        else:
            result = verify_api_key(provider)
    print_api_status(result)


@cli.command()
@click.option(
    "-p", "--provider",
    default="auto",
    type=click.Choice(["auto", "deepseek", "anthropic"]),
    help="平台选择",
)
def usage(provider: str):
    """查询 API 用量/余额"""

    # 自动检测平台
    if provider == "auto":
        import os
        for p in ["deepseek", "anthropic"]:
            cfg = PROVIDERS[p]
            if os.getenv(cfg["env_key"], ""):
                provider = p
                break
        else:
            console.print("[red]未配置任何 API Key[/red]")
            return

    console.print(f"[dim]平台: {PROVIDERS[provider]['name']}[/dim]\n")

    if provider == "deepseek":
        # 1. 验证 Key
        with console.status("验证 Key..."):
            verify = deepseek_verify_key()

        if verify.get("valid"):
            console.print(Panel(
                f"[green]Key 有效[/green]\n"
                f"测试模型: {verify.get('model', 'N/A')}\n"
                f"测试消耗: {verify.get('total_tokens', 0)} tokens",
                title="DeepSeek API",
                border_style="green",
            ))
        else:
            console.print(Panel(
                f"[red]{verify.get('error', '未知错误')}[/red]",
                title="DeepSeek API",
                border_style="red",
            ))
            return

        # 2. 查余额
        with console.status("查询余额..."):
            balance = deepseek_check_balance()

        if balance.get("status") == "ok":
            data = balance.get("balance", {})
            console.print()
            if isinstance(data, dict) and "balance_infos" in data:
                # 格式化显示余额
                table = Table(title="DeepSeek 账户余额", box=box.ROUNDED)
                table.add_column("项目", style="cyan")
                table.add_column("数值", style="white")

                table.add_row("状态", "[green]可用[/green]" if data.get("is_available") else "[red]不可用[/red]")

                for info in data.get("balance_infos", []):
                    currency = info.get("currency", "N/A")
                    total = info.get("total_balance", "0")
                    granted = info.get("granted_balance", "0")
                    topped_up = info.get("topped_up_balance", "0")
                    table.add_row("币种", currency)
                    table.add_row("总余额", f"[bold green]{total}[/bold green]")
                    table.add_row("赠送余额", granted)
                    table.add_row("充值余额", f"[bold yellow]{topped_up}[/bold yellow]")

                console.print(table)
            elif isinstance(data, dict) and "note" not in data:
                # 通用余额显示
                table = Table(title="DeepSeek 账户余额", box=box.ROUNDED)
                table.add_column("项目", style="cyan")
                table.add_column("数值", style="white")
                for k, v in data.items():
                    if not k.startswith("_"):
                        table.add_row(str(k), str(v))
                console.print(table)
            else:
                console.print(f"[yellow]余额信息: {data}[/yellow]")

        # 3. 本地历史
        console.print()
        summary = get_summary(7)
        print_usage_summary(summary)

    elif provider == "anthropic":
        with console.status("验证 Key..."):
            verify = anthropic_verify_key()

        if verify.get("valid"):
            console.print(Panel(
                f"[green]Key 有效[/green]\n"
                f"测试模型: {verify.get('model', 'N/A')}\n"
                f"测试消耗: {verify.get('input_tokens', 0)} + {verify.get('output_tokens', 0)} tokens",
                title="Anthropic API",
                border_style="green",
            ))
            console.print()
            console.print(
                "[dim]详细用量请访问: https://console.anthropic.com[/dim]"
            )
            console.print()
            summary = get_summary(7)
            print_usage_summary(summary)
        else:
            console.print(Panel(
                f"[red]{verify.get('error', '未知错误')}[/red]",
                title="Anthropic API",
                border_style="red",
            ))


@cli.command()
@click.option("-d", "--days", default=7, help="查询最近 N 天 (默认 7)")
def history(days: int):
    """查看本地用量历史"""
    summary = get_summary(days)
    print_usage_summary(summary)
    console.print()
    records = get_history(days)
    print_history(records)


@cli.command()
@click.option("-i", "--input-tokens", type=int, required=True, help="输入 Token 数")
@click.option("-o", "--output-tokens", type=int, required=True, help="输出 Token 数")
@click.option("-m", "--model", default="deepseek-chat", help="模型名称")
@click.option("-c", "--cost", type=float, default=0.0, help="费用 (USD)")
@click.option("-n", "--note", default="", help="备注")
def log(input_tokens: int, output_tokens: int, model: str, cost: float, note: str):
    """手动记录一条用量"""
    add_usage(input_tokens, output_tokens, model, cost, "manual", note)
    total = input_tokens + output_tokens
    console.print(
        f"[green]已记录:[/green] "
        f"{input_tokens:,} + {output_tokens:,} = [bold]{total:,}[/bold] tokens "
        f"({model})"
    )


@cli.command()
@click.option("-o", "--output", default="usage_export.csv", help="导出路径")
def export(output: str):
    """导出用量记录为 CSV"""
    path = export_csv(output)
    console.print(f"[green]已导出到: {path}[/green]")


@cli.command()
@click.confirmation_option(prompt="确认清除所有历史记录？")
def clear():
    """清除所有本地历史记录"""
    count = clear_history()
    console.print(f"[yellow]已清除 {count} 条记录[/yellow]")


@cli.command()
@click.option("-i", "--interval", default=30, help="刷新间隔（秒）")
def dashboard(interval: int):
    """实时用量仪表盘"""
    console.clear()
    console.print("[bold cyan]Token Monitor Dashboard[/bold cyan]", justify="center")
    console.print("[dim]按 Ctrl+C 退出[/dim]\n", justify="center")

    try:
        with Live(refresh_per_second=1, screen=True) as live:
            while True:
                summary = get_summary(7)
                layout = make_dashboard(summary)
                live.update(layout)
                time.sleep(interval)
    except KeyboardInterrupt:
        console.print("\n[yellow]已退出仪表盘[/yellow]")


if __name__ == "__main__":
    cli()
