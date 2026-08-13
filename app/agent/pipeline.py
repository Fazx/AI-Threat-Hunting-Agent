"""
Agent Pipeline Orchestrator - runs the full threat hunting pipeline.
"""
import json
import threading
import traceback
from datetime import datetime, timezone, timedelta

_bj_tz = timezone(timedelta(hours=8))

from app import db
from app.models import Project, AgentStep, IOC, SPLQuery, IntelSource, HuntReport
from app.agent.ai_client import AIClient
from app.agent.splunk_client import SplunkClient
from app.agent import steps


# Class-level stop events: project_id -> threading.Event
_stop_events = {}
_stop_lock = threading.Lock()


def request_stop(project_id):
    """Signal a running pipeline to stop."""
    with _stop_lock:
        evt = _stop_events.get(project_id)
        if evt:
            evt.set()
            return True
    return False


def is_stop_requested(project_id):
    """Check if stop has been requested for this project."""
    with _stop_lock:
        evt = _stop_events.get(project_id)
        return evt.is_set() if evt else False


class HuntingPipeline:
    """Orchestrates the full threat hunting pipeline."""

    def __init__(self, project_id, app_context):
        self.project_id = project_id
        self.app_context = app_context

    def _build_ai_meta(self, result):
        """Extract LLM thinking data from step result for storage."""
        return {
            "prompts": result.get("_prompts", []),
            "reasoning": result.get("_reasoning", ""),
            "model_response": result.get("_raw_response", ""),
            "usage": result.get("_usage", {}),
        }

    def run(self, approved_spl_ids=None):
        """
        Execute the full pipeline in a background thread context.
        Must be called within app context.
        """
        project = Project.query.get(self.project_id)
        if not project:
            return

        # Register stop event
        stop_event = threading.Event()
        with _stop_lock:
            _stop_events[self.project_id] = stop_event

        try:
            self._run_pipeline(project, approved_spl_ids, stop_event)
        finally:
            # Clean up stop event
            with _stop_lock:
                _stop_events.pop(self.project_id, None)

    def _run_pipeline(self, project, approved_spl_ids, stop_event):
        """Internal pipeline execution."""
        project.status = "running"
        project.error_message = ""
        db.session.commit()

        ai_client = AIClient()
        splunk_client = SplunkClient()

        context = {}
        step_defs = [
            ("Planning", self._run_planning, (project, ai_client)),
            ("WebSearch", self._run_web_search, (project, ai_client, context)),
            ("IOCExtraction", self._run_ioc_extraction, (project, ai_client, context)),
            ("SPLGeneration", self._run_spl_generation, (project, ai_client, context)),
            ("SplunkSearch", self._run_spl_execution, (project, context, splunk_client, approved_spl_ids)),
            ("ResultAnalysis", self._run_result_analysis, (project, ai_client, context)),
            ("Report", self._run_report, (project, ai_client, context)),
        ]

        for order, (step_name, step_fn, args) in enumerate(step_defs, start=1):
            # Check if stop was requested
            if stop_event.is_set():
                project.status = "stopped"
                project.error_message = f"用户手动停止（已完成 {order - 1} 个步骤）"
                project.updated_at = datetime.now(_bj_tz)
                # Mark this and remaining steps as skipped
                for remaining_order in range(order, len(step_defs) + 1):
                    remaining_name = step_defs[remaining_order - 1][0]
                    skip_step = AgentStep(
                        project_id=self.project_id,
                        step_order=remaining_order,
                        step_name=remaining_name,
                        status="skipped",
                        detail="用户手动停止",
                    )
                    db.session.add(skip_step)
                db.session.commit()
                return
            agent_step = AgentStep(
                project_id=self.project_id,
                step_order=order,
                step_name=step_name,
                status="running",
            )
            db.session.add(agent_step)
            db.session.commit()

            try:
                result = step_fn(*args)
                agent_step.input_data = json.dumps(
                    result.get("_input", {}), ensure_ascii=False, default=str
                )[:50000]
                agent_step.output_data = json.dumps(
                    result.get("_output", {}), ensure_ascii=False, default=str
                )[:50000]
                agent_step.detail = result.get("detail", "")
                agent_step.status = "success"
                db.session.commit()

                # Store context for next steps
                context[step_name] = result

                # In manual mode, pause after SPL generation for user approval
                if step_name == "SPLGeneration" and project.spl_mode == "manual":
                    project.status = "waiting_approval"
                    project.updated_at = datetime.now(_bj_tz)
                    db.session.commit()
                    return

            except Exception as e:
                agent_step.status = "failed"
                agent_step.detail = f"错误 / Error: {str(e)}"
                agent_step.output_data = json.dumps(
                    {"error": str(e), "traceback": traceback.format_exc()},
                    ensure_ascii=False,
                )
                db.session.commit()

                # Mark remaining steps as skipped
                for remaining_order in range(order + 1, len(step_defs) + 1):
                    remaining_name = step_defs[remaining_order - 1][0]
                    skip_step = AgentStep(
                        project_id=self.project_id,
                        step_order=remaining_order,
                        step_name=remaining_name,
                        status="skipped",
                        detail=f"因前序步骤 {step_name} 失败而跳过",
                    )
                    db.session.add(skip_step)
                db.session.commit()

                project.status = "failed"
                project.error_message = f"步骤 {step_name} 失败: {str(e)}"
                project.updated_at = datetime.now(_bj_tz)
                db.session.commit()
                return

        # All steps completed successfully
        project.status = "completed"
        project.updated_at = datetime.now(_bj_tz)
        db.session.commit()

    def _run_planning(self, project, ai_client):
        result = steps.step_planning(project, ai_client)
        result["_input"] = {"keywords": project.keywords, "mode": project.mode, "prompts": result.get("_prompts", [])}
        result["_output"] = {"plan": result.get("plan", {}), "reasoning": result.get("_reasoning", ""), "usage": result.get("_usage", {})}
        return result

    def _run_web_search(self, project, ai_client, context):
        plan = context.get("Planning", {}).get("plan", {})
        result = steps.step_web_search(project, ai_client, plan)

        # Save intel sources to DB
        for s in result.get("sources", []):
            src = IntelSource(
                project_id=self.project_id,
                title=s.get("title", ""),
                url=s.get("url", ""),
                summary=s.get("summary", ""),
                source_type=s.get("source_type", "web"),
            )
            db.session.add(src)
        db.session.commit()

        result["_input"] = {"plan": plan, "prompts": result.get("_prompts", [])}
        result["_output"] = {
            "source_count": len(result.get("sources", [])),
            "sources": result.get("sources", [])[:10],
            "reasoning": result.get("_reasoning", ""),
            "usage": result.get("_usage", {}),
        }
        return result

    def _run_ioc_extraction(self, project, ai_client, context):
        plan = context.get("Planning", {}).get("plan", {})
        intel = context.get("WebSearch", {})
        result = steps.step_ioc_extraction(project, ai_client, plan, intel)

        # Save IOCs to DB
        for ioc in result.get("iocs", []):
            ioc_entry = IOC(
                project_id=self.project_id,
                ioc_type=ioc.get("type", "unknown"),
                value=ioc.get("value", ""),
                source="",
                confidence=ioc.get("confidence", "medium"),
                description=ioc.get("description", ""),
            )
            db.session.add(ioc_entry)
        db.session.commit()

        result["_input"] = {"plan": plan, "source_count": len(intel.get("sources", [])), "prompts": result.get("_prompts", [])}
        result["_output"] = {
            "ioc_count": len(result.get("iocs", [])),
            "ttp_count": len(result.get("ttps", [])),
            "reasoning": result.get("_reasoning", ""),
            "usage": result.get("_usage", {}),
        }
        return result

    def _run_spl_generation(self, project, ai_client, context):
        plan = context.get("Planning", {}).get("plan", {})
        ioc_data = context.get("IOCExtraction", {})
        intel = context.get("WebSearch", {})
        result = steps.step_spl_generation(project, ai_client, plan, ioc_data, intel)

        # Save SPL queries to DB
        for q in result.get("queries", []):
            spl_entry = SPLQuery(
                project_id=self.project_id,
                purpose=q.get("purpose", ""),
                spl=q.get("spl", ""),
                data_source=q.get("data_source", ""),
                risk_note=q.get("risk_note", ""),
                false_positive=q.get("false_positive", ""),
                status="pending" if project.spl_mode == "manual" else "approved",
            )
            db.session.add(spl_entry)
        db.session.commit()

        result["_input"] = {
            "ioc_count": len(ioc_data.get("iocs", [])),
            "ttp_count": len(ioc_data.get("ttps", [])),
            "prompts": result.get("_prompts", []),
        }
        result["_output"] = {
            "total_generated": result.get("total_generated", 0),
            "total_safe": result.get("total_safe", 0),
            "queries": [
                {"purpose": q["purpose"], "spl": q["spl"][:200]}
                for q in result.get("queries", [])
            ],
            "reasoning": result.get("_reasoning", ""),
            "usage": result.get("_usage", {}),
        }
        return result

    def _run_spl_execution(self, project, context, splunk_client, approved_spl_ids):
        spl_data = context.get("SPLGeneration", {})

        if not splunk_client.is_configured():
            result = {
                "results": [],
                "total_executed": 0,
                "hit_count": 0,
                "detail": "Splunk 未配置，跳过搜索执行。请在系统设置中配置 Splunk 连接。",
            }
            result["_input"] = {"splunk_configured": False}
            result["_output"] = {"skipped": True}

            # Mark all SPL queries as skipped
            for q in SPLQuery.query.filter_by(project_id=self.project_id).all():
                q.status = "skipped"
            db.session.commit()
            return result

        result = steps.step_spl_execution(project, spl_data, splunk_client, approved_spl_ids)

        # Update SPL query statuses in DB (match by query ID)
        db_queries = SPLQuery.query.filter_by(project_id=self.project_id).all()
        result_by_id = {r.get("id"): r for r in result["results"] if r.get("id")}
        for db_q in db_queries:
            r = result_by_id.get(db_q.id)
            if r:
                db_q.status = r.get("status", "pending")
                db_q.result_count = r.get("result_count", 0)
                db_q.result_summary = json.dumps(
                    r.get("results", [])[:10], ensure_ascii=False, default=str
                )[:5000]
                db_q.raw_results = json.dumps(
                    r.get("results", []), ensure_ascii=False, default=str
                )[:20000]
                db_q.error_message = r.get("error", "")
        db.session.commit()

        result["_input"] = {"query_count": len(spl_data.get("queries", []))}
        result["_output"] = {
            "total_executed": result.get("total_executed", 0),
            "hit_count": result.get("hit_count", 0),
        }
        return result

    def _run_result_analysis(self, project, ai_client, context):
        plan = context.get("Planning", {}).get("plan", {})
        ioc_data = context.get("IOCExtraction", {})
        spl_results = context.get("SplunkSearch", {})
        result = steps.step_result_analysis(project, ai_client, plan, ioc_data, spl_results)

        result["_input"] = {
            "queries_executed": spl_results.get("total_executed", 0),
            "hit_count": spl_results.get("hit_count", 0),
            "prompts": result.get("_prompts", []),
        }
        result["_output"] = {
            "analysis": result.get("analysis", {}),
            "reasoning": result.get("_reasoning", ""),
            "usage": result.get("_usage", {}),
        }
        return result

    def _run_report(self, project, ai_client, context):
        plan = context.get("Planning", {}).get("plan", {})
        intel = context.get("WebSearch", {})
        ioc_data = context.get("IOCExtraction", {})
        spl_data = context.get("SPLGeneration", {})
        spl_results = context.get("SplunkSearch", {})
        analysis = context.get("ResultAnalysis", {}).get("analysis", {})

        result = steps.step_report_generation(
            project, ai_client, plan, intel, ioc_data, spl_data, spl_results, analysis
        )

        # Save report to DB
        report = HuntReport(
            project_id=self.project_id,
            content=result.get("report", ""),
        )
        db.session.add(report)
        db.session.commit()

        result["_input"] = {
            "findings_count": len(analysis.get("findings", [])),
            "risk_level": analysis.get("risk_level", "unknown"),
            "prompts": result.get("_prompts", []),
        }
        result["_output"] = {
            "report_length": len(result.get("report", "")),
            "reasoning": result.get("_reasoning", ""),
            "usage": result.get("_usage", {}),
        }
        return result


