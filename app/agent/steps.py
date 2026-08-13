"""
Agent pipeline steps - each step is a function that takes context and returns updated context.
"""
import json
import os
import requests
from urllib.parse import urlparse
from app.agent.ai_client import AIClient
from app.agent.splunk_client import SplunkClient
from app.agent.spl_safety import check_spl_safety, sanitize_spl
from app.config import AppConfig, time_range_to_earliest

# Path to SPL field reference document
_SPL_REF_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "spl_field_reference.md")


def _ai_meta(result):
    """Extract LLM metadata (prompts, reasoning, usage) from an AI client result."""
    return {
        "_prompts": result.get("messages", []),
        "_reasoning": result.get("reasoning_content", ""),
        "_raw_response": result.get("content", ""),
        "_usage": result.get("usage", {}),
    }


def step_planning(project, ai_client):
    """
    Step 1: Task Understanding - Analyze keywords and generate hunting plan.
    """
    keywords = project.keywords
    mode = project.mode

    if mode == "random":
        prompt = """你是一个SOC威胁狩猎分析师。请自主选择一个当前值得关注的威胁话题进行狩猎。
你可以选择：
- 近期活跃的APT组织
- 新发现的漏洞利用
- 流行恶意软件家族
- 行业针对性攻击

请以JSON格式返回：
{
    "topic": "选择的威胁话题",
    "threat_type": "类型：APT组织/漏洞/恶意软件/攻击活动/行业威胁",
    "description": "威胁描述",
    "hunting_goals": ["狩猎目标1", "狩猎目标2"],
    "key_questions": ["需要回答的关键问题1", "关键问题2"],
    "expected_ioc_types": ["预期IOC类型：ip/domain/hash等"]
}"""
    else:
        prompt = f"""你是一个SOC威胁狩猎分析师。请分析以下关键词并制定狩猎计划。

关键词：{keywords}

请判断关键词类型并制定计划，以JSON格式返回：
{{
    "topic": "威胁话题总结",
    "threat_type": "类型：CVE/威胁组织/恶意软件/攻击事件/TTP/行业威胁",
    "description": "威胁描述和分析",
    "hunting_goals": ["具体狩猎目标1", "目标2"],
    "key_questions": ["需要回答的关键问题1", "关键问题2"],
    "expected_ioc_types": ["预期IOC类型：ip/domain/hash等"],
    "related_keywords": ["相关搜索关键词扩展"]
}}"""

    messages = [{"role": "user", "content": prompt}]
    result = ai_client.chat_json(messages, enable_web_search=False, temperature=0.5)

    return {
        "plan": result["data"],
        "detail": f"已分析关键词，识别为 {result['data'].get('threat_type', '未知')} 类型威胁 / Keywords analyzed, identified as {result['data'].get('threat_type', 'unknown')} threat",
        **_ai_meta(result),
    }


def _fetch_page_text(url, timeout=15):
    """Fetch a web page and extract its text content."""
    try:
        resp = requests.get(url, timeout=timeout, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        })
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or "utf-8"
        try:
            from lxml import html as lxml_html
            tree = lxml_html.fromstring(resp.content)
            for tag in tree.iter("script", "style", "nav", "footer", "header"):
                tag.getparent().remove(tag)
            text = tree.text_content()
        except ImportError:
            import re
            text = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", resp.text, flags=re.DOTALL | re.IGNORECASE)
            text = re.sub(r"<[^>]+>", " ", text)
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        return "\n".join(lines)[:15000]
    except Exception as e:
        print(f"[FetchPage] Failed to fetch {url}: {e}")
        return ""


