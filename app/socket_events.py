from flask import session
from flask_login import current_user
from flask_socketio import join_room

from app.extensions import socketio
from app.utils.session_manager import is_session_valid


@socketio.on("connect")
def handle_connect():

    if not current_user.is_authenticated:
        return False

    browser_token = session.get("active_session_token")

    if not is_session_valid(current_user, browser_token):
        return False

    room = f"session:{browser_token}"

    join_room(room)

    print(f"Socket.IO connected for user ID: {current_user.id}")


@socketio.on("disconnect")
def handle_disconnect():

    print("Socket.IO client disconnected")
