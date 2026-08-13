# THagent - 威胁狩猎 AI Agent

[English](README_EN.md) | **中文**

基于 Splunk 的 AI 威胁狩猎代理，兼容 OpenAI 接口格式的大模型，自动搜索威胁情报、提取 IOC/TTP、生成并执行 SPL 查询、生成狩猎报告。

<img width="1471" height="854" alt="image" src="https://github.com/user-attachments/assets/a5fe767e-97ed-49c8-b491-59e6c8730213" />
<img width="829" height="854" alt="image" src="https://github.com/user-attachments/assets/442998b5-0286-4948-82a6-d25b6f591580" />
<img width="795" height="854" alt="image" src="https://github.com/user-attachments/assets/2988101a-36d7-4a4e-b59f-38fcd11764a0" />


## 功能

- 🎯 **智能狩猎**：支持指定关键词狩猎和自由狩猎模式（AI 自动选择热门威胁）
- 🔍 **情报收集**：自动搜索互联网公开威胁情报（基于 AI web_search）
- 🧬 **IOC/TTP 提取**：从情报中自动提取结构化威胁指标（IP、域名、哈希、ATT&CK 技术等）
- ⚙️ **SPL 生成**：自动生成 Splunk 查询语句，支持字段参考文档辅助
- 💾 **Splunk 执行**：通过 REST API 执行查询，支持人工确认或自动执行模式
- 📊 **结果分析**：AI 分析查询结果，评估风险等级
- 📋 **报告生成**：自动生成专业的 Markdown 威胁狩猎报告
- 📥 **报告导出**：支持一键导出 Markdown 格式报告文件
- 🛡️ **安全检查**：SPL 安全限制，防止危险命令（可配置黑名单）
- 🔄 **实时追踪**：Web 界面实时展示 Agent 执行轨迹和中间结果

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 启动应用

```bash
python run.py
```

访问 http://localhost:5000

### 3. 配置

1. 进入 **系统设置** 页面
2. 配置 **API Key**（任意 OpenAI 兼容接口的 API Key，如[阿里云百炼](https://dashscope.console.aliyun.com/)、[OpenAI](https://platform.openai.com/)、[DeepSeek](https://platform.deepseek.com/) 等）
3. 配置 **API Base URL**（默认为阿里云百炼，可根据所选模型修改）
4. 配置 **模型名称**（如 `qwen-max`、`gpt-4o`、`deepseek-chat` 等）
5. 配置 **Splunk 连接信息**（API 地址 + Token）
6. 可选配置：
   - 默认 Splunk Index
   - 默认时间范围
   - SPL 黑名单命令
7. 点击 **测试 Splunk 连接** 验证配置
8. 保存设置

### 4. 开始狩猎

1. 点击 **新建狩猎**
2. 选择狩猎模式：
   - **指定关键词**：输入 CVE 编号、威胁组织、恶意软件等（如 APT29、LockBit）
   - **自由狩猎**：让 AI 自动选择当前热门威胁
3. 选择 SPL 执行模式：
   - **人工确认**：生成 SPL 后需人工审批再执行
   - **自动执行**：生成 SPL 后自动执行所有查询
4. 可选配置时间范围和 Splunk Index
5. 点击 **开始狩猎**

### 5. 查看结果

- 在项目详情页实时查看 Agent 执行轨迹
- 查看生成的 IOC 列表、SPL 查询和结果
- 阅读和导出狩猎报告

## 技术栈

- **后端**: Flask + SQLAlchemy + SQLite
- **前端**: Jinja2 + 原生 CSS/JS（浅色主题）
- **AI**: OpenAI 兼容接口（支持百炼、OpenAI、DeepSeek 等，支持 web_search）
- **搜索**: Splunk REST API

## 项目结构

```
THagent/
├── app/
│   ├── __init__.py          # Flask 应用工厂
│   ├── config.py            # 运行时配置（从数据库读取）
│   ├── models.py            # 数据模型（Project, IOC, SPLQuery 等）
│   ├── routes/              # Web 路由
│   │   ├── projects.py      # 项目管理
│   │   ├── hunting.py       # 狩猎流程
│   │   └── settings.py      # 系统设置
│   ├── agent/               # AI Agent 核心
│   │   ├── ai_client.py     # AI API 封装（OpenAI 兼容）
│   │   ├── splunk_client.py # Splunk REST API
│   │   ├── spl_safety.py    # SPL 安全检查
│   │   ├── steps.py         # Pipeline 步骤
│   │   └── pipeline.py      # Pipeline 编排
│   ├── templates/           # Jinja2 模板
│   ├── static/              # CSS/JS
│   └── data/                # 参考文档
├── run.py                   # 启动入口
└── requirements.txt
```

## Pipeline 步骤

1. **任务理解 (Planning)**：分析关键词，生成狩猎计划
2. **情报搜索 (WebSearch)**：搜索公开威胁情报
3. **IOC/TTP 提取 (IOCExtraction)**：从情报中提取结构化指标
4. **SPL 生成 (SPLGeneration)**：生成 Splunk 查询语句
5. **Splunk 搜索 (SplunkSearch)**：执行查询（人工确认或自动）
6. **结果分析 (ResultAnalysis)**：AI 分析查询结果
7. **报告生成 (Report)**：生成 Markdown 格式报告

## 配置说明

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| splunk_url | Splunk API 地址 | - |
| splunk_token | Splunk 认证 Token | - |
| splunk_default_index | 默认搜索 Index | main |
| splunk_verify_ssl | 验证 SSL 证书 | false |
| ai_api_key | API Key（OpenAI 兼容格式） | - |
| ai_base_url | AI API Base URL | dashscope.aliyuncs.com/compatible-mode/v1 |
| ai_model | AI 模型名称 | qwen3.7-max |
| default_time_range | 默认时间范围 | 7d |
| max_results | 最大结果数 | 1000 |
| max_search_seconds | 搜索超时秒数 | 86400 |
| spl_blacklist | SPL 黑名单命令 | delete,outputlookup,collect... |
