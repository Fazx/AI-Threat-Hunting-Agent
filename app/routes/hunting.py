import json
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from app import db
from app.models import Project, AgentStep, SPLQuery, IOC, IntelSource, HuntReport
from app.agent.pipeline import run_pipeline_async, run_spl_execution_async, request_stop
from app.config import AppConfig

hunting_bp = Blueprint("hunting", __name__)


@hunting_bp.route("/hunt/new")
def new_hunt():
    """New hunting page."""
    return render_template("new_hunt.html")


@hunting_bp.route("/hunt/create", methods=["POST"])
def create_hunt():
    """Create a new hunting project and start the pipeline."""
    keywords = request.form.get("keywords", "").strip()
    mode = request.form.get("mode", "keyword")
    spl_mode = request.form.get("spl_mode", "manual")
    time_range = request.form.get("time_range", "7d")
    splunk_index = request.form.get("splunk_index", "").strip() or AppConfig.splunk_default_index()

    if mode == "keyword" and not keywords:
        flash("请输入狩猎关键词 / Please enter hunting keywords", "error")
        return redirect(url_for("hunting.new_hunt"))

    # Generate title
    if mode == "random":
        title = "自由狩猎 / Free Roam"
        keywords = "random hunt"
    else:
        title = keywords[:80]

    project = Project(
        title=title,
        keywords=keywords,
        mode=mode,
        spl_mode=spl_mode,
        time_range=time_range,
        splunk_index=splunk_index,
        status="running",
    )
    db.session.add(project)
    db.session.commit()

    # Check AI config
    if not AppConfig.ai_api_key():
        project.status = "failed"
        project.error_message = "AI API Key 未配置，请在系统设置中配置 / AI API Key not configured, please set it in Settings"
        db.session.commit()
        flash("AI API Key 未配置，请先在系统设置中配置 / AI API Key not configured", "error")
        return redirect(url_for("projects.project_detail", project_id=project.id))

    # Start pipeline in background
    run_pipeline_async(project.id, current_app._get_current_object())

    return redirect(url_for("projects.project_detail", project_id=project.id))


@hunting_bp.route("/api/project/<int:project_id>/status")
def project_status(project_id):
    """API endpoint for polling project status."""
    project = Project.query.get_or_404(project_id)

    steps_data = []
    for step in project.steps:
        steps_data.append(
            {
                "id": step.id,
                "step_order": step.step_order,
                "step_name": step.step_name,
                "display_name": step.display_name,
                "icon": step.icon,
                "status": step.status,
                "detail": step.detail,
                "created_at": step.created_at.isoformat() if step.created_at else "",
            }
        )

    return jsonify(
        {
            "project_id": project.id,
            "status": project.status,
            "title": project.title,
            "error_message": project.error_message,
            "steps": steps_data,
            "updated_at": project.updated_at.isoformat() if project.updated_at else "",
        }
    )


@hunting_bp.route("/api/project/<int:project_id>/steps/<int:step_id>/detail")
def step_detail(project_id, step_id):
    """Get detailed input/output for a specific agent step."""
    step = AgentStep.query.get_or_404(step_id)
    if step.project_id != project_id:
        return jsonify({"error": "Not found"}), 404

    input_data = {}
    output_data = {}
    try:
        input_data = json.loads(step.input_data) if step.input_data else {}
    except json.JSONDecodeError:
        input_data = {"raw": step.input_data}
    try:
        output_data = json.loads(step.output_data) if step.output_data else {}
    except json.JSONDecodeError:
        output_data = {"raw": step.output_data}

    return jsonify(
        {
            "id": step.id,
            "step_name": step.step_name,
            "display_name": step.display_name,
            "status": step.status,
            "detail": step.detail,
            "input_data": input_data,
            "output_data": output_data,
            "created_at": step.created_at.isoformat() if step.created_at else "",
        }
    )


@hunting_bp.route("/api/project/<int:project_id>/spl")
def project_spl(project_id):
    """Get SPL queries for a project."""
    project = Project.query.get_or_404(project_id)
    queries = SPLQuery.query.filter_by(project_id=project_id).all()

    return jsonify(
        {
            "spl_mode": project.spl_mode,
            "queries": [
                {
                    "id": q.id,
                    "purpose": q.purpose,
                    "spl": q.spl,
                    "data_source": q.data_source,
                    "risk_note": q.risk_note,
                    "false_positive": q.false_positive,
                    "status": q.status,
                    "result_count": q.result_count,
                    "result_summary": q.result_summary,
                    "error_message": q.error_message,
                }
                for q in queries
            ],
        }
    )


