"""Unit tests for User Password Reset feature (WF-20260805T120000-c4e9).

Covers:
- PasswordValidator: strength rules
- RateLimiter: allow, throttle, reset
- ResetTokenService: issue, validate, expire, replay prevention
- AuditLogger: sanitisation of sensitive fields
- handle_reset_request: happy path, rate-limit, unknown email
- handle_reset_confirm: happy path, expired token, replayed token, weak password
"""

import hashlib
import sys
import time
from io import StringIO
from pathlib import Path
from typing import Any, Dict, Optional
from unittest.mock import MagicMock

import pytest

# ---------------------------------------------------------------------------
# Path setup — allow imports from src package
# ---------------------------------------------------------------------------
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src import reset_token_service as reset_token_service_module
from src.password_validator import validate_password
from src.rate_limiter import RateLimiter
from src.reset_token_service import TOKEN_TTL_SECONDS, ResetTokenService
from src.audit_logger import AuditLogger
from src.email_service import EmailServiceAdapter
from src.auth_api import handle_reset_request, handle_reset_confirm


# ===========================================================================
# PasswordValidator
# ===========================================================================

class TestPasswordValidator:
    def test_valid_password(self):
        result = validate_password("Str0ng!Pass")
        assert result.valid is True
        assert result.violations == []

    def test_too_short(self):
        result = validate_password("Sh0rt!")
        assert result.valid is False
        assert any("8 characters" in v for v in result.violations)

    def test_missing_uppercase(self):
        result = validate_password("str0ng!pass")
        assert result.valid is False
        assert any("uppercase" in v for v in result.violations)

    def test_missing_lowercase(self):
        result = validate_password("STR0NG!PASS")
        assert result.valid is False
        assert any("lowercase" in v for v in result.violations)

    def test_missing_digit(self):
        result = validate_password("Strong!Pass")
        assert result.valid is False
        assert any("digit" in v for v in result.violations)

    def test_missing_special(self):
        result = validate_password("Str0ngPass1")
        assert result.valid is False
        assert any("special" in v for v in result.violations)

    def test_non_string_input(self):
        result = validate_password(12345)  # type: ignore[arg-type]
        assert result.valid is False


# ===========================================================================
# RateLimiter
# ===========================================================================

class TestRateLimiter:
    def test_allows_within_limit(self):
        rl = RateLimiter(max_requests=3, window_seconds=60)
        assert rl.is_allowed("user@example.com") is True
        assert rl.is_allowed("user@example.com") is True
        assert rl.is_allowed("user@example.com") is True

    def test_blocks_on_limit_exceeded(self):
        rl = RateLimiter(max_requests=3, window_seconds=60)
        for _ in range(3):
            rl.is_allowed("user@example.com")
        assert rl.is_allowed("user@example.com") is False

    def test_reset_clears_counter(self):
        rl = RateLimiter(max_requests=1, window_seconds=60)
        rl.is_allowed("user@example.com")
        assert rl.is_allowed("user@example.com") is False
        rl.reset("user@example.com")
        assert rl.is_allowed("user@example.com") is True

    def test_different_emails_are_independent(self):
        rl = RateLimiter(max_requests=1, window_seconds=60)
        rl.is_allowed("a@example.com")
        assert rl.is_allowed("a@example.com") is False
        assert rl.is_allowed("b@example.com") is True


# ===========================================================================
# ResetTokenService
# ===========================================================================

class TestResetTokenService:
    def test_issue_returns_raw_token(self):
        svc = ResetTokenService()
        token = svc.issue("user-1")
        assert isinstance(token, str)
        assert len(token) > 20

    def test_validate_valid_token(self):
        svc = ResetTokenService()
        token = svc.issue("user-1")
        assert svc.validate(token) == "user-1"

    def test_validate_invalid_token(self):
        svc = ResetTokenService()
        assert svc.validate("not-a-real-token") is None

    def test_validate_expired_token(self, monkeypatch):
        svc = ResetTokenService(ttl_seconds=1)
        token = svc.issue("user-1")
        # Advance monotonic clock past expiry
        original = time.monotonic
        monkeypatch.setattr(time, "monotonic", lambda: original() + 2)
        assert svc.validate(token) is None

    def test_token_consumed_on_first_use(self):
        svc = ResetTokenService()
        token = svc.issue("user-1")
        assert svc.consume(token) is True
        # Second consume must fail (replay prevention)
        assert svc.consume(token) is False

    def test_validate_returns_none_after_consume(self):
        svc = ResetTokenService()
        token = svc.issue("user-1")
        svc.consume(token)
        assert svc.validate(token) is None


