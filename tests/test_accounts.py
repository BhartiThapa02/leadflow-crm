from rest_framework.test import APIClient

from accounts.models import Company, User

NEW = {"company": "Gamma", "name": "Gita", "email": "Gita@Gamma.example", "password": "a-Good-pass-42"}


def test_sign_up_log_in_refresh_and_log_out(db):
    client = APIClient()
    response = client.post("/api/auth/register/", NEW)
    assert response.status_code == 201
    assert response.data["user"]["role"] == "manager"

    client = APIClient()
    login = client.post("/api/auth/login/", {"email": "gita@gamma.EXAMPLE", "password": NEW["password"]})
    assert login.status_code == 200
    cookie = login.cookies["leadflow_refresh"]
    assert cookie["httponly"] and cookie["samesite"] == "Strict"
    assert "refresh" not in login.data

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {login.data['access']}")
    assert client.get("/api/leads/").status_code == 200
    client.credentials()
    assert client.post("/api/auth/refresh/").status_code == 200

    old_cookie = client.cookies["leadflow_refresh"].value
    client.post("/api/auth/logout/")
    client.cookies["leadflow_refresh"] = old_cookie
    assert client.post("/api/auth/refresh/").status_code == 401  # A stolen old cookie is useless.


def test_wrong_password_and_unknown_email_look_the_same(alpha):
    client = APIClient()
    wrong = client.post("/api/auth/login/", {"email": alpha.manager.email, "password": "nope"})
    unknown = client.post("/api/auth/login/", {"email": "who@x.example", "password": "nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.data == unknown.data


def test_weak_password_and_used_email_are_refused(alpha):
    client = APIClient()
    assert "password" in client.post("/api/auth/register/", {**NEW, "password": "12345678"}).data
    used = client.post("/api/auth/register/", {**NEW, "email": alpha.manager.email.upper()})
    assert "email" in used.data


def test_login_is_limited(alpha):
    client = APIClient()
    codes = [client.post("/api/auth/login/", {"email": "a@b.example"}).status_code for _ in range(11)]
    assert codes[-1] == 429


def test_login_is_limited_for_one_email_from_many_computers(alpha):
    codes = [
        APIClient(REMOTE_ADDR=f"10.0.0.{n}")
        .post("/api/auth/login/", {"email": alpha.manager.email, "password": "guess"})
        .status_code
        for n in range(21)
    ]
    assert codes[0] == 401
    assert codes[-1] == 429


def test_manager_adds_a_teammate_to_own_company(alpha):
    data = {"name": "Sam", "email": "sam@x.example", "password": "a-Good-pass-42", "role": "salesperson"}
    assert alpha.client().post("/api/auth/team/", data).status_code == 201
    assert User.objects.get(email="sam@x.example").company == alpha.company


def test_each_demo_visitor_gets_a_private_company(db):
    first = APIClient().post("/api/auth/demo/").data
    second = APIClient().post("/api/auth/demo/").data
    assert first["company"]["id"] != second["company"]["id"]
    assert Company.objects.get(pk=first["company"]["id"]).leads.count() == 9
