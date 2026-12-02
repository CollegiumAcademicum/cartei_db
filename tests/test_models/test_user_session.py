from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from cartei_db.enums import SessionEndReason
from cartei_db.models.user_session import UserSession

T = datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc)


def _session(key, **kw):
    return UserSession(session_key=key, username="u", created_at=T, **kw)


def test_active_session_has_no_end(session):
    s = _session("active")
    session.add(s); session.flush()
    assert s.ended_at is None and s.end_reason is None


@pytest.mark.parametrize("reason", list(SessionEndReason))
def test_ended_session_keeps_reason(session, reason):
    s = _session(f"ended_{reason.value}", ended_at=T, end_reason=reason)
    session.add(s); session.flush()
    assert session.get(UserSession, s.id).end_reason == reason


@pytest.mark.parametrize("kw", [{"ended_at": T}, {"end_reason": SessionEndReason.LOGOUT}])
def test_end_time_and_reason_go_together(session, kw):
    session.add(_session("half", **kw))
    with pytest.raises(IntegrityError):
        session.flush()


def test_end_reason_values():
    assert {r.value for r in SessionEndReason} == {"LOGOUT", "REVOKED", "EXPIRED"}