# ===========================================================================
# AuditLogger — sanitisation
# ===========================================================================

class TestAuditLogger:
    def _make_logger(self):
        sink = StringIO()
        return AuditLogger(sink), sink

    def test_reset_requested_logged(self):
        import json
        logger, sink = self._make_logger()
        logger.reset_requested("emailhash", "iphash", rate_limited=False)
        record = json.loads(sink.getvalue().strip())
        assert record["event"] == "password_reset_requested"
        assert "token" not in record
        assert "password" not in record

    def test_password_changed_logged(self):
        import json
        logger, sink = self._make_logger()
        logger.password_changed("user-42", "iphash")
        record = json.loads(sink.getvalue().strip())
        assert record["event"] == "password_changed"
        assert record["user_id"] == "user-42"

    def test_sanitise_redacts_sensitive_keys(self):
        """AuditLogger must redact 'token' and 'password' fields."""
        import json
        from audit_logger import _sanitise
        data = {"token": "secret-token", "password": "my-secret", "user_id": "u1"}
        sanitised = _sanitise(data)
        assert sanitised["token"] == "<REDACTED>"
        assert sanitised["password"] == "<REDACTED>"
        assert sanitised["user_id"] == "u1"


# ===========================================================================
# handle_reset_request
# ===========================================================================

def _make_user_store(user=None):
    store = MagicMock()
    store.find_by_email.return_value = user
    return store


def _make_email_adapter():
    provider = MagicMock()
    adapter = EmailServiceAdapter(provider=provider, base_url="https://app.example.com")
    return adapter, provider


class TestHandleResetRequest:
    def _base_deps(self, user=None):
        user_store = _make_user_store(user)
        token_service = ResetTokenService()
        email_adapter, provider = _make_email_adapter()
        rate_limiter = RateLimiter(max_requests=3, window_seconds=60)
        audit_logger = AuditLogger(StringIO())
        return dict(
            user_store=user_store,
            token_service=token_service,
            email_adapter=email_adapter,
            rate_limiter=rate_limiter,
            audit_logger=audit_logger,
        ), provider

    def test_happy_path_returns_200(self):
        deps, provider = self._base_deps(user={"id": "u1", "email": "a@b.com"})
        status, body = handle_reset_request(request_body={"email": "a@b.com"}, **deps)
        assert status == 200
        assert "message" in body
        provider.send.assert_called_once()

    def test_unknown_email_returns_200_generic(self):
        """Unknown email must still return 200 (no enumeration — FR3)."""
        deps, provider = self._base_deps(user=None)
        status, body = handle_reset_request(request_body={"email": "unknown@b.com"}, **deps)
        assert status == 200
        assert "message" in body
        provider.send.assert_not_called()

    def test_rate_limited_returns_200_generic(self):
        deps, provider = self._base_deps(user={"id": "u1", "email": "a@b.com"})
        deps["rate_limiter"] = RateLimiter(max_requests=0, window_seconds=60)
        status, body = handle_reset_request(request_body={"email": "a@b.com"}, **deps)
        assert status == 200
        provider.send.assert_not_called()

    def test_missing_email_returns_400(self):
        deps, _ = self._base_deps()
        status, body = handle_reset_request(request_body={}, **deps)
        assert status == 400


# ===========================================================================
# handle_reset_confirm
# ===========================================================================

def _make_session_manager():
    sm = MagicMock()
    return sm


def _make_hasher():
    hasher = MagicMock()
    hasher.hash.side_effect = lambda pw: f"hashed:{pw}"
    return hasher


