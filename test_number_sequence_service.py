from app import create_app
from app.models import db, NumberSequence
from app.services.number_sequence_service import get_next_number

app = create_app()


with app.app_context():

    sequence = NumberSequence.query.filter_by(sequence_name="BOOK_SERIAL").one()

    original_number = sequence.last_number

    print("Original sequence:", original_number)

    try:

        first_number = get_next_number("BOOK_SERIAL")
        print("First allocated number:", first_number)

        second_number = get_next_number("BOOK_SERIAL")
        print("Second allocated number:", second_number)

        assert first_number == original_number + 1
        assert second_number == original_number + 2

        print("Sequential allocation test: PASSED")

    finally:

        db.session.rollback()

    sequence = NumberSequence.query.filter_by(sequence_name="BOOK_SERIAL").one()

    print("Sequence after rollback:", sequence.last_number)

    assert sequence.last_number == original_number

    print("Rollback test: PASSED")
    # Test an invalid sequence name.
    try:

        get_next_number("INVALID_SEQUENCE")

    except ValueError as error:

        print("Expected error:", error)
        print("Invalid sequence test: PASSED")

    else:

        raise AssertionError("Expected ValueError was not raised.")

    finally:

        db.session.rollback()