def step_web_search(project, ai_client, plan):
    """
    Step 2: Intelligence Search - Use DashScope web search to gather threat intelligence.
    DashScope search works but doesn't expose real URLs to the caller.
    We focus on extracting real IOC/TTP data from the search-backed response.
    """
    topic = plan.get("topic", project.keywords)
    threat_type = plan.get("threat_type", "")
    related = plan.get("related_keywords", [])

    search_queries = []
    if project.mode == "random":
        search_queries = [
            f"{topic} latest IOC indicators IP domain hash 2024 2025 2026",
            f"{topic} MITRE ATT&CK techniques malware tools",
            f"{topic} C2 infrastructure attack chain samples",
        ]
    else:
        search_queries = [
            f"{project.keywords} IOC IP domain hash malware indicators",
            f"{topic} C2 server malware tools attack techniques",
            f"{topic} ATT&CK techniques filenames CVE exploit",
        ]
        if threat_type == "CVE":
            search_queries.append(f"{topic} CVE exploit proof of concept indicators")
        if related:
            search_queries.append(" ".join(related[:3]) + " IOC threat intelligence")

    combined_intelligence = ""
    all_prompts = []
    all_reasoning = []
    all_usage = []

    for query in search_queries:
        messages = [
            {
                "role": "user",
                "content": f"""联网搜索："{query}"

请从搜索结果中逐一提取并列出以下具体信息。如果搜索结果中没有某类信息，请明确标注"搜索结果中未提及"，绝对不要编造。

请以JSON格式返回：
{{
    "ip_addresses": ["搜索结果中明确提到的IP地址列表，没有则返回空数组[]"],
    "domains": ["搜索结果中明确提到的域名列表，没有则返回空数组[]"],
    "file_hashes": ["搜索结果中明确提到的文件哈希(MD5/SHA1/SHA256)，没有则返回空数组[]"],
    "malware_names": ["搜索结果中提到的恶意软件/工具名称"],
    "attack_techniques": ["搜索结果中提到的ATT&CK编号或攻击技术名称"],
    "file_names_paths": ["搜索结果中提到的具体文件名和路径"],
    "cve_ids": ["搜索结果中提到的CVE编号"],
    "attack_details": "搜索结果中关于攻击手法的详细描述"
}}

重要规则：
- 每一项必须是搜索结果中实际出现的，绝对不要凭知识编造
- 如果搜索结果中没有IP地址，ip_addresses就是空数组[]
- 如果搜索结果中没有文件哈希，file_hashes就是空数组[]
- 宁可返回空也不要编造""",
            }
        ]
        result = ai_client.chat_json(
            messages, enable_web_search=True, temperature=0.2, max_tokens=8192
        )
        data = result["data"]

        # Build intelligence text from structured IOC data
        parts = [f"--- 搜索: {query} ---"]
        for field, label in [
            ("ip_addresses", "IP地址"), ("domains", "域名"), ("file_hashes", "文件哈希"),
            ("malware_names", "恶意软件/工具"), ("attack_techniques", "攻击技术"),
            ("file_names_paths", "文件名/路径"), ("cve_ids", "CVE漏洞"),
        ]:
            values = data.get(field, [])
            if isinstance(values, list) and values:
                parts.append(f"{label}: {', '.join(str(v) for v in values)}")
            elif isinstance(values, str) and values:
                parts.append(f"{label}: {values}")

        attack_details = data.get("attack_details", "")
        if attack_details:
            parts.append(f"攻击详情: {attack_details}")

        combined_intelligence += "\n\n" + "\n".join(parts)

        all_prompts.extend(result.get("messages", []))
        if result.get("reasoning_content"):
            all_reasoning.append(result["reasoning_content"])
        all_usage.append(result.get("usage", {}))

    if not combined_intelligence.strip():
        combined_intelligence = "搜索未返回与该威胁相关的具体IOC数据"

    detail = f"情报搜索完成，已提取IOC数据 / Intel search completed, IOC data extracted"

    return {
        "sources": [],  # URLs from DashScope are unreliable, skip them
        "raw_intelligence": combined_intelligence.strip(),
        "detail": detail,
        "_prompts": all_prompts,
        "_reasoning": "\n\n---\n\n".join(all_reasoning) if all_reasoning else "",
        "_raw_response": "",
        "_usage": {"total_tokens": sum(u.get("total_tokens", 0) for u in all_usage), "calls": len(all_usage)},
    }


