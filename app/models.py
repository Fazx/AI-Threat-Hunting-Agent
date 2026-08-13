from datetime import datetime, timezone, timedelta

from app import db

_bj_tz = timezone(timedelta(hours=8))


def now_bj():
    return datetime.now(_bj_tz)


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(256), nullable=False)
    keywords = db.Column(db.String(512), default="")
    mode = db.Column(db.String(32), default="keyword")  # keyword / random
    spl_mode = db.Column(db.String(32), default="manual")  # auto / manual
    status = db.Column(
        db.String(32), default="created"
    )  # created / running / completed / failed
    time_range = db.Column(db.String(32), default="7d")
    splunk_index = db.Column(db.String(128), default="main")
    error_message = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=now_bj)
    updated_at = db.Column(db.DateTime, default=now_bj, onupdate=now_bj)

    # Relationships
    steps = db.relationship(
        "AgentStep", backref="project", order_by="AgentStep.step_order", cascade="all, delete-orphan"
    )
    iocs = db.relationship("IOC", backref="project", cascade="all, delete-orphan")
    spl_queries = db.relationship("SPLQuery", backref="project", cascade="all, delete-orphan")
    intel_sources = db.relationship("IntelSource", backref="project", cascade="all, delete-orphan")
    report = db.relationship(
        "HuntReport", backref="project", uselist=False, cascade="all, delete-orphan"
    )


class AgentStep(db.Model):
    __tablename__ = "agent_steps"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    step_order = db.Column(db.Integer, nullable=False)
    step_name = db.Column(db.String(64), nullable=False)
    # Planning / WebSearch / IOCExtraction / SPLGeneration / SplunkSearch / ResultAnalysis / Report
    status = db.Column(db.String(32), default="running")  # running / success / failed / skipped
    input_data = db.Column(db.Text, default="")
    output_data = db.Column(db.Text, default="")
    detail = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=now_bj)

    @property
    def display_name(self):
        names = {
            "Planning": "任务理解 / Planning",
            "WebSearch": "情报搜索 / Intel Search",
            "IOCExtraction": "IOC/TTP 提取 / IOC/TTP Extraction",
            "SPLGeneration": "SPL 生成 / SPL Generation",
            "SplunkSearch": "Splunk 搜索 / Splunk Search",
            "ResultAnalysis": "结果分析 / Result Analysis",
            "Report": "报告生成 / Report",
        }
        return names.get(self.step_name, self.step_name)

    @property
    def icon(self):
        icons = {
            "Planning": "🎯",
            "WebSearch": "🔍",
            "IOCExtraction": "🧬",
            "SPLGeneration": "⚙️",
            "SplunkSearch": "💾",
            "ResultAnalysis": "📊",
            "Report": "📋",
        }
        return icons.get(self.step_name, "📌")


class IOC(db.Model):
    __tablename__ = "iocs"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    ioc_type = db.Column(db.String(64), nullable=False)
    # ip / domain / url / hash / email / useragent / registry / filepath / process / cmdline / technique
    value = db.Column(db.Text, nullable=False)
    source = db.Column(db.String(512), default="")
    confidence = db.Column(db.String(32), default="medium")  # high / medium / low
    description = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=now_bj)

    @property
    def type_display(self):
        names = {
            "ip": "IP 地址 / IP",
            "domain": "域名 / Domain",
            "url": "URL",
            "hash": "文件哈希 / File Hash",
            "email": "邮箱 / Email",
            "useragent": "User-Agent",
            "registry": "注册表 / Registry",
            "filepath": "文件路径 / File Path",
            "process": "进程名 / Process",
            "cmdline": "命令行 / Command Line",
            "technique": "ATT&CK 技术 / ATT&CK Technique",
        }
        return names.get(self.ioc_type, self.ioc_type)


class SPLQuery(db.Model):
    __tablename__ = "spl_queries"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    purpose = db.Column(db.String(256), default="")
    spl = db.Column(db.Text, nullable=False)
    data_source = db.Column(db.String(256), default="")
    risk_note = db.Column(db.Text, default="")
    false_positive = db.Column(db.Text, default="")
    status = db.Column(
        db.String(32), default="pending"
    )  # pending / approved / rejected / running / completed / failed
    result_count = db.Column(db.Integer, default=0)
    result_summary = db.Column(db.Text, default="")
    raw_results = db.Column(db.Text, default="")
    error_message = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=now_bj)


class IntelSource(db.Model):
    __tablename__ = "intel_sources"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    title = db.Column(db.String(512), default="")
    url = db.Column(db.String(1024), default="")
    summary = db.Column(db.Text, default="")
    source_type = db.Column(db.String(64), default="web")
    created_at = db.Column(db.DateTime, default=now_bj)


class HuntReport(db.Model):
    __tablename__ = "hunt_reports"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id"), nullable=False)
    content = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=now_bj)


class Setting(db.Model):
    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(128), unique=True, nullable=False)
    value = db.Column(db.Text, default="")

    @staticmethod
    def get(key, default=""):
        s = Setting.query.filter_by(key=key).first()
        return s.value if s else default

    @staticmethod
    def set(key, value):
        s = Setting.query.filter_by(key=key).first()
        if s:
            s.value = value
        else:
            s = Setting(key=key, value=value)
            db.session.add(s)
        db.session.commit()
