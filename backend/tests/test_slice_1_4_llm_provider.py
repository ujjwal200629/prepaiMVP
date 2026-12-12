"""Slice 1.4 TDD tests: LLMProvider interface, MockProvider, disabled HostedProvider, usage stubs, and /ai/provider-status."""

from __future__ import annotations

import logging
import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import set_tenant_context
from app.domains.ai.mock_provider import MockProvider
from app.domains.ai.provider import HostedProvider, HostedProviderDisabledError, LLMProvider
from app.domains.ai.usage import InMemoryUsageRecorder, complete_with_usage
from app.domains.auth.email_sender import ConsoleEmailSender
from app.main import create_app
import scripts.manual_walkthrough_1_3b as walkthrough_mod
from scripts.seed_demo_tenants import seed_demo_tenants


def test_mock_provider_handles_all_task_types_deterministically_and_tags_simulated() -> None:
    """MockProvider implements LLMProvider for all 5 task types at zero cost with SIMULATED outputs."""
    provider: LLMProvider = MockProvider()
    assert provider.provider_name == "mock"

    for task_type in ("explain", "generate", "grade", "summarise", "interview"):
        r1 = provider.complete(
            task_type=task_type,
            system_prompt="You are helpful.",
            user_prompt="Explain SQL GROUP BY vs HAVING.",
            max_tokens=256,
        )
        r2 = provider.complete(
            task_type=task_type,
            system_prompt="You are helpful.",
            user_prompt="Explain SQL GROUP BY vs HAVING.",
            max_tokens=256,
        )
        assert r1.provider == "mock"
        assert r1.task_type == task_type
        assert r1.simulated is True
        assert "SIMULATED" in r1.content
        assert r1.content == r2.content
        assert r1.prompt_tokens > 0
        assert r1.completion_tokens > 0
        assert r1.estimated_cost_usd == 0.0
        assert r1.latency_ms >= 0.0

    with pytest.raises(ValueError):
        provider.complete(
            task_type="unsupported_task",  # type: ignore[arg-type]
            system_prompt="s",
            user_prompt="u",
        )


def test_hosted_provider_stub_disabled_by_default() -> None:
    """HostedProvider raises explicit disabled error until founder approves commercial API."""
    hosted = HostedProvider()
    with pytest.raises(HostedProviderDisabledError):
        hosted.complete(
            task_type="explain",
            system_prompt="s",
            user_prompt="u",
        )


def test_usage_recorder_tracks_tenant_scoped_bounded_stubs_without_prompt_pii() -> None:
    """InMemoryUsageRecorder isolates summaries per tenant, evicts oldest past max_events, and omits raw prompt text."""
    provider = MockProvider()
    recorder = InMemoryUsageRecorder(max_events=4)
    t1, t2 = uuid.uuid4(), uuid.uuid4()
    u1, u2 = uuid.uuid4(), uuid.uuid4()

    for idx in range(5):
        target_tid = t1 if idx % 2 == 0 else t2
        target_uid = u1 if idx % 2 == 0 else u2
        complete_with_usage(
            provider,
            recorder,
            tenant_id=target_tid,
            actor_id=target_uid,
            task_type="explain" if idx < 3 else "summarise",
            system_prompt="sys",
            user_prompt=f"secret student answer #{idx}",
        )

    assert len(recorder.recent_events()) == 4  # Bounded by max_events
    for ev in recorder.recent_events():
        assert "secret student answer" not in repr(ev)

    s1 = recorder.summary_for_tenant(t1)
    s2 = recorder.summary_for_tenant(t2)
    assert s1["total_calls"] >= 1
    assert s2["total_calls"] >= 1
    assert s1["estimated_cost_usd"] == 0.0


