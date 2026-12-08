from . import db


class NumberSequence(db.Model):

    __tablename__ = "number_sequences"

    id = db.Column(db.Integer, primary_key=True)

    sequence_name = db.Column(db.String(50), unique=True, nullable=False)

    last_number = db.Column(db.Integer, nullable=False, default=0)

    def __repr__(self):
        return f"<NumberSequence {self.sequence_name}: {self.last_number}>"
