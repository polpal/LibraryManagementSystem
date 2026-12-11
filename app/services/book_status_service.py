from app.constants.book_status import BookStatus

ALLOWED_TRANSITIONS = {
    BookStatus.AVAILABLE: frozenset(
        {
            BookStatus.ISSUED,
            BookStatus.DAMAGED,
            BookStatus.LOST,
            BookStatus.WITHDRAWN,
        }
    ),
    BookStatus.ISSUED: frozenset(
        {
            BookStatus.AVAILABLE,
        }
    ),
    BookStatus.DAMAGED: frozenset(
        {
            BookStatus.AVAILABLE,
            BookStatus.WITHDRAWN,
            BookStatus.DISCARDED,
        }
    ),
    BookStatus.LOST: frozenset(
        {
            BookStatus.AVAILABLE,
            BookStatus.WITHDRAWN,
            BookStatus.DISCARDED,
        }
    ),
    BookStatus.WITHDRAWN: frozenset(
        {
            BookStatus.AVAILABLE,
            BookStatus.DISCARDED,
        }
    ),
    BookStatus.DISCARDED: frozenset(),
}


def is_valid_status_transition(current_status, new_status):

    allowed_statuses = ALLOWED_TRANSITIONS.get(
        current_status,
        frozenset(),
    )

    return new_status in allowed_statuses
