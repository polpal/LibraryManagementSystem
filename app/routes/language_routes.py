from flask import (
    Blueprint,
    session,
    redirect,
    url_for,
    abort,
)

from app.forms.language_form import LanguageForm
from app.utils.redirect_manager import is_safe_redirect_url

language_bp = Blueprint("language", __name__)


@language_bp.route("/set-language", methods=["POST"])
def set_language():

    form = LanguageForm()

    if not form.validate_on_submit():
        abort(400)

    session["language"] = form.language.data

    next_url = form.next_url.data

    if is_safe_redirect_url(next_url):
        return redirect(next_url, code=303)

    return redirect(url_for("main.index"), code=303)
