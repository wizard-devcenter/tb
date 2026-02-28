from werkzeug.security import generate_password_hash

from app import create_app


def build_app(tmp_path):
    app = create_app()
    app.config.update(
        TESTING=True,
        DATABASE=str(tmp_path / "test.db"),
        SECRET_KEY="test-key",
        ADMIN_USERNAME="admin",
        ADMIN_PASSWORD_HASH=generate_password_hash("secret"),
    )

    with app.app_context():
        from app import init_db

        init_db(app.config["DATABASE"])

    return app


def test_public_page_is_open(tmp_path):
    app = build_app(tmp_path)
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert "fără parolă" in response.get_data(as_text=True)


def test_admin_requires_login(tmp_path):
    app = build_app(tmp_path)
    client = app.test_client()

    response = client.get("/admin")

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_add_chest_after_login(tmp_path):
    app = build_app(tmp_path)
    client = app.test_client()

    login_response = client.post(
        "/login",
        data={"username": "admin", "password": "secret"},
        follow_redirects=True,
    )
    assert login_response.status_code == 200

    add_response = client.post(
        "/admin/chests",
        data={"chest_type": "Golden Chest", "amount": "3"},
        follow_redirects=True,
    )

    page = add_response.get_data(as_text=True)
    assert add_response.status_code == 200
    assert "Golden Chest" in page
    assert "3" in page
