from flask import session
from flask_login import current_user
from flask_socketio import join_room
from app.extensions import socketio
from app.utils.session_manager import is_session_valid
from app.utils.logger import logger


@socketio.on("connect")
def handle_connect():

    if not current_user.is_authenticated:
        logger.warning("Rejected unauthenticated Socket.IO connection.")
        return False

    browser_token = session.get("active_session_token")

    if not is_session_valid(current_user, browser_token):
        logger.warning(
            "Rejected Socket.IO connection with invalid session for user ID: %s",
            current_user.id,
        )
        return False

    # Join private session room
    room = f"session:{browser_token}"
    join_room(room)

    # Join role-based notification room
    if current_user.role in ("Admin", "Librarian", "Member"):
        join_room(f"role:{current_user.role}")

    # Join private user notification room
    join_room(f"user:{current_user.id}")

    logger.info(
        "Socket.IO connected for user ID: %s",
        current_user.id,
    )


@socketio.on("disconnect")
def handle_disconnect():
    logger.info("Socket.IO client disconnected")
