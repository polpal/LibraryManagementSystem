from flask import current_app
from flask_wtf import FlaskForm
from wtforms import SelectField, HiddenField
from wtforms.validators import DataRequired


class LanguageForm(FlaskForm):

    language = SelectField(
        "Language",
        validators=[DataRequired()],
    )

    next_url = HiddenField()

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        self.language.choices = list(current_app.config["LANGUAGES"].items())
