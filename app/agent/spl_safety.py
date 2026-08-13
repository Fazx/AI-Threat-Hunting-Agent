import re
from app.config import AppConfig


class SPLSafetyError(Exception):
    """Raised when SPL fails safety checks."""
    pass


def check_spl_safety(spl):
    """
    Validate SPL against safety rules.

    Returns:
        (is_safe: bool, issues: list[str])
    """
    issues = []
    spl_lower = spl.lower().strip()

    # Check blacklisted commands
    blacklist = AppConfig.spl_blacklist()
    for cmd in blacklist:
        # Match command at start of pipe segments
        pattern = r"(?:^|\|)\s*" + re.escape(cmd) + r"\b"
        if re.search(pattern, spl_lower):
            issues.append(f"包含禁止命令: {cmd}")

    # Check for dangerous patterns
    dangerous_patterns = [
        (r"\bdelete\b", "包含 delete 操作"),
        (r"\boutputcsv\b", "包含 outputcsv 操作"),
        (r"\boutputtext\b", "包含 outputtext 操作"),
        (r"\binputcsv\b.*\|.*\bwhere\b", "inputcsv 后接过滤可能泄露数据"),
        (r"\brest\b\s+/", "包含 REST API 调用"),
        (r"\brunshellscript\b", "包含 shell 脚本执行"),
    ]
    for pattern, msg in dangerous_patterns:
        if re.search(pattern, spl_lower):
            issues.append(msg)

    # Check for excessively broad searches (no index specified and very short)
    if len(spl_lower) < 10 and "index=" not in spl_lower:
        issues.append("查询过于宽泛，请指定更多过滤条件")

    is_safe = len(issues) == 0
    return is_safe, issues


def sanitize_spl(spl):
    """Basic SPL sanitization - remove leading/trailing whitespace and pipes."""
    spl = spl.strip()
    if spl.startswith("|"):
        spl = spl[1:].strip()
    return spl
