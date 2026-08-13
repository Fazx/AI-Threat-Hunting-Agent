from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app import db
from app.models import Setting
from app.agent.splunk_client import SplunkClient

settings_bp = Blueprint("settings", __name__)

# Keys whose values must never be sent to the browser in plaintext
SENSITIVE_KEYS = {"splunk_token", "ai_api_key"}
MASK = "••••••••"


@settings_bp.route("/settings")
def settings_page():
    """System settings page."""
    settings = {}
    for s in Setting.query.all():
        settings[s.key] = s.value
    # Replace sensitive values with a mask so the real secret never reaches the DOM
    for key in SENSITIVE_KEYS:
        if settings.get(key):
            settings[key] = MASK
    return render_template("settings.html", settings=settings)


@settings_bp.route("/settings/save", methods=["POST"])
def save_settings():
    """Save system settings."""
    keys = [
        "splunk_url",
        "splunk_token",
        "splunk_default_index",
        "splunk_verify_ssl",
        "ai_api_key",
        "ai_base_url",
        "ai_model",
        "default_time_range",
        "max_results",
        "max_search_seconds",
        "spl_blacklist",
    ]
    for key in keys:
        value = request.form.get(key, "")
        # If the user left a sensitive field unchanged (still shows the mask), keep the
        # existing secret in the database instead of overwriting it with the mask string.
        if key in SENSITIVE_KEYS and value == MASK:
            continue
        Setting.set(key, value)

    flash("设置已保存 / Settings saved", "success")
    return redirect(url_for("settings.settings_page"))


@settings_bp.route("/api/splunk/test", methods=["POST"])
def test_splunk():
    """Test Splunk connection."""
    # Temporarily update settings from request
    data = request.get_json() or {}
    if data.get("splunk_url"):
        Setting.set("splunk_url", data["splunk_url"])
    # Don't overwrite the stored token with the display mask
    if data.get("splunk_token") and data["splunk_token"] != MASK:
        Setting.set("splunk_token", data["splunk_token"])
    if data.get("splunk_verify_ssl") is not None:
        Setting.set("splunk_verify_ssl", str(data["splunk_verify_ssl"]).lower())

    client = SplunkClient()
    if not client.is_configured():
        return jsonify({"success": False, "message": "Splunk 连接信息未配置 / Splunk connection not configured"})

    ok, info = client.test_connection()
    return jsonify(
        {"success": ok, "message": f"连接成功 / Connected: {info}" if ok else f"连接失败 / Failed: {info}"}
    )
