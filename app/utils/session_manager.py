import secrets
import hmac

from datetime import datetime, timedelta

from flask import current_app
from sqlalchemy import text

from ..models import db, UserSession

ACTIVITY_UPDATE_INTERVAL = timedelta(seconds=60)


def generate_session_token():
    """Generate a secure random session token."""

    return secrets.token_hex(32)


def get_session_timeout():
    """Return the configured session timeout."""

    return current_app.config["PERMANENT_SESSION_LIFETIME"]


def has_active_session(user):
    """Check whether the user has a valid active session."""

    now = datetime.utcnow()

    active_session = UserSession.query.filter(
        UserSession.user_id == user.id,
        UserSession.is_active.is_(True),
        UserSession.expires_at > now,
    ).first()

    if active_session:
        return True

    try:
        # Deactivate expired or stale sessions.
        UserSession.query.filter_by(
            user_id=user.id,
            is_active=True,
        ).update(
            {"is_active": False},
            synchronize_session=False,
        )

        user.active_session_token = None

        db.session.commit()

        return False

    except Exception:
        db.session.rollback()
        raise


def activate_session(user, token):
    """
    Atomically create a session only if no active session exists.

    Returns:
        True: Session activated.
        False: Another active session already exists.
    """

    try:
        # Acquire SQLite write lock.
        db.session.execute(text("BEGIN IMMEDIATE"))

        now = datetime.utcnow()

        active_session = UserSession.query.filter(
            UserSession.user_id == user.id,
            UserSession.is_active.is_(True),
            UserSession.expires_at > now,
        ).first()

        # Do not replace an existing active session.
        if active_session:
            db.session.rollback()
            return False

        # Deactivate expired or stale sessions.
        UserSession.query.filter_by(
            user_id=user.id,
            is_active=True,
        ).update(
            {"is_active": False},
            synchronize_session=False,
        )

        user.active_session_token = token

        new_session = UserSession(
            user_id=user.id,
            session_token=token,
            created_at=now,
            last_activity=now,
            expires_at=now + get_session_timeout(),
            is_active=True,
        )

        db.session.add(new_session)
        db.session.commit()

        return True

    except Exception:
        db.session.rollback()
        raise


def replace_active_session(user, token):
    """
    Atomically replace the previous session after user confirmation.
    """

    try:
        # Acquire SQLite write lock.
        db.session.execute(text("BEGIN IMMEDIATE"))

        now = datetime.utcnow()

        # Terminate all previous sessions.
        UserSession.query.filter_by(
            user_id=user.id,
            is_active=True,
        ).update(
            {"is_active": False},
            synchronize_session=False,
        )

        # Set the new active session token.
        user.active_session_token = token

        new_session = UserSession(
            user_id=user.id,
            session_token=token,
            created_at=now,
            last_activity=now,
            expires_at=now + get_session_timeout(),
            is_active=True,
        )

        db.session.add(new_session)
        db.session.commit()

        return True

    except Exception:
        db.session.rollback()
        raise


def is_session_valid(user, browser_token):
    """Validate a browser session and renew its timeout."""

    if not user or not browser_token:
        return False

    if not user.active_session_token:
        return False

    if not hmac.compare_digest(
        user.active_session_token,
        browser_token,
    ):
        return False

    try:
        active_session = UserSession.query.filter_by(
            user_id=user.id,
            session_token=browser_token,
            is_active=True,
        ).first()

        if not active_session:
            return False

        now = datetime.utcnow()

        # Expired session.
        if now >= active_session.expires_at:

            active_session.is_active = False
            user.active_session_token = None

            db.session.commit()

            return False

        # Renew session timeout periodically.
        if now - active_session.last_activity >= ACTIVITY_UPDATE_INTERVAL:

            active_session.last_activity = now
            active_session.expires_at = now + get_session_timeout()

            db.session.commit()

        return True

    except Exception:
        db.session.rollback()
        raise


def invalidate_session(user, browser_token):
    """Invalidate only the session belonging to this browser."""

    if not user or not browser_token:
        return False

    if not user.active_session_token:
        return False

    if not hmac.compare_digest(
        user.active_session_token,
        browser_token,
    ):
        return False

    try:
        active_session = UserSession.query.filter_by(
            user_id=user.id,
            session_token=browser_token,
            is_active=True,
        ).first()

        if active_session:
            active_session.is_active = False

        user.active_session_token = None

        db.session.commit()

        return True

    except Exception:
        db.session.rollback()
        raise