class TestHandleResetConfirm:
    def _base_deps(self, user_id="u1"):
        token_service = ResetTokenService()
        raw_token = token_service.issue(user_id)
        user_store = MagicMock()
        user_store.find_by_id.return_value = {"id": user_id, "email": "a@b.com"}
        session_manager = _make_session_manager()
        email_adapter, provider = _make_email_adapter()
        password_hasher = _make_hasher()
        audit_logger = AuditLogger(StringIO())
        return (
            raw_token,
            dict(
                token_service=token_service,
                user_store=user_store,
                session_manager=session_manager,
                email_adapter=email_adapter,
                password_hasher=password_hasher,
                audit_logger=audit_logger,
            ),
            provider,
        )

    def test_happy_path(self):
        raw_token, deps, provider = self._base_deps()
        status, body = handle_reset_confirm(
            request_body={"token": raw_token, "new_password": "NewP@ss1"},
            **deps,
        )
        assert status == 200
        deps["user_store"].update_password_hash.assert_called_once()
        deps["session_manager"].invalidate_all_sessions.assert_called_once_with("u1")

    def test_invalid_token_returns_400(self):
        _, deps, _ = self._base_deps()
        status, body = handle_reset_confirm(
            request_body={"token": "bad-token", "new_password": "NewP@ss1"},
            **deps,
        )
        assert status == 400

    def test_replay_returns_400(self):
        raw_token, deps, _ = self._base_deps()
        # First use
        handle_reset_confirm(
            request_body={"token": raw_token, "new_password": "NewP@ss1"},
            **deps,
        )
        # Replay
        status, body = handle_reset_confirm(
            request_body={"token": raw_token, "new_password": "NewP@ss1"},
            **deps,
        )
        assert status == 400

    def test_weak_password_returns_422(self):
        raw_token, deps, _ = self._base_deps()
        status, body = handle_reset_confirm(
            request_body={"token": raw_token, "new_password": "weak"},
            **deps,
        )
        assert status == 422
        assert "violations" in body

    def test_expired_token_returns_400(self, monkeypatch):
        token_service = ResetTokenService(ttl_seconds=1)
        raw_token = token_service.issue("u1")
        original = time.monotonic
        monkeypatch.setattr(time, "monotonic", lambda: original() + 2)

        deps = dict(
            token_service=token_service,
            user_store=MagicMock(),
            session_manager=_make_session_manager(),
            email_adapter=_make_email_adapter()[0],
            password_hasher=_make_hasher(),
            audit_logger=AuditLogger(StringIO()),
        )
        status, body = handle_reset_confirm(
            request_body={"token": raw_token, "new_password": "NewP@ss1"},
            **deps,
        )
        assert status == 400

    def test_missing_fields_returns_400(self):
        _, deps, _ = self._base_deps()
        status, body = handle_reset_confirm(request_body={}, **deps)
        assert status == 400


# ===========================================================================
# T13 (Condition 5a) — TOKEN_TTL_SECONDS == 1800, expiry enforced at boundary
# ===========================================================================

class TestTokenTtlBoundary:
    def test_ttl_constant_is_1800_seconds(self):
        assert TOKEN_TTL_SECONDS == 1800

    def test_default_service_uses_1800_second_ttl(self):
        svc = ResetTokenService()
        assert svc._ttl == 1800

    def test_token_valid_one_second_before_expiry(self, monkeypatch):
        svc = ResetTokenService(ttl_seconds=1800)
        token = svc.issue("user-1")
        original = time.monotonic
        monkeypatch.setattr(time, "monotonic", lambda: original() + 1799)
        assert svc.validate(token) == "user-1"

    def test_token_expired_one_second_after_expiry(self, monkeypatch):
        svc = ResetTokenService(ttl_seconds=1800)
        token = svc.issue("user-1")
        original = time.monotonic
        monkeypatch.setattr(time, "monotonic", lambda: original() + 1801)
        assert svc.validate(token) is None

    def test_token_expired_exactly_at_boundary(self, monkeypatch):
        """expires_at = issue_time + ttl; strictly-greater-than comparison
        means the exact boundary instant is still valid, one tick later is not."""
        issue_time = time.monotonic()
        monkeypatch.setattr(time, "monotonic", lambda: issue_time)
        svc = ResetTokenService(ttl_seconds=1800)
        token = svc.issue("user-1")

        monkeypatch.setattr(time, "monotonic", lambda: issue_time + 1800)
        assert svc.validate(token) == "user-1"

        monkeypatch.setattr(time, "monotonic", lambda: issue_time + 1800.001)
        assert svc.validate(token) is None