def test_ai_provider_status_endpoint_requires_auth_and_reports_mock_simulated() -> None:
    """GET /api/v1/ai/provider-status rejects anonymous callers and returns mock SIMULATED metadata to authenticated users."""
    settings = get_settings()
    migrator_engine = create_engine(settings.migration_database_url, future=True)
    tid = uuid.uuid4()
    uid = uuid.uuid4()
    slug = f"ai-{tid.hex[:8]}"

    try:
        with migrator_engine.begin() as conn:
            conn.execute(
                text("INSERT INTO tenants (id, slug, name) VALUES (:id, :slug, :name)"),
                {"id": str(tid), "slug": slug, "name": "AI Uni"},
            )
            set_tenant_context(conn, tid)
            conn.execute(
                text(
                    "INSERT INTO users (id, tenant_id, email, full_name, password_hash, is_email_verified) "
                    "VALUES (:id, :tid, :email, 'Student', :pw, true)"
                ),
                {"id": str(uid), "tid": str(tid), "email": "ai@uni.edu", "pw": hash_password("StrongStudentPass123!")},
            )
            conn.execute(
                text("INSERT INTO memberships (id, tenant_id, user_id, role) VALUES (:id, :tid, :uid, 'student')"),
                {"id": str(uuid.uuid4()), "tid": str(tid), "uid": str(uid)},
            )

        app = create_app(settings=settings.model_copy(update={"app_env": "test"}))
        with TestClient(app, base_url="https://testserver") as client:
            assert client.get("/api/v1/ai/provider-status").status_code == 401

            tok = client.post(
                "/api/v1/auth/login",
                json={"tenant_slug": slug, "email": "ai@uni.edu", "password": "StrongStudentPass123!"},
            ).json()["access_token"]

            res = client.get("/api/v1/ai/provider-status", headers={"Authorization": f"Bearer {tok}"})
            assert res.status_code == 200
            body = res.json()
            assert body["provider"] == "mock"
            assert body["simulated"] is True
            assert body["ollama_enabled"] is False
            assert body["hosted_enabled"] is False
            assert body["task_types"] == ["explain", "generate", "grade", "summarise", "interview"]
    finally:
        with migrator_engine.begin() as conn:
            set_tenant_context(conn, tid)
            for tbl in ("audit_logs", "refresh_sessions", "memberships", "users"):
                conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
            conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_seed_demo_tenants_is_idempotent() -> None:
    """seed_demo_tenants creates two synthetic university tenants cleanly and stays idempotent on repeat runs."""
    settings = get_settings()
    suffix = uuid.uuid4().hex[:8]
    slug_a, slug_b = f"seed-a-{suffix}", f"seed-b-{suffix}"
    spec = (
        (slug_a, "Seed Uni A", [f"{slug_a}.edu.in"], ((f"stu@{slug_a}.edu.in", "Stu A", "student"),)),
        (slug_b, "Seed Uni B", [f"{slug_b}.edu.in"], ((f"tpo@{slug_b}.edu.in", "TPO B", "university_admin"),)),
    )
    migrator_engine = create_engine(settings.migration_database_url, future=True)

    try:
        first = seed_demo_tenants(
            migration_database_url=settings.migration_database_url,
            demo_password="StrongSeedDemoPassword123!",
            tenants_spec=spec,
        )
        second = seed_demo_tenants(
            migration_database_url=settings.migration_database_url,
            demo_password="StrongSeedDemoPassword123!",
            tenants_spec=spec,
        )
        assert "created" in first[slug_a][0]
        assert "existing" in second[slug_a][0]
    finally:
        with migrator_engine.begin() as conn:
            tids = conn.execute(
                text("SELECT id FROM tenants WHERE slug IN (:a, :b)"),
                {"a": slug_a, "b": slug_b},
            ).scalars().all()
            for tid in tids:
                set_tenant_context(conn, tid)
                for tbl in ("memberships", "users"):
                    conn.execute(text(f"DELETE FROM {tbl} WHERE tenant_id = :tid"), {"tid": str(tid)})
                conn.execute(text("DELETE FROM tenants WHERE id = :id"), {"id": str(tid)})
        migrator_engine.dispose()


def test_walkthrough_and_console_otp_strictly_require_development(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """manual_walkthrough_1_3b refuses non-development APP_ENV and ConsoleEmailSender suppresses raw secrets outside development."""
    settings = get_settings()
    sender = ConsoleEmailSender()
    caplog.set_level(logging.INFO)
    for non_dev in ("test", "production"):
        caplog.clear()
        sender.send_otp(to_email="u@uni.edu", otp_code="987654", tenant_slug="t1", app_env=non_dev)
        sender.send_invite(to_email="u@uni.edu", invite_token="secret-invite-tok-99", tenant_slug="t1", role="student", app_env=non_dev)
        assert "987654" not in caplog.text
        assert "secret-invite-tok-99" not in caplog.text

        monkeypatch.setattr(walkthrough_mod, "get_settings", lambda env=non_dev: settings.model_copy(update={"app_env": env}))
        monkeypatch.setattr("sys.argv", ["manual_walkthrough_1_3b.py"])
        with pytest.raises(SystemExit):
            walkthrough_mod.main()