def run_pipeline_async(project_id, app, approved_spl_ids=None):
    """Launch the pipeline in a background thread."""

    def _run():
        with app.app_context():
            pipeline = HuntingPipeline(project_id, app)
            pipeline.run(approved_spl_ids=approved_spl_ids)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return thread


def run_spl_execution_async(project_id, app, approved_spl_ids):
    """
    Run only the SPL execution + analysis + report steps.
    Used in manual mode after user approves SPL queries.
    """

    def _run():
        with app.app_context():
            project = Project.query.get(project_id)
            if not project:
                return

            ai_client = AIClient()
            splunk_client = SplunkClient()

            # Rebuild context from DB
            plan_step = AgentStep.query.filter_by(
                project_id=project_id, step_name="Planning"
            ).first()
            search_step = AgentStep.query.filter_by(
                project_id=project_id, step_name="WebSearch"
            ).first()
            ioc_step = AgentStep.query.filter_by(
                project_id=project_id, step_name="IOCExtraction"
            ).first()
            spl_step = AgentStep.query.filter_by(
                project_id=project_id, step_name="SPLGeneration"
            ).first()

            context = {}
            if plan_step and plan_step.output_data:
                context["Planning"] = json.loads(plan_step.output_data)
            if search_step and search_step.output_data:
                context["WebSearch"] = json.loads(search_step.output_data)
                # Also reload sources from DB
                sources = IntelSource.query.filter_by(project_id=project_id).all()
                context["WebSearch"]["sources"] = [
                    {"title": s.title, "url": s.url, "summary": s.summary, "source_type": s.source_type}
                    for s in sources
                ]
            if ioc_step and ioc_step.output_data:
                context["IOCExtraction"] = json.loads(ioc_step.output_data)
                # Also reload IOCs from DB
                iocs = IOC.query.filter_by(project_id=project_id).all()
                context["IOCExtraction"]["iocs"] = [
                    {"type": i.ioc_type, "value": i.value, "confidence": i.confidence, "description": i.description}
                    for i in iocs
                ]
            if spl_step and spl_step.output_data:
                context["SPLGeneration"] = json.loads(spl_step.output_data)
                # Rebuild queries from DB
                db_queries = SPLQuery.query.filter_by(project_id=project_id).all()
                context["SPLGeneration"]["queries"] = [
                    {
                        "id": q.id,
                        "purpose": q.purpose,
                        "spl": q.spl,
                        "data_source": q.data_source,
                        "risk_note": q.risk_note,
                        "false_positive": q.false_positive,
                        "is_safe": True,
                    }
                    for q in db_queries
                ]

            pipeline = HuntingPipeline(project_id, app)

            # Execute remaining steps
            print(f"[PIPELINE] run_spl_execution_async: approved_spl_ids={approved_spl_ids}")
            print(f"[PIPELINE] context SPLGeneration queries count={len(context.get('SPLGeneration', {}).get('queries', []))}")
            remaining_steps = [
                ("SplunkSearch", 5, pipeline._run_spl_execution, (project, context, splunk_client, approved_spl_ids)),
                ("ResultAnalysis", 6, pipeline._run_result_analysis, (project, ai_client, context)),
                ("Report", 7, pipeline._run_report, (project, ai_client, context)),
            ]

            project.status = "running"
            db.session.commit()

            for step_name, order, step_fn, args in remaining_steps:
                agent_step = AgentStep(
                    project_id=project_id,
                    step_order=order,
                    step_name=step_name,
                    status="running",
                )
                db.session.add(agent_step)
                db.session.commit()

                try:
                    result = step_fn(*args)
                    agent_step.input_data = json.dumps(
                        result.get("_input", {}), ensure_ascii=False, default=str
                    )[:10000]
                    agent_step.output_data = json.dumps(
                        result.get("_output", {}), ensure_ascii=False, default=str
                    )[:50000]
                    agent_step.detail = result.get("detail", "")
                    agent_step.status = "success"
                    context[step_name] = result
                    db.session.commit()
                except Exception as e:
                    agent_step.status = "failed"
                    agent_step.detail = f"错误 / Error: {str(e)}"
                    agent_step.output_data = json.dumps(
                        {"error": str(e), "traceback": traceback.format_exc()},
                        ensure_ascii=False,
                    )
                    db.session.commit()
                    project.status = "failed"
                    project.error_message = f"步骤 {step_name} 失败: {str(e)}"
                    project.updated_at = datetime.now(_bj_tz)
                    db.session.commit()
                    return

            project.status = "completed"
            project.updated_at = datetime.now(_bj_tz)
            db.session.commit()

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return thread
