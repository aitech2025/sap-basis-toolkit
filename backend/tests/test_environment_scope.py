"""Environment scope: every fleet endpoint can be limited to one environment (DEV, QAS, PRD ...)."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.db import alert_events, get_db, targets
from app.services import incidents, monitors
from test_collectors import KEY, setup


@pytest.fixture
def client(monkeypatch, tmp_path):
    setup(monkeypatch, tmp_path)
    with TestClient(__import__("app.main", fromlist=["app"]).app) as c:
        yield c


def add_system(client, sid, environment, landscape):
    r = client.post("/api/v1/systems", headers=KEY, json={
        "sid": sid, "name": sid, "product": "S4HANA", "stack": "ABAP", "database": "HANA",
        "environment": environment, "landscape": landscape})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture
def fleet(client):
    """S4 landscape with a DEV and a PRD system, and a BW landscape with production only."""
    s4d, s4p = add_system(client, "S4D", "DEV", "S4"), add_system(client, "S4P", "PRD", "S4")
    bwp = add_system(client, "BWP", "PRD", "BW")
    for system in (s4d, s4p, bwp):
        monitors.record_metrics(system["id"], {"availability.system_up": 1.0, "wp.dia_busy_pct": 20.0})
        incidents.raise_module_incident(system["id"], f"test:{system['sid']}", f"{system['sid']} needs attention", "critical", None)
    return {"S4D": s4d, "S4P": s4p, "BWP": bwp}


def get(client, path):
    r = client.get(path, headers=KEY)
    assert r.status_code == 200, r.text
    return r.json()


def test_environment_is_validated_and_case_insensitive(client, fleet):
    bad = client.get("/api/v1/overview?environment=PROD", headers=KEY)
    assert bad.status_code == 422 and "PRD" in bad.text
    assert {s["sid"] for s in get(client, "/api/v1/overview?environment=prd")["systems"]} == {"S4P", "BWP"}
    assert len(get(client, "/api/v1/overview?environment=")["systems"]) == 3  # empty: every environment


def test_system_pages_are_not_scoped(client, fleet):
    """A system's own pages ignore the scope (the endpoint helpers they reuse must get real values, not FastAPI defaults)."""
    detail = get(client, f"/api/v1/systems/{fleet['S4D']['id']}/overview")
    assert detail["system"]["sid"] == "S4D" and detail["recent_alerts"] == []


def test_registry_overview_and_landscapes(client, fleet):
    assert [s["sid"] for s in get(client, "/api/v1/systems?environment=DEV")] == ["S4D"]
    assert {s["sid"] for s in get(client, "/api/v1/overview?environment=PRD&landscape=S4")["systems"]} == {"S4P"}
    assert get(client, "/api/v1/landscapes?environment=DEV") == [{"landscape": "S4", "systems": 1}]
    assert get(client, "/api/v1/landscapes?environment=PRD") == [{"landscape": "BW", "systems": 1}, {"landscape": "S4", "systems": 1}]


def test_incidents_and_counts(client, fleet):
    dev = get(client, "/api/v1/incidents?environment=DEV")
    assert [i["sid"] for i in dev] == ["S4D"] and dev[0]["environment"] == "DEV"
    assert {i["environment"] for i in get(client, "/api/v1/incidents")} == {"DEV", "PRD"}
    assert get(client, "/api/v1/incidents/counts?environment=PRD")["critical"] == 2
    assert get(client, "/api/v1/incidents/counts?environment=QAS")["total"] == 0
    assert get(client, "/api/v1/incidents/counts")["total"] == 3


