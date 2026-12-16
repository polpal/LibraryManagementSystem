from app.extensions import socketio
from app.utils.logger import logger


def notify_dashboard_update(
    user_id=None,
    admin_only=False,
    include_members=False,
):
    """
    Notify connected clients to refresh their dashboards.

    By default, notify Admin and Librarian users.

    If user_id is provided, also notify that specific user.

    If include_members is True, notify all members.

    If admin_only is True, notify only administrators.
    """

    rooms = ["role:Admin"]

    if not admin_only:

        rooms.append("role:Librarian")

        if include_members:
            rooms.append("role:Member")

        if user_id is not None:
            rooms.append(f"user:{user_id}")

    try:
        socketio.emit(
            "dashboard_updated",
            to=rooms,
        )

        logger.info(
            "Dashboard update notification sent to rooms: %s",
            rooms,
        )

    except Exception:
        logger.exception("Failed to send dashboard update notification.")


def notify_books_update():
    """
    Notify connected users to refresh their Books table.
    """

    rooms = [
        "role:Admin",
        "role:Librarian",
        "role:Member",
    ]

    try:

        socketio.emit(
            "books_updated",
            to=rooms,
        )

        logger.info(
            "Books update notification sent to rooms: %s",
            rooms,
        )

    except Exception:

        logger.exception("Failed to send Books update notification.")
