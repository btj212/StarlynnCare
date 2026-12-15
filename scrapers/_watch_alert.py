"""
Loops transactional email helpers for Facility Watch change alerts.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

import requests

from _alert_rules import LoopsHTTPError


def _loops_config(template_env: str) -> tuple[str, str] | None:
    api_key = os.environ.get("LOOPS_API_KEY", "").strip()
    template_id = os.environ.get(template_env, "").strip()
    if not api_key or not template_id:
        return None
    return api_key, template_id


def _send_transactional(
    *,
    to: str,
    template_env: str,
    data_variables: dict[str, str],
) -> None:
    cfg = _loops_config(template_env)
    if not cfg:
        raise RuntimeError(f"LOOPS_API_KEY and {template_env} must be set")
    api_key, template_id = cfg
    res = requests.post(
        "https://app.loops.so/api/v1/transactional",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        json={
            "email": to,
            "transactionalId": template_id,
            "dataVariables": data_variables,
        },
        timeout=30,
    )
    if not res.ok:
        raise LoopsHTTPError(res.status_code, res.text or "")


def build_area_payload(
    *,
    to: str,
    area_name: str,
    area_url: str,
    summary: str,
    details: str,
    unsubscribe_url: str,
) -> dict[str, Any]:
    """The area-alert body Loops receives. The details field is already fitted."""
    return {
        "to": to,
        "template_env": "LOOPS_AREA_WATCH_CHANGE_ID",
        "data_variables": {
            "areaName": area_name,
            "summary": summary,
            "details": details[:2000],
            "areaUrl": area_url,
            "unsubscribeUrl": unsubscribe_url,
        },
    }


def build_facility_payload(
    *,
    to: str,
    facility_name: str,
    facility_url: str,
    summary: str,
    details: str,
    detected_at: str,
    unsubscribe_url: str = "",
) -> dict[str, Any]:
    return {
        "to": to,
        "template_env": "LOOPS_WATCH_CHANGE_ID",
        "data_variables": {
            "submissionType": "Facility Watch Change",
            "email": to,
            "summary": f"{facility_name} — {summary}",
            "details": details[:800] if len(details) > 800 else details,
            "submittedAt": detected_at,
            "adminUrl": facility_url,
            "facilityName": facility_name,
            "facilityUrl": facility_url,
            "unsubscribeUrl": unsubscribe_url,
        },
    }


class RequestsLoopsClient:
    """The live Loops client. Tests pass a fake with the same ``send`` method."""

    def send(self, payload: dict[str, Any]) -> None:
        _send_transactional(
            to=str(payload["to"]),
            template_env=str(payload["template_env"]),
            data_variables=payload["data_variables"],
        )


def send_watch_change_alert(
    *,
    to: str,
    facility_name: str,
    facility_url: str,
    summary: str,
    details: str,
    detected_at: str,
    unsubscribe_url: str = "",
) -> None:
    payload = build_facility_payload(
        to=to,
        facility_name=facility_name,
        facility_url=facility_url,
        summary=summary,
        details=details,
        detected_at=detected_at,
        unsubscribe_url=unsubscribe_url,
    )
    _send_transactional(
        to=payload["to"],
        template_env=payload["template_env"],
        data_variables=payload["data_variables"],
    )


def send_area_change_alert(
    *,
    to: str,
    area_name: str,
    area_url: str,
    summary: str,
    details: str,
    unsubscribe_url: str,
) -> None:
    payload = build_area_payload(
        to=to,
        area_name=area_name,
        area_url=area_url,
        summary=summary,
        details=details,
        unsubscribe_url=unsubscribe_url,
    )
    _send_transactional(
        to=payload["to"],
        template_env=payload["template_env"],
        data_variables=payload["data_variables"],
    )


def send_admin_notice(*, summary: str, details: str, admin_url: str) -> None:
    """One note to the operator. This does not email families."""
    admin_email = os.environ.get("ADMIN_ALERT_EMAIL", "").strip()
    if not admin_email:
        raise RuntimeError("ADMIN_ALERT_EMAIL must be set")
    _send_transactional(
        to=admin_email,
        template_env="LOOPS_ADMIN_ALERT_ID",
        data_variables={
            "submissionType": "Compliance flag",
            "email": admin_email,
            "summary": summary,
            "details": details[:2000],
            "submittedAt": datetime.now(timezone.utc).isoformat(),
            "adminUrl": admin_url,
        },
    )


def send_operator_scan_report(*, summary: str, details: str, admin_url: str) -> None:
    """One note to the operator about a scan. This does not email families."""
    admin_email = os.environ.get("ADMIN_ALERT_EMAIL", "").strip()
    if not admin_email:
        raise RuntimeError("ADMIN_ALERT_EMAIL must be set")
    if admin_email.lower() == "nedberke@gmail.com":
        raise RuntimeError("Ned is off every send.")
    _send_transactional(
        to=admin_email,
        template_env="LOOPS_ADMIN_ALERT_ID",
        data_variables={
            "submissionType": "Scan report",
            "email": admin_email,
            "summary": summary,
            "details": details[:1700],
            "submittedAt": datetime.now(timezone.utc).isoformat(),
            "adminUrl": admin_url,
        },
    )


def send_scan_failure_alert(
    *,
    state_code: str,
    details: str,
    workflow_url: str,
    summary: str | None = None,
) -> None:
    admin_email = os.environ.get("ADMIN_ALERT_EMAIL", "").strip()
    if not admin_email:
        raise RuntimeError("ADMIN_ALERT_EMAIL must be set")
    _send_transactional(
        to=admin_email,
        template_env="LOOPS_ADMIN_ALERT_ID",
        data_variables={
            "submissionType": "State Source Scan Failure",
            "email": admin_email,
            "summary": summary or f"{state_code} source scan failed",
            "details": details[:2000],
            "submittedAt": datetime.now(timezone.utc).isoformat(),
            "adminUrl": workflow_url,
        },
    )
