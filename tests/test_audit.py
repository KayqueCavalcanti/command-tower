"""Unit tests for the audit service layer.

Uses a fixed ``reference_date`` injected into ``InactivityRule`` so tests
are deterministic regardless of when they run.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import date

import pytest

from app.exceptions import AuditError
from app.models.audit import AuditFlag
from app.services.audit.auditor import UserAuditor
from app.services.audit.rules import InactivityRule, UnauthorizedAdminRule


# Fixed reference date makes assertions independent of wall-clock time.
REFERENCE_DATE = date(2026, 5, 29)


def _make_user(**kwargs) -> dict:
    """Return a minimal user dict with sensible defaults."""
    defaults = {
        "id": 1,
        "username": "user.test",
        "name": "Test User",
        "profile": "Developer",
        "last_login": "2026-05-01",
        "status": "active",
    }
    return {**defaults, **kwargs}


# ── InactivityRule ───────────────────────────────────────────────────

class TestInactivityRule:

    def test_flags_user_inactive_beyond_threshold(self):
        """User logged in 80 days ago exceeds the 30-day threshold."""
        rule = InactivityRule(threshold_days=30, reference_date=REFERENCE_DATE)
        # 2026-03-10 is 80 days before REFERENCE_DATE
        user = _make_user(last_login="2026-03-10")
        flags = rule.evaluate(user)
        assert AuditFlag.INACTIVE_USER in flags

    def test_does_not_flag_recently_active_user(self):
        """User logged in yesterday should not be flagged."""
        rule = InactivityRule(threshold_days=30, reference_date=REFERENCE_DATE)
        user = _make_user(last_login="2026-05-28")
        flags = rule.evaluate(user)
        assert flags == []

    def test_flags_user_at_threshold_boundary(self):
        """User exactly at the threshold (30 days) is NOT flagged (> not >=)."""
        rule = InactivityRule(threshold_days=30, reference_date=REFERENCE_DATE)
        # 30 days before 2026-05-29 = 2026-04-29
        user = _make_user(last_login="2026-04-29")
        flags = rule.evaluate(user)
        assert flags == []  # boundary: 30 days == threshold, not > threshold

    def test_flags_user_one_day_past_threshold(self):
        """User 31 days inactive IS flagged."""
        rule = InactivityRule(threshold_days=30, reference_date=REFERENCE_DATE)
        user = _make_user(last_login="2026-04-28")
        flags = rule.evaluate(user)
        assert AuditFlag.INACTIVE_USER in flags

    def test_flags_user_with_malformed_date(self):
        """Malformed last_login should be treated as never-logged-in and flagged."""
        rule = InactivityRule(threshold_days=30, reference_date=REFERENCE_DATE)
        user = _make_user(last_login="not-a-date")
        flags = rule.evaluate(user)
        assert AuditFlag.INACTIVE_USER in flags


# ── UnauthorizedAdminRule ────────────────────────────────────────────

class TestUnauthorizedAdminRule:

    def test_flags_admin_not_in_allowlist(self):
        """Admin user whose username is absent from the allow-list is flagged."""
        rule = UnauthorizedAdminRule(authorized_admins=["admin.ops"])
        user = _make_user(username="rogue.admin", profile="Admin")
        flags = rule.evaluate(user)
        assert AuditFlag.UNAUTHORIZED_ADMIN in flags

    def test_does_not_flag_authorised_admin(self):
        """Admin on the allow-list must not be flagged."""
        rule = UnauthorizedAdminRule(authorized_admins=["admin.ops"])
        user = _make_user(username="admin.ops", profile="Admin")
        flags = rule.evaluate(user)
        assert flags == []

    def test_does_not_flag_non_admin_profile(self):
        """Developers/Viewers are never flagged by this rule."""
        rule = UnauthorizedAdminRule(authorized_admins=[])
        user = _make_user(username="anyone", profile="Developer")
        flags = rule.evaluate(user)
        assert flags == []


# ── UserAuditor ──────────────────────────────────────────────────────

class TestUserAuditor:

    def _build_auditor(self) -> UserAuditor:
        return UserAuditor(rules=[
            InactivityRule(threshold_days=30, reference_date=REFERENCE_DATE),
            UnauthorizedAdminRule(authorized_admins=["admin.ops", "sre.lead"]),
        ])

    def test_raises_when_no_rules_provided(self):
        with pytest.raises(AuditError):
            UserAuditor(rules=[])

    def test_user_with_no_violations_is_compliant(self):
        auditor = self._build_auditor()
        users = [_make_user(username="joao.silva", profile="Developer",
                            last_login="2026-05-20")]
        results = auditor.run(users)
        assert results[0].is_compliant

    def test_inactive_user_is_flagged(self):
        auditor = self._build_auditor()
        users = [_make_user(username="carlos.lima", last_login="2026-03-10")]
        results = auditor.run(users)
        assert AuditFlag.INACTIVE_USER in results[0].flags

    def test_unauthorized_admin_is_flagged(self):
        auditor = self._build_auditor()
        users = [_make_user(username="maria.santos", profile="Admin",
                            last_login="2026-05-15")]
        results = auditor.run(users)
        assert AuditFlag.UNAUTHORIZED_ADMIN in results[0].flags

    def test_user_can_accumulate_multiple_flags(self):
        """A user who is both inactive AND an unauthorized admin gets both flags."""
        auditor = self._build_auditor()
        users = [_make_user(username="ana.costa", profile="Admin",
                            last_login="2026-04-01")]
        results = auditor.run(users)
        assert AuditFlag.INACTIVE_USER in results[0].flags
        assert AuditFlag.UNAUTHORIZED_ADMIN in results[0].flags
        assert not results[0].is_compliant

    def test_raises_on_missing_users_file(self):
        auditor = self._build_auditor()
        with pytest.raises(AuditError, match="não encontrado"):
            auditor.run_from_file("/nonexistent/path/users.json")

    def test_raises_on_invalid_json_file(self):
        """A file with broken JSON must raise AuditError, not a raw ValueError."""
        auditor = self._build_auditor()
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write("{ this is not json }")
            tmp_path = f.name

        try:
            with pytest.raises(AuditError, match="(?i)invalid JSON"):
                auditor.run_from_file(tmp_path)
        finally:
            os.unlink(tmp_path)

    def test_raises_when_file_contains_non_list(self):
        """A JSON file containing a dict (not a list) must raise AuditError."""
        auditor = self._build_auditor()
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump({"user": "wrong_shape"}, f)
            tmp_path = f.name

        try:
            with pytest.raises(AuditError, match="Expected a JSON array"):
                auditor.run_from_file(tmp_path)
        finally:
            os.unlink(tmp_path)