def step_ioc_extraction(project, ai_client, plan, intel):
    """
    Step 3: IOC/TTP Extraction - Extract structured IOCs from intelligence.
    """
    raw_intel = intel.get("raw_intelligence", "")
    topic = plan.get("topic", project.keywords)

    prompt = f"""从以下威胁情报中提取所有IOC（危害指标）和TTP（战术技术程序）。

威胁话题：{topic}
情报内容：
{raw_intel[:6000]}

请提取并以JSON格式返回：
{{
    "iocs": [
        {{
            "type": "类型：ip/domain/url/hash/email/useragent/registry/filepath/process/cmdline/technique",
            "value": "IOC值",
            "confidence": "置信度：high/medium/low",
            "description": "简短描述"
        }}
    ],
    "ttps": [
        {{
            "technique_id": "ATT&CK编号如T1059",
            "technique_name": "技术名称",
            "description": "行为描述，可用于生成SPL查询",
            "tactic": "战术阶段"
        }}
    ],
    "behavioral_descriptions": [
        "可用于搜索的行为特征描述1",
        "行为特征描述2"
    ]
}}

严格规则：
- 只提取上方情报内容中明确提到的IOC和TTP
- 如果情报中没有IP地址，iocs中就不要包含type为ip的条目
- 如果情报中没有域名，iocs中就不要包含type为domain的条目
- 如果情报中没有文件哈希，iocs中就不要包含type为hash的条目
- 绝对不要凭你自己的知识编造IOC值
- 如果某类IOC在情报中不存在，宁可返回空也不要编造
- IP 地址格式必须正确（如 1.2.3.4）
- 域名不要包含 http/https 前缀
- hash 必须是真实的 MD5/SHA1/SHA256 值（长度分别为32/40/64个十六进制字符）
- technique 必须使用真实的 ATT&CK 技术ID"""

    messages = [{"role": "user", "content": prompt}]
    result = ai_client.chat_json(messages, enable_web_search=False, temperature=0.2)
    data = result["data"]

    iocs = data.get("iocs", [])
    ttps = data.get("ttps", [])
    behaviors = data.get("behavioral_descriptions", [])

    # Add TTPs as IOC entries too
    for ttp in ttps:
        iocs.append(
            {
                "type": "technique",
                "value": ttp.get("technique_id", ""),
                "confidence": "medium",
                "description": f"{ttp.get('technique_name', '')}: {ttp.get('description', '')}",
            }
        )

    return {
        "iocs": iocs,
        "ttps": ttps,
        "behaviors": behaviors,
        "detail": f"提取完成：{len(iocs)} 个 IOC，{len(ttps)} 个 TTP / Extracted: {len(iocs)} IOCs, {len(ttps)} TTPs",
        **_ai_meta(result),
    }


