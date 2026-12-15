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


MANUAL_STATUS_TRANSITIONS = {
    BookStatus.AVAILABLE: (
        BookStatus.DAMAGED,
        BookStatus.LOST,
        BookStatus.WITHDRAWN,
    ),
    BookStatus.ISSUED: (),
    BookStatus.DAMAGED: (
        BookStatus.AVAILABLE,
        BookStatus.WITHDRAWN,
    ),
    BookStatus.LOST: (
        BookStatus.AVAILABLE,
        BookStatus.WITHDRAWN,
    ),
    BookStatus.WITHDRAWN: (BookStatus.AVAILABLE,),
    BookStatus.DISCARDED: (),
}


def get_allowed_manual_statuses(current_status):

    allowed_statuses = MANUAL_STATUS_TRANSITIONS.get(current_status, ())

    result = []

    for new_status in allowed_statuses:

        if is_valid_status_transition(current_status, new_status):

            result.append(new_status)

    return tuple(result)


def is_valid_manual_status_transition(current_status, new_status):

    allowed_statuses = get_allowed_manual_statuses(current_status)

    return new_status in allowed_statuses
