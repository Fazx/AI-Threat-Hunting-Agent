from urllib.parse import quote

from flask import Blueprint, render_template, request, redirect, url_for, flash, Response
from app import db
from app.models import Project

projects_bp = Blueprint("projects", __name__)


@projects_bp.route("/")
def index():
    """Project list page."""
    projects = Project.query.order_by(Project.updated_at.desc()).all()
    return render_template("projects.html", projects=projects)


@projects_bp.route("/project/<int:project_id>")
def project_detail(project_id):
    """Project detail page with agent timeline."""
    project = Project.query.get_or_404(project_id)
    return render_template("project_detail.html", project=project)


@projects_bp.route("/project/<int:project_id>/delete", methods=["POST"])
def delete_project(project_id):
    """Delete a project and all related data."""
    project = Project.query.get_or_404(project_id)
    db.session.delete(project)
    db.session.commit()
    flash("项目已删除 / Project deleted", "success")
    return redirect(url_for("projects.index"))


@projects_bp.route("/project/<int:project_id>/export_report")
def export_report(project_id):
    """Export project report as Markdown file."""
    project = Project.query.get_or_404(project_id)

    if not project.report or not project.report.content:
        flash("暂无报告可导出 / No report available to export", "warning")
        return redirect(url_for("projects.project_detail", project_id=project_id))

    # Generate filename with project title and date
    filename = f"{project.title}_狩猎报告.md"
    encoded_filename = quote(filename)

    return Response(
        project.report.content,
        mimetype="text/markdown",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"},
    )
