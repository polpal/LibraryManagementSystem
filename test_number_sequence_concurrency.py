from concurrent.futures import ThreadPoolExecutor

from app import create_app
from app.models import db, NumberSequence
from app.services.number_sequence_service import get_next_number

app = create_app()

TEST_SEQUENCE = "TEST_CONCURRENT_SEQUENCE"


def allocate_number():

    with app.app_context():

        try:

            number = get_next_number(TEST_SEQUENCE)

            db.session.commit()

            return number

        except Exception:

            db.session.rollback()
            raise


with app.app_context():

    existing_sequence = NumberSequence.query.filter_by(
        sequence_name=TEST_SEQUENCE
    ).first()

    if existing_sequence is not None:
        raise RuntimeError("Test sequence already exists.")

    test_sequence = NumberSequence(
        sequence_name=TEST_SEQUENCE,
        last_number=0,
    )

    db.session.add(test_sequence)
    db.session.commit()

    try:

        with ThreadPoolExecutor(max_workers=5) as executor:

            results = list(
                executor.map(
                    lambda _: allocate_number(),
                    range(10),
                )
            )

        print("Allocated numbers:", results)
        print("Sorted numbers:", sorted(results))
        print("Total allocations:", len(results))
        print("Unique allocations:", len(set(results)))

        assert sorted(results) == list(range(1, 11))

        db.session.expire_all()

        sequence = NumberSequence.query.filter_by(sequence_name=TEST_SEQUENCE).one()

        print("Final sequence value:", sequence.last_number)

        assert sequence.last_number == 10

        print("Concurrent allocation test: PASSED")

    finally:

        db.session.rollback()

        NumberSequence.query.filter_by(sequence_name=TEST_SEQUENCE).delete()

        db.session.commit()

        print("Temporary test sequence removed.")
