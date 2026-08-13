from app.models import Setting


class AppConfig:
    """Reads configuration from DB Setting table at runtime."""

    @staticmethod
    def splunk_url():
        return Setting.get("splunk_url", "")

    @staticmethod
    def splunk_token():
        return Setting.get("splunk_token", "")

    @staticmethod
    def splunk_default_index():
        return Setting.get("splunk_default_index", "main")

    @staticmethod
    def splunk_verify_ssl():
        return Setting.get("splunk_verify_ssl", "false").lower() == "true"

    @staticmethod
    def ai_api_key():
        return Setting.get("ai_api_key", "")

    @staticmethod
    def ai_base_url():
        return Setting.get(
            "ai_base_url", "https://dashscope.aliyuncs.com/compatible-mode/v1"
        )

    @staticmethod
    def ai_model():
        return Setting.get("ai_model", "qwen3.7-max")

    @staticmethod
    def default_time_range():
        return Setting.get("default_time_range", "7d")

    @staticmethod
    def max_results():
        return int(Setting.get("max_results", "1000"))

    @staticmethod
    def max_search_seconds():
        return int(Setting.get("max_search_seconds", "86400"))

    @staticmethod
    def spl_blacklist():
        raw = Setting.get("spl_blacklist", "delete,outputlookup,collect,map,sendemail,scrub,archive")
        return [cmd.strip().lower() for cmd in raw.split(",") if cmd.strip()]


def time_range_to_earliest(time_range_str):
    """Convert time range string to Splunk earliest time format."""
    mapping = {
        "1h": "-1h",
        "6h": "-6h",
        "24h": "-24h",
        "7d": "-7d",
        "30d": "-30d",
        "90d": "-90d",
    }
    return mapping.get(time_range_str, "-7d")
