"""Bind a consumer's offline count and link observations to the exact final draft."""
import re
from .io import QGError, sha


def check(raw, brief, report=None):
    text = raw.decode("utf-8")  # Keep the BOM, tags, CRLF and Unicode normalization intact.
    if not isinstance(brief, dict) or set(brief) != {"policy", "version", "limit", "required_links"}:
        raise QGError("INVALID_DESTINATION_BRIEF")
    links = brief["required_links"]
    if (type(brief["limit"]) is not int or brief["limit"] < 0
            or not isinstance(links, dict)
            or not all(isinstance(s, str) and s.strip() for s in
                       [brief["policy"], brief["version"], *links, *links.values()])):
        raise QGError("INVALID_DESTINATION_BRIEF")
    result = {"schema_version": "quillgrain.destination/v1", "status": "PENDING",
              "policy": brief["policy"], "version": brief["version"], "limit": brief["limit"],
              "draft_sha256": sha(raw), "measured": None}
    if report is None:
        return result
    if (not isinstance(report, dict)
            or set(report) != {"policy", "version", "draft_sha256", "measured", "links"}
            or type(report["measured"]) is not int or report["measured"] < 0
            or not isinstance(report["links"], dict)
            or not all(isinstance(s, str) and s.strip() for s in
                       [report["policy"], report["version"], *report["links"], *report["links"].values()])
            or not isinstance(report["draft_sha256"], str)
            or not re.fullmatch("[0-9a-f]{64}", report["draft_sha256"])):
        raise QGError("INVALID_DESTINATION_REPORT")
    if any(report[k] != result[k] for k in ("draft_sha256", "policy", "version")):
        return result
    # The consumer recognizes complete URLs and assigns roles. We only cross-check literals.
    missing = sorted(role for role, url in links.items()
                     if report["links"].get(role) != url or url not in text)
    count = report["measured"]
    return {**result, "missing_roles": missing, "measured": count,
            "status": "FAIL" if missing or count > brief["limit"] else "PASS"}
