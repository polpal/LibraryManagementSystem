from app.models import db
from datetime import datetime


class UserSession(db.Model):

    __tablename__ = "user_sessions"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer, db.ForeignKey("user.id"), nullable=False, index=True
    )

    session_token = db.Column(db.String(64), unique=True, nullable=False)

    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    last_activity = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    expires_at = db.Column(db.DateTime, nullable=False)

    is_active = db.Column(db.Boolean, nullable=False, default=True)

    def __repr__(self):

        return f"<UserSession {self.user_id}>"
