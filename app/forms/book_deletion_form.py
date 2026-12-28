from flask_wtf import FlaskForm

from wtforms import (
    TextAreaField,
    HiddenField,
    BooleanField,
    SubmitField,
)

from wtforms.validators import (
    DataRequired,
    Length,
)


class BookDeletionForm(FlaskForm):

    expected_serial_no = HiddenField(
        validators=[
            DataRequired(message="Book serial number is required."),
            Length(max=50),
        ],
    )

    reason = TextAreaField(
        "Reason for Permanent Deletion",
        validators=[
            DataRequired(message="Please provide a reason for deletion."),
            Length(
                max=500,
                message="Reason cannot exceed 500 characters.",
            ),
        ],
    )

    confirm_deletion = BooleanField(
        "I understand that this action is irreversible.",
        validators=[
            DataRequired(message="Please confirm permanent deletion."),
        ],
    )

    submit = SubmitField("Permanently Delete")
