from flask_wtf import FlaskForm

from wtforms import (
    SelectField,
    TextAreaField,
    SubmitField,
)

from wtforms.validators import (
    DataRequired,
    Length,
)


class BookStatusForm(FlaskForm):

    new_status = SelectField(
        "New Status",
        choices=[],
        validators=[DataRequired(message="Please select a new status.")],
    )

    reason = TextAreaField(
        "Reason for Status Change",
        validators=[
            DataRequired(message="Please provide a reason."),
            Length(
                max=500,
                message="Reason cannot exceed 500 characters.",
            ),
        ],
    )

    submit = SubmitField("Change Status")
