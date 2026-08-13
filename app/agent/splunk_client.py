import time
import requests
from app.config import AppConfig


class SplunkClient:
    """Splunk REST API client for search job execution."""

    def __init__(self):
        self.base_url = AppConfig.splunk_url().rstrip("/")
        self.token = AppConfig.splunk_token()
        self.verify_ssl = AppConfig.splunk_verify_ssl()
        self.max_results = AppConfig.max_results()
        self.max_wait = AppConfig.max_search_seconds()

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/x-www-form-urlencoded",
        }

    def _auth(self):
        """Return auth tuple for basic auth if token looks like user:pass."""
        if ":" in self.token and not self.token.startswith("eyJ"):
            parts = self.token.split(":", 1)
            return tuple(parts)
        return None

    def _request(self, method, path, **kwargs):
        url = f"{self.base_url}{path}"
        auth = self._auth()
        if auth:
            kwargs["auth"] = auth
            kwargs.pop("headers", None)
        else:
            kwargs.setdefault("headers", self._headers())
        kwargs["verify"] = self.verify_ssl
        resp = requests.request(method, url, **kwargs)
        return resp

    def is_configured(self):
        """Check if Splunk connection is configured."""
        return bool(self.base_url and self.token)

    def test_connection(self):
        """Test Splunk connectivity."""
        try:
            resp = self._request("GET", "/services/server/info", params={"output_mode": "json"})
            if resp.status_code == 200:
                data = resp.json()
                return True, data.get("entry", [{}])[0].get("content", {}).get("serverName", "OK")
            return False, f"HTTP {resp.status_code}: {resp.text[:200]}"
        except Exception as e:
            return False, str(e)

    def create_search_job(self, spl, earliest="-7d", latest="now", index="main"):
        """
        Create a Splunk search job.

        Returns:
            (success: bool, sid_or_error: str)
        """
        if not self.is_configured():
            return False, "Splunk 未配置 / Splunk not configured"

        # Splunk REST API requires 'search' command prefix
        search = spl
        if not spl.lower().startswith("search") and not spl.lower().startswith("|"):
            search = f"search {spl}"

        data = {
            "search": search,
            "earliest_time": earliest,
            "latest_time": latest,
            "output_mode": "json",
            "exec_mode": "normal",
            "max_count": self.max_results,
        }

        try:
            resp = self._request("POST", "/services/search/jobs", data=data)
            if resp.status_code in (200, 201):
                result = resp.json()
                sid = result.get("sid", "")
                if sid:
                    return True, sid
                return False, "未返回 SID / No SID returned"
            return False, f"HTTP {resp.status_code}: {resp.text[:300]}"
        except Exception as e:
            return False, str(e)

    def wait_for_job(self, sid, poll_interval=3, timeout=None):
        """
        Poll a search job until done.

        Returns:
            (success: bool, message: str)
        """
        if timeout is None:
            timeout = self.max_wait
        start = time.time()
        while time.time() - start < timeout:
            try:
                resp = self._request(
                    "GET", f"/services/search/jobs/{sid}", params={"output_mode": "json"}
                )
                if resp.status_code != 200:
                    return False, f"HTTP {resp.status_code}"
                data = resp.json()
                entry = data.get("entry", [{}])[0]
                content = entry.get("content", {})
                dispatch_state = content.get("dispatchState", "")
                is_done = content.get("isDone", False)

                if is_done or dispatch_state == "DONE":
                    return True, "completed"
                if dispatch_state in ("FAILED", "ERROR"):
                    return False, f"Job failed: {dispatch_state}"
            except Exception as e:
                return False, str(e)
            time.sleep(poll_interval)
        return False, "查询超时 / Query timed out"

    def get_results(self, sid, count=None):
        """
        Fetch search results.

        Returns:
            (success: bool, results_list_or_error: list|str)
        """
        if count is None:
            count = self.max_results
        try:
            resp = self._request(
                "GET",
                f"/services/search/jobs/{sid}/results",
                params={"output_mode": "json", "count": count},
            )
            if resp.status_code == 200:
                data = resp.json()
                results = data.get("results", [])
                return True, results
            return False, f"HTTP {resp.status_code}: {resp.text[:300]}"
        except Exception as e:
            return False, str(e)

    def get_job_info(self, sid):
        """Get job metadata including event count."""
        try:
            resp = self._request(
                "GET", f"/services/search/jobs/{sid}", params={"output_mode": "json"}
            )
            if resp.status_code == 200:
                data = resp.json()
                content = data.get("entry", [{}])[0].get("content", {})
                return {
                    "eventCount": content.get("eventCount", 0),
                    "resultCount": content.get("resultCount", 0),
                    "scanCount": content.get("scanCount", 0),
                    "dispatchState": content.get("dispatchState", ""),
                    "runDuration": content.get("runDuration", 0),
                }
            return None
        except Exception:
            return None

    def execute_search(self, spl, earliest="-7d", latest="now", index="main"):
        """
        Full pipeline: create job → wait → get results.

        Returns:
            dict with keys: success, sid, results, info, error
        """
        result = {"success": False, "sid": "", "results": [], "info": {}, "error": ""}

        ok, sid_or_err = self.create_search_job(spl, earliest, latest, index)
        if not ok:
            result["error"] = sid_or_err
            return result
        result["sid"] = sid_or_err

        ok, msg = self.wait_for_job(sid_or_err)
        if not ok:
            result["error"] = msg
            return result

        result["info"] = self.get_job_info(sid_or_err) or {}

        ok, results_or_err = self.get_results(sid_or_err)
        if not ok:
            result["error"] = results_or_err
            return result

        result["results"] = results_or_err
        result["success"] = True
        return result
