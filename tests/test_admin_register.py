from app.database.db import db
from app.models.user_model import User


def create_admin(username="existing", email="existing@example.com"):
    user = User(username=username, email=email, is_admin=True)
    user.set_password("password123")
    db.session.add(user)
    db.session.commit()
    return user


def test_admin_register_route_renders_when_no_admin_exists(client):
    response = client.get("/admin/register")

    assert response.status_code == 200
    assert b"Create Admin" in response.data


def test_admin_register_creates_first_admin_and_logs_in(client, session):
    response = client.post(
        "/admin/register",
        data={
            "username": "adminuser",
            "email": "admin@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
        follow_redirects=False,
    )

    user = session.query(User).filter_by(username="adminuser").one()
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/")
    assert user.is_admin is True


def test_admin_register_redirects_to_login_when_admin_exists(client):
    create_admin()

    response = client.get("/admin/register", follow_redirects=False)

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/admin/login")
