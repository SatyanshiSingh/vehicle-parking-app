from helpers import login, register

from parking.extensions import db
from parking.models import User
from parking.services import demo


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


def test_account_cards_do_not_change_access(app):
    visitor = app.test_client()
    assert b"Create a driver account" in visitor.get("/login").data
    assert b"Create a driver account" not in visitor.get("/login?as=admin").data
    register(app.test_client())
    response = visitor.post(
        "/login?as=admin", data={"email": "asha@example.com", "password": "parking-pass"}
    )
    assert response.headers["Location"] == "/my/"
    assert visitor.get("/admin/").status_code == 403


def test_admin_card_fills_in_only_the_demo_login(app):
    page = app.test_client().get("/login?as=admin").data
    assert b'value="admin@parking.local"' in page and b'value="admin123"' in page
    assert b"admin123" not in app.test_client().get("/login").data
    with app.app_context():
        db.session.scalar(db.select(User).filter_by(role="admin")).set_password("my-own-pass")
        db.session.commit()
    page = app.test_client().get("/login?as=admin").data
    assert b"admin123" not in page and b"my-own-pass" not in page


def test_demo_drivers_are_listed_and_filled_in(app):
    register(app.test_client(), password=demo.DRIVER_PASSWORD,
             confirm_password=demo.DRIVER_PASSWORD)
    register(app.test_client(), email="real@person.test", full_name="Real Person")
    with app.app_context():
        ids = {u.email: u.id for u in db.session.scalars(db.select(User))}
    visitor = app.test_client()
    page = visitor.get("/login").data
    assert b"asha@example.com" in page and b"parking-demo" not in page
    assert b"real@person.test" not in page and b"admin@parking.local" not in page
    page = visitor.get(f"/login?demo={ids['asha@example.com']}").data
    assert b'value="asha@example.com"' in page and b'value="parking-demo"' in page
    for other in (ids["real@person.test"], ids["admin@parking.local"], "x"):
        assert b'value="parking-demo"' not in visitor.get(f"/login?demo={other}").data


def test_demo_driver_with_a_new_password_gets_only_the_email(app):
    register(app.test_client())
    with app.app_context():
        user_id = db.session.scalar(db.select(User.id).filter_by(email="asha@example.com"))
    page = app.test_client().get(f"/login?demo={user_id}").data
    assert b'value="asha@example.com"' in page and b"no longer uses" in page
    assert b"parking-demo" not in page and b"parking-pass" not in page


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
