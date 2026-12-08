from sqlalchemy import update

from app.models import db, NumberSequence


def get_next_number(sequence_name: str) -> int:
    """
    Atomically allocate the next number for a registered sequence.

    The caller is responsible for committing or rolling back
    the database transaction.
    """

    statement = (
        update(NumberSequence)
        .where(NumberSequence.sequence_name == sequence_name)
        .values(last_number=NumberSequence.last_number + 1)
        .returning(NumberSequence.last_number)
    )

    next_number = db.session.execute(statement).scalar_one_or_none()

    if next_number is None:
        raise ValueError(f"Number sequence '{sequence_name}' does not exist.")

    return next_number