@hunting_bp.route("/api/project/<int:project_id>/spl/approve", methods=["POST"])
def approve_spl(project_id):
    """Approve SPL queries and execute them (manual mode)."""
    project = Project.query.get_or_404(project_id)
    data = request.get_json()
    approved_ids = data.get("approved_ids", [])

    print(f"[APPROVE] received approved_ids={approved_ids} (type={type(approved_ids).__name__})")

    if not approved_ids:
        return jsonify({"error": "未选择任何查询 / No queries selected"}), 400

    # Mark approved queries
    for q in SPLQuery.query.filter_by(project_id=project_id).all():
        if q.id in approved_ids:
            q.status = "approved"
            print(f"[APPROVE] query id={q.id} -> approved")
        else:
            q.status = "rejected"
            print(f"[APPROVE] query id={q.id} -> rejected")
    db.session.commit()

    # Run execution pipeline
    print(f"[APPROVE] starting run_spl_execution_async with approved_ids={approved_ids}")
    run_spl_execution_async(project.id, current_app._get_current_object(), approved_ids)

    return jsonify({"success": True, "message": "已批准并开始执行 / Approved and executing"})


@hunting_bp.route("/api/project/<int:project_id>/stop", methods=["POST"])
def stop_project(project_id):
    """Stop a running pipeline."""
    project = Project.query.get_or_404(project_id)
    if project.status not in ("running", "waiting_approval"):
        return jsonify({"error": "项目当前状态不允许停止 / Current project status does not allow stopping"}), 400

    stopped = request_stop(project_id)
    if not stopped:
        # No running pipeline found, force status change
        project.status = "stopped"
        project.error_message = "用户手动停止 / Manually stopped by user"
        db.session.commit()

    return jsonify({"success": True, "message": "已发送停止信号 / Stop signal sent"})


@hunting_bp.route("/api/project/<int:project_id>/restart", methods=["POST"])
def restart_project(project_id):
    """Restart a project by cleaning up all results and re-running the pipeline."""
    project = Project.query.get_or_404(project_id)

    # Stop if currently running
    if project.status in ("running", "waiting_approval"):
        request_stop(project_id)

    # Clean up all related data
    AgentStep.query.filter_by(project_id=project_id).delete()
    IOC.query.filter_by(project_id=project_id).delete()
    SPLQuery.query.filter_by(project_id=project_id).delete()
    IntelSource.query.filter_by(project_id=project_id).delete()
    HuntReport.query.filter_by(project_id=project_id).delete()

    # Reset project status
    project.status = "running"
    project.error_message = ""
    db.session.commit()

    # Re-run pipeline
    run_pipeline_async(project.id, current_app._get_current_object())

    return jsonify({"success": True, "message": "已重新开始执行 / Restarted"})


@hunting_bp.route("/api/project/<int:project_id>/iocs")
def project_iocs(project_id):
    """Get IOCs for a project."""
    iocs = IOC.query.filter_by(project_id=project_id).all()
    return jsonify(
        {
            "iocs": [
                {
                    "id": i.id,
                    "type": i.ioc_type,
                    "type_display": i.type_display,
                    "value": i.value,
                    "confidence": i.confidence,
                    "description": i.description,
                }
                for i in iocs
            ]
        }
    )


@hunting_bp.route("/api/project/<int:project_id>/sources")
def project_sources(project_id):
    """Get intelligence sources for a project."""
    sources = IntelSource.query.filter_by(project_id=project_id).all()
    return jsonify(
        {
            "sources": [
                {
                    "id": s.id,
                    "title": s.title,
                    "url": s.url,
                    "summary": s.summary,
                    "source_type": s.source_type,
                }
                for s in sources
            ]
        }
    )


@hunting_bp.route("/api/project/<int:project_id>/report")
def project_report(project_id):
    """Get the hunting report."""
    report = HuntReport.query.filter_by(project_id=project_id).first()
    if not report:
        return jsonify({"content": "", "exists": False})
    return jsonify({"content": report.content, "exists": True})
