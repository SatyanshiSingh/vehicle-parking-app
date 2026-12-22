from helpers import login, register

from parking.extensions import db
from parking.models import User


def test_register_logs_in_and_saves_a_normal_user(app):
    client = app.test_client()
    # A posted role must be ignored.
    response = register(client, role="admin", email="Asha@Example.com")
    assert response.headers["Location"] == "/my/"
    with app.app_context():
        user = db.session.scalar(db.select(User).filter_by(email="asha@example.com"))
        assert user.role == "user"
    assert client.get("/my/").status_code == 200


def test_register_reports_bad_fields(app):
    response = register(app.test_client(), pin_code="12", confirm_password="other")
    assert response.status_code == 400
    assert b"6-digit pin code" in response.data
    assert b"passwords don&#39;t match" in response.data


def test_duplicate_email_is_refused(app):
    register(app.test_client())
    response = register(app.test_client(), email="ASHA@example.com")
    assert b"already exists" in response.data


def test_admin_login_and_wrong_password(app):
    client = app.test_client()
    assert login(client, password="nope").status_code == 401
    assert login(client).headers["Location"] == "/admin/"


def test_roles_cannot_open_each_others_pages(app):
    visitor, user, admin = (app.test_client() for _ in range(3))
    assert "/login" in visitor.get("/admin/").headers["Location"]
    register(user)
    login(admin)
    assert user.get("/admin/").status_code == 403
    assert admin.get("/my/").status_code == 403


def test_password_change_needs_current_password(app):
    client = app.test_client()
    register(client)
    form = {"full_name": "Asha R", "address": "2 Park Road", "pin_code": "400015",
            "new_password": "new-parking-pass", "current_password": "wrong"}
    assert client.post("/profile", data=form).status_code == 400
    form["current_password"] = "parking-pass"
    assert client.post("/profile", data=form).status_code == 302
    client.post("/logout")
    assert login(client, "asha@example.com", "new-parking-pass").status_code == 302


def test_forms_need_a_csrf_token(app):
    app.config["WTF_CSRF_ENABLED"] = True
    assert login(app.test_client()).status_code == 400