# ===========================================================================
# T14 (Condition 5b) — token comparison uses hmac.compare_digest, never ==
# ===========================================================================

class TestTokenComparisonUsesConstantTimeCompare:
    def test_module_imports_hmac(self):
        assert hasattr(reset_token_service_module, "hmac")

    def test_find_record_uses_compare_digest(self):
        import inspect

        source = inspect.getsource(reset_token_service_module.ResetTokenService._find_record)
        assert "hmac.compare_digest" in source

    def test_source_file_never_uses_raw_equality_for_hash_lookup(self):
        """Static check: the module must not compare hashes with a bare
        ``==``/``!=`` operator — every hash comparison must go through
        ``hmac.compare_digest``."""
        module_path = Path(reset_token_service_module.__file__)
        source = module_path.read_text(encoding="utf-8")
        forbidden_patterns = ["hashed ==", "hashed !=", "stored_hash ==", "stored_hash !="]
        for pattern in forbidden_patterns:
            assert pattern not in source, f"found disallowed comparison: {pattern!r}"
        assert "hmac.compare_digest" in source

    def test_mismatched_token_is_rejected(self):
        svc = ResetTokenService()
        svc.issue("user-1")
        assert svc.validate("completely-different-token") is None


# ===========================================================================
# T15 (Condition 5c) — per-account and per-IP limits enforced independently
# ===========================================================================

class TestRateLimiterIndependentBuckets:
    def test_account_bucket_exhausted_does_not_block_other_accounts_same_ip(self):
        rl = RateLimiter(max_requests=1, window_seconds=60, ip_max_requests=10, ip_window_seconds=60)
        assert rl.is_allowed("victim@example.com") is True
        assert rl.is_allowed("victim@example.com") is False
        # A different account, from the same IP context, is unaffected.
        assert rl.is_allowed("other@example.com") is True

    def test_ip_bucket_exhausted_does_not_touch_account_bucket(self):
        rl = RateLimiter(max_requests=3, window_seconds=60, ip_max_requests=1, ip_window_seconds=60)
        assert rl.is_ip_allowed("10.0.0.1") is True
        assert rl.is_ip_allowed("10.0.0.1") is False
        # The account bucket for any email is tracked completely separately.
        assert rl.is_allowed("someone@example.com") is True

    def test_ip_limit_blocks_across_many_distinct_accounts(self):
        """A single IP hammering many different (possibly enumerated) accounts
        must still be capped by the per-IP bucket, independent of any one
        account's own bucket."""
        rl = RateLimiter(max_requests=100, window_seconds=60, ip_max_requests=10, ip_window_seconds=60)
        attacker_ip = "203.0.113.9"
        results = [rl.is_ip_allowed(attacker_ip) for _ in range(11)]
        assert results.count(True) == 10
        assert results[-1] is False

    def test_account_limit_blocks_repeated_requests_from_rotating_ips(self):
        """The account bucket caps a single victim account even if the
        requests arrive from many different IPs (each individually within
        its own per-IP allowance)."""
        rl = RateLimiter(max_requests=3, window_seconds=60, ip_max_requests=10, ip_window_seconds=60)
        victim = "victim@example.com"
        outcomes = []
        for i in range(4):
            outcomes.append(rl.is_allowed(victim))
            assert rl.is_ip_allowed(f"198.51.100.{i}") is True
        assert outcomes == [True, True, True, False]

    def test_default_limits_match_policy(self):
        rl = RateLimiter()
        assert rl._max_requests == 3
        assert rl._window_seconds == 15 * 60
        assert rl._ip_max_requests == 10
        assert rl._ip_window_seconds == 15 * 60


