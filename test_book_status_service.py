from itertools import product

from app.constants.book_status import BookStatus
from app.services.book_status_service import (
    is_valid_status_transition,
)

EXPECTED_TRANSITIONS = {
    ("Available", "Issued"),
    ("Available", "Damaged"),
    ("Available", "Lost"),
    ("Available", "Withdrawn"),
    ("Issued", "Available"),
    ("Damaged", "Available"),
    ("Damaged", "Withdrawn"),
    ("Damaged", "Discarded"),
    ("Lost", "Available"),
    ("Lost", "Withdrawn"),
    ("Lost", "Discarded"),
    ("Withdrawn", "Available"),
    ("Withdrawn", "Discarded"),
}


passed = 0

for current_status, new_status in product(
    BookStatus.ALL,
    repeat=2,
):

    expected = (
        current_status,
        new_status,
    ) in EXPECTED_TRANSITIONS

    actual = is_valid_status_transition(
        current_status,
        new_status,
    )

    assert actual == expected, f"Failed: {current_status} -> {new_status}"

    print(f"PASS: {current_status:12} -> " f"{new_status:12} | {actual}")

    passed += 1


assert not is_valid_status_transition("Invalid", "Available")

assert not is_valid_status_transition("Available", "Invalid")

assert not is_valid_status_transition(None, "Available")

assert not is_valid_status_transition("Available", None)

passed += 4

print()
print(f"Total tests passed: {passed}")
print("All lifecycle transition tests passed!")
