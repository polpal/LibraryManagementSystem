from app.constants.book_status import BookStatus

from app.services.book_status_service import (
    get_allowed_manual_statuses,
    is_valid_manual_status_transition,
)

EXPECTED_MANUAL_TRANSITIONS = {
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


def test_manual_status_options():

    print("\nTesting manual status options...\n")

    for current_status, expected in EXPECTED_MANUAL_TRANSITIONS.items():

        actual = get_allowed_manual_statuses(current_status)

        assert actual == expected, (
            f"Unexpected options for {current_status}: " f"{actual}"
        )

        print(f"PASS: {current_status} -> {actual}")


def test_manual_status_transitions():

    print("\nTesting manual status transitions...\n")

    all_statuses = EXPECTED_MANUAL_TRANSITIONS.keys()

    for current_status in all_statuses:

        for new_status in all_statuses:

            expected = new_status in EXPECTED_MANUAL_TRANSITIONS[current_status]

            actual = is_valid_manual_status_transition(
                current_status,
                new_status,
            )

            assert actual == expected, (
                f"Unexpected result: " f"{current_status} -> {new_status}"
            )

            print(f"PASS: {current_status} -> " f"{new_status}: {actual}")


def test_invalid_statuses():

    print("\nTesting invalid statuses...\n")

    assert get_allowed_manual_statuses("Invalid") == ()

    assert not is_valid_manual_status_transition(
        BookStatus.AVAILABLE,
        "Invalid",
    )

    assert not is_valid_manual_status_transition(
        "Invalid",
        BookStatus.AVAILABLE,
    )

    print("PASS: Invalid statuses rejected")


if __name__ == "__main__":

    test_manual_status_options()
    test_manual_status_transitions()
    test_invalid_statuses()

    print("\nAll manual book status tests passed!")
