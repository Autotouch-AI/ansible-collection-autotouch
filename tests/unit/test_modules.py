# -*- coding: utf-8 -*-

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import json

import pytest
import yaml

from ansible_collections.nicolonic.outbound.plugins.module_utils.autotouch_api import (
    AutotouchClient,
)
from ansible_collections.nicolonic.outbound.plugins.modules import (
    auth_check as auth_check_mod,
    company as company_mod,
    lead as lead_mod,
)


class FakeResponse(object):
    def __init__(self, payload):
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self):
        return self._raw


class SequenceOpener(object):
    def __init__(self, responses):
        self._responses = list(responses)
        self.calls = []

    def __call__(self, url, method=None, headers=None, data=None, timeout=None, validate_certs=None):
        self.calls.append(
            {
                "url": url,
                "method": method,
                "headers": dict(headers or {}),
                "json": json.loads(data) if data is not None else None,
            }
        )
        return FakeResponse(self._responses.pop(0))


def test_auth_check_module_execution():
    opener = SequenceOpener([{"email": "ops@acme.com", "granted_scopes": ["leads:read"]}])
    client = AutotouchClient(api_key="secret", opener=opener)

    result = auth_check_mod.execute_auth_check(client)

    assert result["changed"] is False
    assert result["auth"]["email"] == "ops@acme.com"
    assert opener.calls[0]["method"] == "GET"
    assert opener.calls[0]["url"].endswith("/auth/check")


def test_lead_module_actions_and_check_mode():
    opener = SequenceOpener(
        [
            {"id": "lead_100", "email": "alex@acme.com"},
            {"id": "lead_100", "email": "alex@acme.com", "title": "VP Sales"},
            {"id": "lead_100", "title": "SVP Sales"},
            {"lead": {"id": "lead_100", "email_addresses": ["alex.r@acme.com"]}},
            {"leads": [{"id": "lead_100"}], "total": 1},
            {"deleted_count": 2},
        ]
    )
    client = AutotouchClient(api_key="secret", opener=opener)

    # Check mode create does not send HTTP request
    dry_create = lead_mod.execute_lead_action(
        client,
        {"action": "create", "email": "alex@acme.com", "first_name": "Alex"},
        check_mode=True,
    )
    assert dry_create["changed"] is True
    assert dry_create["request_payload"] == {"email": "alex@acme.com", "first_name": "Alex"}
    assert len(opener.calls) == 0

    # Real create
    created = lead_mod.execute_lead_action(
        client,
        {"action": "create", "email": "alex@acme.com", "first_name": "Alex"},
        check_mode=False,
    )
    assert created["changed"] is True
    assert created["lead_id"] == "lead_100"

    # Get works in check mode as read-only
    fetched = lead_mod.execute_lead_action(
        client,
        {"action": "get", "lead_id": "lead_100"},
        check_mode=True,
    )
    assert fetched["changed"] is False
    assert fetched["lead"]["title"] == "VP Sales"

    # Update rejects email/phones on PUT /leads/{id}
    with pytest.raises(ValueError, match="scalar profile fields only"):
        lead_mod.execute_lead_action(
            client,
            {"action": "update", "lead_id": "lead_100", "email": "other@acme.com"},
            check_mode=False,
        )

    # Real scalar update
    updated = lead_mod.execute_lead_action(
        client,
        {"action": "update", "lead_id": "lead_100", "title": "SVP Sales"},
        check_mode=False,
    )
    assert updated["changed"] is True
    assert opener.calls[2]["method"] == "PUT"
    assert opener.calls[2]["json"] == {"title": "SVP Sales"}

    # Add contact channels
    channels = lead_mod.execute_lead_action(
        client,
        {
            "action": "add_contact_channels",
            "lead_id": "lead_100",
            "emails": ["alex.r@acme.com"],
        },
        check_mode=False,
    )
    assert channels["changed"] is True
    assert opener.calls[3]["url"].endswith("/leads/lead_100/contact-channels")

    # Query
    queried = lead_mod.execute_lead_action(
        client,
        {"action": "query", "search": "acme.com", "limit": 25},
        check_mode=True,
    )
    assert queried["changed"] is False
    assert len(queried["leads"]) == 1

    # Delete combines lead_id and lead_ids into canonical selection.mode='ids'
    deleted = lead_mod.execute_lead_action(
        client,
        {"action": "delete", "lead_id": "lead_100", "lead_ids": ["lead_200"]},
        check_mode=False,
    )
    assert deleted["changed"] is True
    assert deleted["deleted_ids"] == ["lead_100", "lead_200"]
    assert opener.calls[5]["method"] == "POST"
    assert opener.calls[5]["url"].endswith("/leads/delete")
    assert opener.calls[5]["json"] == {
        "selection": {"mode": "ids", "ids": ["lead_100", "lead_200"]}
    }


