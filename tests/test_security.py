"""One company must never reach another company's data."""

import pytest
from rest_framework.test import APIClient

from ai.assistant import LeadTools
from ai.knowledge import find_facts
from ai.models import CompanyFact
from leads.models import Lead, Reply


def test_every_private_api_needs_a_login(db):
    for url in ["leads/", "dashboard/", "reminders/", "facts/", "quality/", "auth/team/"]:
        assert APIClient().get(f"/api/{url}").status_code == 401, url


def test_other_companys_lead_is_not_found(alpha, beta):
    client = alpha.client()
    url = f"/api/leads/{beta.lead.pk}/"
    assert client.get(url).status_code == 404
    assert client.patch(url, {"status": "won"}).status_code == 404
    assert client.delete(url).status_code == 404
    assert client.post(url + "notes/", {"text": "hi"}).status_code == 404
    assert client.post(url + "draft/").status_code == 404
    beta.lead.refresh_from_db()
    assert beta.lead.status == "new"


def test_lists_and_numbers_only_count_own_leads(alpha, beta):
    client = alpha.client()
    assert [x["name"] for x in client.get("/api/leads/").data["results"]] == ["Alpha Customer"]
    assert client.get("/api/dashboard/").data["counts"]["new"] == 1


def test_other_companys_reply_and_fact_are_not_found(alpha, beta):
    reply = Reply.objects.create(lead=beta.lead, body="Private", written_by="person")
    fact = CompanyFact.objects.create(company=beta.company, title="Price", content="Secret price")
    client = alpha.client()
    assert client.patch(f"/api/replies/{reply.pk}/", {"body": "x"}).status_code == 404
    assert client.post(f"/api/replies/{reply.pk}/").status_code == 404
    assert client.get(f"/api/facts/{fact.pk}/").status_code == 404
    assert find_facts(alpha.company, "secret price") == []


def test_lead_cannot_be_given_to_another_companys_user(alpha, beta):
    response = alpha.client().patch(f"/api/leads/{alpha.lead.pk}/", {"owner": beta.sales.pk})
    assert response.status_code == 400


def test_assistant_functions_only_see_own_company(alpha, beta):
    found = LeadTools(alpha.company).run("find_leads", {})
    assert [lead["name"] for lead in found["leads"]] == ["Alpha Customer"]
    # Even if the AI is tricked into naming another company, the function refuses.
    tricked = LeadTools(alpha.company).run("find_leads", {"company": beta.company.pk})
    assert "error" in tricked


def test_salesperson_cannot_do_manager_work(alpha):
    client = alpha.client(alpha.sales)
    assert client.delete(f"/api/leads/{alpha.lead.pk}/").status_code == 403
    assert client.post("/api/facts/", {"title": "a", "content": "b"}).status_code == 403
    assert client.post("/api/auth/team/", {}).status_code == 403
    assert client.patch("/api/auth/company/", {"name": "Mine"}).status_code == 403


@pytest.mark.parametrize("field,value", [("status", "won"), ("company", 1), ("owner", 1)])
def test_public_form_ignores_private_fields(alpha, field, value):
    data = {"name": "Eve", "email": "e@x.example", "message": "Hello you", field: value}
    response = APIClient().post(f"/api/enquiry/{alpha.company.form_key}/", data)
    assert response.status_code == 201
    lead = Lead.objects.get(name="Eve")
    assert (lead.status, lead.company, lead.owner) == ("new", alpha.company, None)
