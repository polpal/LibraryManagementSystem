from flask_wtf import FlaskForm

from wtforms import (
    StringField,
    TextAreaField,
    SubmitField,
)

from wtforms.validators import (
    DataRequired,
    Length,
)


class BookDiscardRequestForm(FlaskForm):

    reason = TextAreaField(
        "Reason for Discard",
        validators=[
            DataRequired(message="Please provide a reason for discard."),
            Length(
                max=500,
                message="Reason cannot exceed 500 characters.",
            ),
        ],
    )

    submit = SubmitField("Request Discard")


class BookDiscardApprovalForm(FlaskForm):

    authority_reference = StringField(
        "Authority Reference",
        validators=[
            DataRequired(message="Please provide the authority reference."),
            Length(
                max=255,
                message="Authority reference cannot exceed 255 characters.",
            ),
        ],
    )

    submit = SubmitField("Approve Discard")


class BookDiscardRejectionForm(FlaskForm):

    remarks = TextAreaField(
        "Reason for Rejection",
        validators=[
            DataRequired(message="Please provide a reason for rejection."),
            Length(
                max=500,
                message="Remarks cannot exceed 500 characters.",
            ),
        ],
    )

    submit = SubmitField("Reject Discard")