# ===========================================================================
# T16 (Condition 5d) — generic-response invariance across all branches
# ===========================================================================

class TestGenericResponseInvariance:
    def test_reset_request_response_identical_registered_vs_unregistered(self):
        registered_deps, provider_r = TestHandleResetRequest()._base_deps(
            user={"id": "u1", "email": "known@b.com"}
        )
        unregistered_deps, provider_u = TestHandleResetRequest()._base_deps(user=None)

        status_r, body_r = handle_reset_request(request_body={"email": "known@b.com"}, **registered_deps)
        status_u, body_u = handle_reset_request(request_body={"email": "unknown@b.com"}, **unregistered_deps)

        assert status_r == status_u == 200
        assert body_r == body_u

    def test_reset_request_response_identical_when_rate_limited(self):
        registered_deps, _ = TestHandleResetRequest()._base_deps(user={"id": "u1", "email": "known@b.com"})
        registered_deps["rate_limiter"] = RateLimiter(max_requests=0, window_seconds=60)
        status_rl, body_rl = handle_reset_request(request_body={"email": "known@b.com"}, **registered_deps)

        unregistered_deps, _ = TestHandleResetRequest()._base_deps(user=None)
        status_plain, body_plain = handle_reset_request(
            request_body={"email": "unknown@b.com"}, **unregistered_deps
        )

        assert status_rl == status_plain == 200
        assert body_rl == body_plain

    def test_reset_request_response_identical_when_ip_rate_limited(self):
        deps, _ = TestHandleResetRequest()._base_deps(user={"id": "u1", "email": "known@b.com"})
        deps["rate_limiter"] = RateLimiter(max_requests=100, window_seconds=60, ip_max_requests=0, ip_window_seconds=60)
        status_ip, body_ip = handle_reset_request(
            request_body={"email": "known@b.com"}, client_ip="1.2.3.4", **deps
        )

        unregistered_deps, _ = TestHandleResetRequest()._base_deps(user=None)
        status_plain, body_plain = handle_reset_request(
            request_body={"email": "unknown@b.com"}, **unregistered_deps
        )

        assert status_ip == status_plain == 200
        assert body_ip == body_plain

    def test_reset_confirm_response_identical_invalid_expired_and_replayed(self, monkeypatch):
        # Invalid (unknown) token.
        _, invalid_deps, _ = TestHandleResetConfirm()._base_deps()
        status_invalid, body_invalid = handle_reset_confirm(
            request_body={"token": "bad-token", "new_password": "NewP@ss1"}, **invalid_deps
        )

        # Expired token.
        expired_token_service = ResetTokenService(ttl_seconds=1)
        expired_token = expired_token_service.issue("u1")
        original = time.monotonic
        monkeypatch.setattr(time, "monotonic", lambda: original() + 2)
        expired_deps = dict(
            token_service=expired_token_service,
            user_store=MagicMock(),
            session_manager=_make_session_manager(),
            email_adapter=_make_email_adapter()[0],
            password_hasher=_make_hasher(),
            audit_logger=AuditLogger(StringIO()),
        )
        status_expired, body_expired = handle_reset_confirm(
            request_body={"token": expired_token, "new_password": "NewP@ss1"}, **expired_deps
        )
        monkeypatch.setattr(time, "monotonic", original)

        # Replayed (already-used) token.
        replay_token, replay_deps, _ = TestHandleResetConfirm()._base_deps()
        handle_reset_confirm(
            request_body={"token": replay_token, "new_password": "NewP@ss1"}, **replay_deps
        )
        status_replayed, body_replayed = handle_reset_confirm(
            request_body={"token": replay_token, "new_password": "NewP@ss1"}, **replay_deps
        )

        assert status_invalid == status_expired == status_replayed == 400
        assert body_invalid == body_expired == body_replayed