def test_analytics_and_intelligence(client, fleet):
    summary = get(client, "/api/v1/analytics/summary?environment=DEV")
    assert summary["systems_total"] == 1 and summary["systems_reporting"] == 1
    series = get(client, "/api/v1/analytics/series?metric=wp.dia_busy_pct&environment=PRD")
    assert {s["sid"] for s in series["series"]} == {"S4P", "BWP"}
    availability = get(client, "/api/v1/intelligence/availability?environment=PRD")
    assert {s["sid"] for s in availability["systems"]} == {"S4P", "BWP"}
    correlations = get(client, "/api/v1/intelligence/incident-correlations?environment=DEV")
    assert {i["sid"] for i in correlations["incidents"]} == {"S4D"}
    for path in ("anomalies", "capacity-forecasts"):
        assert client.get(f"/api/v1/intelligence/{path}?environment=DEV", headers=KEY).status_code == 200


def test_maintenance_windows_that_can_cover_the_environment(client, fleet):
    now = datetime.now(timezone.utc)
    window = {"starts_at": now.isoformat(), "ends_at": (now + timedelta(hours=2)).isoformat(), "reason": "Kernel patch"}
    for scope_type, scope_value in (("global", None), ("landscape", "S4"), ("landscape", "BW"),
                                    ("system", str(fleet["S4D"]["id"])), ("system", str(fleet["BWP"]["id"]))):
        r = client.post("/api/v1/maintenance", headers=KEY, json={**window, "scope_type": scope_type, "scope_value": scope_value})
        assert r.status_code == 201, r.text
    dev = {(w["scope_type"], w["scope_value"]) for w in get(client, "/api/v1/maintenance?environment=DEV")}
    assert dev == {("global", None), ("landscape", "S4"), ("system", str(fleet["S4D"]["id"]))}
    assert len(get(client, "/api/v1/maintenance")) == 5


def test_certificates_and_notification_history(client, fleet):
    with get_db() as connection:
        connection.execute(targets.insert(), [
            {"name": "S4P web", "hostname": "s4p.example.test", "port": 443, "enabled": True, "system_id": fleet["S4P"]["id"]},
            {"name": "S4D web", "hostname": "s4d.example.test", "port": 443, "enabled": True, "system_id": fleet["S4D"]["id"]},
            {"name": "Portal", "hostname": "portal.example.test", "port": 443, "enabled": True, "system_id": None}])
        connection.execute(alert_events.insert(), [
            {"system_id": fleet[sid]["id"], "module": "jobs", "fingerprint": f"job:{sid}", "channel": "webhook",
             "severity": "warning", "summary": f"{sid} job cancelled", "result": "sent"} for sid in ("S4D", "S4P")])
    prd = get(client, "/api/v1/certificates/summary?environment=PRD")
    assert [e["name"] for e in prd["endpoints"]] == ["S4P web"] and prd["endpoints"][0]["environment"] == "PRD"
    assert len(get(client, "/api/v1/certificates/summary")["endpoints"]) == 3  # unassigned endpoints only under "all"
    assert [a["sid"] for a in get(client, "/api/v1/alerts?environment=DEV")] == ["S4D"]


def test_daily_checks_and_sign_off_per_environment(client, fleet):
    matrix = get(client, "/api/v1/daily-checks?environment=DEV")
    assert [s["sid"] for s in matrix["systems"]] == ["S4D"]
    assert client.get("/api/v1/daily-checks?environment=nope", headers=KEY).status_code == 422
    r = client.post("/api/v1/daily-checks/reviews", headers=KEY, json={"environment": "dev", "comment": "DEV reviewed"})
    assert r.status_code == 201, r.text
    assert r.json()["environment"] == "DEV" and r.json()["summary"]["systems"] == 1
    assert client.post("/api/v1/daily-checks/reviews", headers=KEY, json={"environment": "XYZ"}).status_code == 422
    reviews = get(client, "/api/v1/daily-checks/reviews")
    assert [(rv["environment"], rv["comment"]) for rv in reviews] == [("DEV", "DEV reviewed")]
    detail = get(client, f"/api/v1/daily-checks/reviews/{reviews[0]['id']}")
    assert [s["sid"] for s in detail["results"]["systems"]] == ["S4D"]
