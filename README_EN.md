# THagent - Threat Hunting AI Agent

**[中文](README.md)** | English

A Splunk-based AI threat hunting agent powered by any OpenAI-compatible LLM. It automatically searches threat intelligence, extracts IOC/TTP, generates and executes SPL queries, and produces hunting reports.

<img width="1314" height="835" alt="image" src="https://github.com/user-attachments/assets/15af5078-3a78-47d8-8212-4af001bf7827" />
<img width="857" height="835" alt="image" src="https://github.com/user-attachments/assets/0f63629d-a72f-427f-a53c-c47968c28555" />
<img width="855" height="835" alt="image" src="https://github.com/user-attachments/assets/9dccc08d-a4ed-4d9d-98a0-cbb9d0da8872" />


## Features

- 🎯 **Smart Hunting** — Keyword-driven and free-roam modes (AI picks trending threats)
- 🔍 **Intel Collection** — Automatic internet-wide threat intelligence search via AI web_search
- 🧬 **IOC/TTP Extraction** — Structured indicator extraction (IP, domain, hash, ATT&CK techniques, etc.)
- ⚙️ **SPL Generation** — Auto-generated Splunk queries with field reference assistance
- 💾 **Splunk Execution** — Query execution via REST API with manual approval or auto-run modes
- 📊 **Result Analysis** — AI-powered analysis with risk-level assessment
- 📋 **Report Generation** — Professional Markdown threat hunting reports
- 📥 **Report Export** — One-click Markdown report download
- 🛡️ **Safety Checks** — SPL command blacklist to prevent dangerous operations
- 🔄 **Real-time Tracking** — Live agent execution timeline with intermediate results in the web UI

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the Application

```bash
python run.py
```

Open http://localhost:5000

### 3. Configure

1. Go to the **Settings** page
2. Set your **API Key** (any OpenAI-compatible provider, e.g. [Alibaba Bailian](https://dashscope.console.aliyun.com/), [OpenAI](https://platform.openai.com/), [DeepSeek](https://platform.deepseek.com/))
3. Set the **API Base URL** (defaults to Alibaba Bailian; change it to match your provider)
4. Set the **Model Name** (e.g. `qwen-max`, `gpt-4o`, `deepseek-chat`)
5. Configure **Splunk Connection** (API URL + Token)
6. Optional settings:
   - Default Splunk Index
   - Default time range
   - SPL command blacklist
7. Click **Test Splunk Connection** to verify
8. Save settings

### 4. Start Hunting

1. Click **New Hunt**
2. Choose a hunting mode:
   - **Keyword** — Enter a CVE number, threat group, malware name, etc. (e.g. APT29, LockBit)
   - **Free Roam** — Let the AI pick a trending threat
3. Choose an SPL execution mode:
   - **Manual Approval** — Review and approve generated SPL before execution
   - **Auto Execute** — Run all generated SPL queries automatically
4. Optionally adjust the time range and Splunk index
5. Click **Start Hunting**

### 5. Review Results

- Watch the agent execution timeline in real time on the project detail page
- Browse generated IOCs, SPL queries, and search results
- Read and export the hunting report

## Tech Stack

- **Backend**: Flask + SQLAlchemy + SQLite
- **Frontend**: Jinja2 + vanilla CSS/JS (light theme)
- **AI**: OpenAI-compatible API (Bailian, OpenAI, DeepSeek, etc.; web_search support)
- **Search**: Splunk REST API

## Project Structure

```
THagent/
├── app/
│   ├── __init__.py          # Flask app factory
│   ├── config.py            # Runtime config (reads from DB)
│   ├── models.py            # Data models (Project, IOC, SPLQuery, etc.)
│   ├── routes/              # Web routes
│   │   ├── projects.py      # Project management
│   │   ├── hunting.py       # Hunting pipeline
│   │   └── settings.py      # System settings
│   ├── agent/               # AI Agent core
│   │   ├── ai_client.py     # AI API client (OpenAI-compatible)
│   │   ├── splunk_client.py # Splunk REST API client
│   │   ├── spl_safety.py    # SPL safety checks
│   │   ├── steps.py         # Pipeline steps
│   │   └── pipeline.py      # Pipeline orchestration
│   ├── templates/           # Jinja2 templates
│   ├── static/              # CSS/JS
│   └── data/                # Reference docs
├── run.py                   # Entry point
└── requirements.txt
```

## Pipeline Steps

1. **Planning** — Analyze keywords and generate a hunting plan
2. **Web Search** — Search public threat intelligence sources
3. **IOC/TTP Extraction** — Extract structured indicators from intelligence
4. **SPL Generation** — Generate Splunk search queries
5. **Splunk Search** — Execute queries (manual approval or auto)
6. **Result Analysis** — AI analyzes query results
7. **Report** — Generate a Markdown hunting report

## Configuration Reference

| Setting | Description | Default |
|---------|-------------|---------|
| splunk_url | Splunk API URL | - |
| splunk_token | Splunk auth token | - |
| splunk_default_index | Default search index | main |
| splunk_verify_ssl | Verify SSL certificates | false |
| ai_api_key | API Key (OpenAI-compatible) | - |
| ai_base_url | AI API Base URL | dashscope.aliyuncs.com/compatible-mode/v1 |
| ai_model | AI model name | qwen3.7-max |
| default_time_range | Default time range | 7d |
| max_results | Max search results | 1000 |
| max_search_seconds | Search timeout (seconds) | 86400 |
| spl_blacklist | SPL command blacklist | delete,outputlookup,collect... |
