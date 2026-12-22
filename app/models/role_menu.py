# app/models/role_menu.py

from . import db


class RoleMenu(db.Model):

    __tablename__ = "role_menus"

    __table_args__ = (
        db.UniqueConstraint(
            "role_name",
            "menu_id",
            name="uq_role_menu_role_name_menu_id",
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    role_name = db.Column(
        db.String(50),
        nullable=False,
    )

    menu_id = db.Column(
        db.Integer,
        db.ForeignKey("menus.id"),
        nullable=False,
        index=True,
    )

    menu = db.relationship(
        "Menu",
        backref="role_menus",
    )

    def __repr__(self):

        return f"<RoleMenu {self.role_name}>"