def _load_spl_reference():
    """Load SPL field reference document."""
    try:
        with open(_SPL_REF_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        return ""


def step_spl_generation(project, ai_client, plan, ioc_data, intel):
    """
    Step 4: SPL Generation - Generate Splunk search queries based on IOCs and TTPs.
    """
    iocs = ioc_data.get("iocs", [])
    ttps = ioc_data.get("ttps", [])
    behaviors = ioc_data.get("behaviors", [])
    topic = plan.get("topic", project.keywords)
    index = project.splunk_index
    time_range = project.time_range

    # Load SPL field reference
    spl_reference = _load_spl_reference()

    # Group IOCs by type for efficient querying
    ioc_groups = {}
    for ioc in iocs:
        t = ioc.get("type", "unknown")
        if t not in ioc_groups:
            ioc_groups[t] = []
        ioc_groups[t].append(ioc.get("value", ""))

    prompt = f"""你是一个Splunk SPL专家。请根据以下威胁情报生成用于威胁狩猎的SPL查询语句。

威胁话题：{topic}
Splunk Index：{index}
时间范围：最近 {time_range}

===== 可用数据源和字段参考（必须严格遵守）=====
{spl_reference}
===== 字段参考结束 =====

提取的IOC：
{json.dumps(ioc_groups, indent=2, ensure_ascii=False)}

提取的TTP：
{json.dumps(ttps, indent=2, ensure_ascii=False)}

行为特征：
{json.dumps(behaviors, indent=2, ensure_ascii=False)}

请生成多种类型的SPL查询，覆盖不同数据源，以JSON格式返回：
{{
    "queries": [
        {{
            "purpose": "查询目的（如：DNS域名匹配、网络连接检测等）",
            "spl": "完整的SPL语句（不要加 | head 限制）",
            "data_source": "数据源（必须使用上方参考文档中的 sourcetype，如 aegis-log-network / aegis-log-process / aegis-log-dns-query）",
            "risk_note": "风险说明",
            "false_positive": "可能的误报来源",
            "priority": "优先级：high/medium/low"
        }}
    ]
}}

要求：
1. 为每类IOC生成至少1条专用SPL
2. 每条SPL必须使用上方参考文档中的正确sourcetype（如 sourcetype=aegis-log-network、sourcetype=aegis-log-process、sourcetype=aegis-log-dns-query）
3. 只使用参考文档中列出的字段名，不要编造字段名
4. 不要读取_raw字段，只使用已提取的字段
5. 使用 stats, table 等命令格式化输出
6. 每条SPL要完整可执行
7. 生成6-10条SPL"""

    messages = [{"role": "user", "content": prompt}]
    result = ai_client.chat_json(messages, enable_web_search=False, temperature=0.3, max_tokens=8192)
    data = result["data"]

    queries = data.get("queries", [])

    # Safety check each SPL
    safe_queries = []
    for q in queries:
        spl = sanitize_spl(q.get("spl", ""))
        is_safe, issues = check_spl_safety(spl)
        q["spl"] = spl
        q["is_safe"] = is_safe
        q["safety_issues"] = issues
        if is_safe:
            safe_queries.append(q)

    return {
        "queries": safe_queries,
        "total_generated": len(queries),
        "total_safe": len(safe_queries),
        "detail": f"生成 {len(queries)} 条 SPL，其中 {len(safe_queries)} 条通过安全检查 / Generated {len(queries)} SPL, {len(safe_queries)} passed safety check",
        **_ai_meta(result),
    }


def step_spl_execution(project, spl_data, splunk_client, approved_spl_ids=None):
    """
    Step 5: SPL Execution - Run approved SPL queries against Splunk.

    If spl_mode is 'manual', only execute approved queries.
    If spl_mode is 'auto', execute all safe queries.
    """
    queries = spl_data.get("queries", [])
    earliest = time_range_to_earliest(project.time_range)
    index = project.splunk_index

    # Debug logging
    print(f"[SPL_EXEC] approved_spl_ids={approved_spl_ids} (type={type(approved_spl_ids).__name__})")
    print(f"[SPL_EXEC] queries count={len(queries)}, mode={project.spl_mode}")

    results = []
    for i, q in enumerate(queries):
        if not q.get("is_safe", True):
            continue

        query_result = {
            "id": q.get("id"),
            "purpose": q.get("purpose", ""),
            "spl": q.get("spl", ""),
            "status": "pending",
            "result_count": 0,
            "results": [],
            "info": {},
            "error": "",
        }

        # In manual mode, check if this query was approved (by DB id, not position)
        if project.spl_mode == "manual" and approved_spl_ids is not None:
            query_db_id = q.get("id")
            if query_db_id is not None and query_db_id not in approved_spl_ids:
                print(f"[SPL_EXEC] query {i} (db_id={query_db_id}): NOT approved, skipping")
                query_result["status"] = "skipped"
                results.append(query_result)
                continue
            elif query_db_id is not None:
                print(f"[SPL_EXEC] query {i} (db_id={query_db_id}): approved, executing")
            else:
                # No db_id available (initial pipeline run), use position as fallback
                if i not in approved_spl_ids:
                    query_result["status"] = "skipped"
                    results.append(query_result)
                    continue

        # Execute
        exec_result = splunk_client.execute_search(
            q["spl"], earliest=earliest, index=index
        )

        query_result["status"] = "completed" if exec_result["success"] else "failed"
        query_result["result_count"] = len(exec_result.get("results", []))
        query_result["results"] = exec_result.get("results", [])[:50]  # Cap stored results
        query_result["info"] = exec_result.get("info", {})
        query_result["error"] = exec_result.get("error", "")

        results.append(query_result)

    hit_count = sum(1 for r in results if r["result_count"] > 0)
    total_executed = sum(1 for r in results if r["status"] == "completed")

    return {
        "results": results,
        "total_executed": total_executed,
        "hit_count": hit_count,
        "detail": f"执行 {total_executed} 条查询，{hit_count} 条发现匹配结果 / Executed {total_executed} queries, {hit_count} with matches",
    }


def step_result_analysis(project, ai_client, plan, ioc_data, spl_results):
    """
    Step 6: Result Analysis - Analyze Splunk search results.
    """
    topic = plan.get("topic", project.keywords)
    results = spl_results.get("results", [])
    hit_count = sum(1 for r in results if r.get("result_count", 0) > 0)

    # When 0 hits, skip LLM call and return clean no-findings result
    if hit_count == 0:
        executed = sum(1 for r in results if r.get("status") == "completed")
        return {
            "analysis": {
                "findings": [],
                "timeline": [],
                "summary": f"本次针对 {topic} 的威胁狩猎共执行了 {executed} 条 SPL 查询，所有查询均未返回匹配结果。当前环境在设定的时间窗口内未发现与该威胁相关的活动迹象。",
                "risk_level": "low",
                "total_hits": 0,
                "coverage_assessment": "查询覆盖了可用的数据源，但未发现匹配事件。建议扩大时间窗口或补充更多数据源进行深入排查。",
            },
            "detail": f"分析完成：0 个发现（{executed} 条查询均无命中），风险等级 low / Analysis done: 0 findings ({executed} queries, no hits), risk level low",
            "_prompts": [],
            "_reasoning": "",
            "_raw_response": "",
            "_usage": {},
        }

    # Prepare summary of results for AI
    result_summaries = []
    for r in results:
        if r["status"] == "completed" and r["result_count"] > 0:
            result_summaries.append(
                {
                    "purpose": r["purpose"],
                    "spl": r["spl"],
                    "result_count": r["result_count"],
                    "sample_results": r["results"][:10],
                }
            )
        elif r["status"] == "completed":
            result_summaries.append(
                {
                    "purpose": r["purpose"],
                    "spl": r["spl"],
                    "result_count": 0,
                    "note": "无匹配结果",
                }
            )

    prompt = f"""分析以下威胁狩猎的Splunk查询结果。

威胁话题：{topic}
关键词：{project.keywords}

查询结果摘要：
{json.dumps(result_summaries, indent=2, ensure_ascii=False)[:5000]}

提取的IOC：
{json.dumps(ioc_data.get('iocs', [])[:20], indent=2, ensure_ascii=False)}

请分析并以JSON格式返回：
{{
    "findings": [
        {{
            "title": "发现标题",
            "severity": "严重程度：critical/high/medium/low/info",
            "description": "详细描述",
            "affected_hosts": ["受影响主机"],
            "affected_users": ["受影响用户"],
            "ioc_matched": "命中的IOC",
            "evidence": "证据摘要",
            "recommended_action": "建议动作"
        }}
    ],
    "timeline": [
        {{
            "time": "时间",
            "event": "事件描述"
        }}
    ],
    "summary": "整体分析总结",
    "risk_level": "整体风险等级：critical/high/medium/low",
    "total_hits": "总命中数",
    "coverage_assessment": "搜索覆盖度评估"
}}

重要规则：
- findings 只能包含有实际命中结果（result_count > 0）的发现
- 如果所有查询都没有命中结果，findings 必须返回空数组 []
- 不要把"未发现威胁"作为一个 finding 返回

注意：
- 即使没有命中结果也要分析（说明环境中可能未受影响或数据源不足）
- 对每条查询的无结果情况也要记录"""

    messages = [{"role": "user", "content": prompt}]
    result = ai_client.chat_json(messages, enable_web_search=False, temperature=0.3)

    return {
        "analysis": result["data"],
        "detail": f"分析完成：{len(result['data'].get('findings', []))} 个发现，风险等级 {result['data'].get('risk_level', 'unknown')} / Analysis done: {len(result['data'].get('findings', []))} findings, risk level {result['data'].get('risk_level', 'unknown')}",
        **_ai_meta(result),
    }


def step_report_generation(project, ai_client, plan, intel, ioc_data, spl_data, spl_results, analysis):
    """
    Step 7: Report Generation - Generate a comprehensive hunting report.
    """
    sources = intel.get("sources", [])
    iocs = ioc_data.get("iocs", [])
    ttps = ioc_data.get("ttps", [])
    queries = spl_data.get("queries", [])
    results = spl_results.get("results", [])
    findings = analysis.get("findings", [])
    risk_level = analysis.get("risk_level", "unknown")
    summary = analysis.get("summary", "")

    # Build sources text
    sources_text = "\n".join(
        [f"- [{s.get('title', '')}]({s.get('url', '')}) - {s.get('summary', '')}" for s in sources]
    )

    # Build IOC text
    ioc_text = "\n".join([f"- **{i.get('type', '')}**: `{i.get('value', '')}` ({i.get('confidence', '')})" for i in iocs[:30]])

    # Build SPL text
    spl_text = "\n".join(
        [f"**{q.get('purpose', '')}**\n```spl\n{q.get('spl', '')}\n```\n数据源：{q.get('data_source', '')}" for q in queries]
    )

    # Build results text
    results_text = ""
    for r in results:
        status_emoji = "✅" if r.get("result_count", 0) > 0 else "⬜"
        results_text += f"\n{status_emoji} **{r.get('purpose', '')}**: {r.get('result_count', 0)} 条结果\n"
        if r.get("error"):
            results_text += f"  ⚠️ 错误: {r['error']}\n"

    prompt = f"""请生成一份完整的威胁狩猎报告（Markdown格式）。

# 狩猎信息
- 话题：{plan.get('topic', '')}
- 关键词：{project.keywords}
- 威胁类型：{plan.get('threat_type', '')}
- 时间范围：{project.time_range}
- Splunk Index：{project.splunk_index}

# 情报来源
{sources_text}

# 提取的 IOC
{ioc_text}

# TTP
{json.dumps(ttps, indent=2, ensure_ascii=False)}

# 生成的 SPL 查询
{spl_text}

# Splunk 查询结果
{results_text}

# 分析发现
{json.dumps(findings, indent=2, ensure_ascii=False)}

# 风险等级：{risk_level}
# 总结：{summary}

请生成一份专业的Markdown格式威胁狩猎报告，包含以下章节：
1. 报告标题和概述
2. 狩猎目标
3. 情报摘要（含来源引用）
4. IOC/TTP 列表
5. 查询方法和SPL
6. Splunk查询结果
7. 发现和风险评估
8. 建议动作
9. 附录（所有IOC和SPL）

报告应该专业、清晰、可直接用于SOC团队分享。"""

    messages = [{"role": "user", "content": prompt}]
    result = ai_client.chat(messages, enable_web_search=False, temperature=0.4, max_tokens=8192)

    return {
        "report": result["content"],
        "detail": "报告生成完成 / Report generated",
        **_ai_meta(result),
    }
