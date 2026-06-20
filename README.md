# 🔢 Token Monitor

轻量级 CLI 工具，监测 **DeepSeek** / **Claude** API 的 Token 用量和费用。

## 功能

- **API 余额查询** — 查询 DeepSeek 账户余额 (CNY)
- **API Key 验证** — 验证 DeepSeek / Anthropic Key 是否有效
- **本地 Token 计数** — 使用 tiktoken 计算文本的 token 数量
- **费用估算** — 按模型定价估算调用成本
- **用量历史追踪** — 本地 SQLite 记录，支持趋势查看
- **实时仪表盘** — 终端内可视化展示用量

## 安装

```bash
pip install -r requirements.txt
```

## 配置

在项目根目录创建 `.env` 文件：

```
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxx
# 如有 Claude Key 也可同时配置
ANTHROPIC_API_KEY=sk-ant-xxxxx
```

## 使用

```bash
# 查询 DeepSeek 余额和用量
python -m token_monitor usage

# 验证 API Key
python -m token_monitor verify

# 计算文本 token 数
python -m token_monitor count "Hello, world!"

# 估算费用
python -m token_monitor estimate -i 10000 -o 3000 -m deepseek-chat

# 手动记录用量
python -m token_monitor log -i 5000 -o 2000 -m deepseek-chat

# 查看用量历史
python -m token_monitor history -d 30

# 更多命令
python -m token_monitor --help
```

## 支持的模型

| 模型 | 输入 (每M) | 输出 (每M) |
|------|-----------|-----------|
| deepseek-chat | $0.27 | $1.10 |
| deepseek-reasoner | $0.55 | $2.19 |
| claude-opus-4-8 | $15.00 | $75.00 |
| claude-sonnet-4-6 | $3.00 | $15.00 |
| claude-haiku-4-5 | $0.80 | $4.00 |