def test_company_module_actions_and_check_mode():
    opener = SequenceOpener(
        [
            {"id": "comp_10", "name": "Acme Corp", "employee_count": "120"},
            {"id": "comp_10", "name": "Acme Corp"},
            {"id": "comp_10", "industry": "Enterprise SaaS"},
            {"companies": [{"id": "comp_10"}], "total": 1},
            {"deleted_count": 1},
        ]
    )
    client = AutotouchClient(api_key="secret", opener=opener)

    # Check mode create serializes employee_count as string
    dry_create = company_mod.execute_company_action(
        client,
        {"action": "create", "name": "Acme Corp", "domain": "acme.com", "employee_count": 120},
        check_mode=True,
    )
    assert dry_create["changed"] is True
    assert dry_create["request_payload"]["employee_count"] == "120"
    assert len(opener.calls) == 0

    # Real create
    created = company_mod.execute_company_action(
        client,
        {"action": "create", "name": "Acme Corp", "domain": "acme.com", "employee_count": 120},
        check_mode=False,
    )
    assert created["changed"] is True
    assert created["company_id"] == "comp_10"
    assert opener.calls[0]["json"]["employee_count"] == "120"

    # Get
    fetched = company_mod.execute_company_action(
        client,
        {"action": "get", "company_id": "comp_10"},
        check_mode=True,
    )
    assert fetched["changed"] is False
    assert fetched["company"]["id"] == "comp_10"

    # Update omits domain even when supplied
    updated = company_mod.execute_company_action(
        client,
        {
            "action": "update",
            "company_id": "comp_10",
            "domain": "ignored.example",
            "industry": "Enterprise SaaS",
        },
        check_mode=False,
    )
    assert updated["changed"] is True
    assert opener.calls[2]["method"] == "PATCH"
    assert opener.calls[2]["json"] == {"industry": "Enterprise SaaS"}
    assert "domain" not in opener.calls[2]["json"]

    # Query
    queried = company_mod.execute_company_action(
        client,
        {"action": "query", "search": "acme.com", "qualified_only": False, "limit": 25},
        check_mode=True,
    )
    assert queried["changed"] is False
    assert len(queried["companies"]) == 1

    # Delete uses canonical selection.mode='ids'
    deleted = company_mod.execute_company_action(
        client,
        {"action": "delete", "company_id": "comp_10"},
        check_mode=False,
    )
    assert deleted["changed"] is True
    assert deleted["deleted_ids"] == ["comp_10"]
    assert opener.calls[4]["method"] == "POST"
    assert opener.calls[4]["url"].endswith("/companies/delete")
    assert opener.calls[4]["json"] == {
        "selection": {"mode": "ids", "ids": ["comp_10"]}
    }


@pytest.mark.parametrize("module_obj", [auth_check_mod, lead_mod, company_mod])
def test_module_docstrings_are_valid_yaml(module_obj):
    docs = yaml.safe_load(module_obj.DOCUMENTATION)
    examples = yaml.safe_load(module_obj.EXAMPLES)
    returns = yaml.safe_load(module_obj.RETURN)

    assert isinstance(docs, dict)
    assert docs["version_added"] == "0.1.0"
    assert "api_key" in docs["options"]
    assert isinstance(examples, list) and len(examples) >= 1
    assert isinstance(returns, dict) and len(returns) >= 1
