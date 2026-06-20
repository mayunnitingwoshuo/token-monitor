from setuptools import setup, find_packages

setup(
    name="token-monitor",
    version="0.1.0",
    description="监测 Claude / Anthropic API Token 用量的 CLI 工具",
    author="Token Monitor",
    packages=find_packages(),
    install_requires=[
        "click>=8.0.0",
        "rich>=13.0.0",
        "httpx>=0.25.0",
        "tiktoken>=0.5.0",
        "python-dotenv>=1.0.0",
    ],
    entry_points={
        "console_scripts": [
            "token-monitor=token_monitor.cli:cli",
        ],
    },
    python_requires=">=3.9",
)
