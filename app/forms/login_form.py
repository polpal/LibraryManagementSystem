from flask_wtf import FlaskForm
from flask_babel import lazy_gettext as _l

from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length


class LoginForm(FlaskForm):

    username = StringField(
        _l("Username"),
        render_kw={"placeholder": _l("Enter Username")},
        validators=[
            DataRequired(message=_l("Username is required.")),
            Length(max=50, message=_l("Username cannot exceed 50 characters.")),
        ],
    )

    password = PasswordField(
        _l("Password"),
        render_kw={"placeholder": _l("Enter Password")},
        validators=[DataRequired(message=_l("Password is required."))],
    )

    submit = SubmitField(_l("Login"))
