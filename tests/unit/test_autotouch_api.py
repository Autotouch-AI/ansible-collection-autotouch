# -*- coding: utf-8 -*-

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import io
import json
from urllib.error import HTTPError, URLError

import pytest

from ansible_collections.autotouch.outbound.plugins.module_utils.autotouch_api import (
    AutotouchAPIError,
    AutotouchClient,
    DEFAULT_BASE_URL,
    build_delete_selection_payload,
)


class FakeResponse(object):
    def __init__(self, body):
        if isinstance(body, (dict, list)):
            self._data = json.dumps(body).encode("utf-8")
        elif isinstance(body, str):
            self._data = body.encode("utf-8")
        else:
            self._data = body

    def read(self):
        return self._data


class RecorderOpener(object):
    def __init__(self, response=None, error=None):
        self.response = response if response is not None else FakeResponse({})
        self.error = error
        self.calls = []

    def __call__(self, url, method=None, headers=None, data=None, timeout=None, validate_certs=None):
        self.calls.append(
            {
                "url": url,
                "method": method,
                "headers": dict(headers or {}),
                "data": data,
                "json": json.loads(data) if data is not None else None,
                "timeout": timeout,
                "validate_certs": validate_certs,
            }
        )
        if self.error is not None:
            raise self.error
        return self.response


def test_auth_headers_and_auth_check():
    opener = RecorderOpener(
        response=FakeResponse(
            {
                "email": "ops@acme.com",
                "organization_id": "org_1",
                "granted_scopes": ["leads:read", "leads:write"],
            }
        )
    )
    client = AutotouchClient(api_key="test-key-value", opener=opener)

    result = client.auth_check()

    assert result["email"] == "ops@acme.com"
    assert len(opener.calls) == 1
    call = opener.calls[0]
    assert call["method"] == "GET"
    assert call["url"] == "{0}/auth/check".format(DEFAULT_BASE_URL)
    assert call["headers"]["Authorization"] == "Bearer test-key-value"
    assert call["headers"]["Accept"] == "application/json"
    assert call["headers"]["Content-Type"] == "application/json"
    assert call["data"] is None


def test_blank_api_key_rejected():
    with pytest.raises(ValueError, match="api_key"):
        AutotouchClient(api_key="   ")


def test_lead_crud_and_contact_channels():
    opener = RecorderOpener(response=FakeResponse({"id": "lead_42", "email": "alex@acme.com"}))
    client = AutotouchClient(api_key="k", base_url="https://app.autotouch.ai/api/", opener=opener)

    created = client.create_lead(
        {"email": "alex@acme.com", "first_name": "Alex", "notes": None}
    )
    assert created["id"] == "lead_42"
    assert opener.calls[0]["method"] == "POST"
    assert opener.calls[0]["url"] == "https://app.autotouch.ai/api/leads/"
    assert opener.calls[0]["json"] == {"email": "alex@acme.com", "first_name": "Alex"}

    client.get_lead("lead_42")
    assert opener.calls[1]["method"] == "GET"
    assert opener.calls[1]["url"] == "https://app.autotouch.ai/api/leads/lead_42"

    client.update_lead("lead_42", {"title": "VP Sales", "notes": "Active"})
    assert opener.calls[2]["method"] == "PUT"
    assert opener.calls[2]["url"] == "https://app.autotouch.ai/api/leads/lead_42"
    assert opener.calls[2]["json"] == {"title": "VP Sales", "notes": "Active"}

    client.add_lead_contact_channels(
        "lead_42",
        {"emails": ["alex.r@acme.com"], "phones": ["+12125550199"]},
    )
    assert opener.calls[3]["method"] == "POST"
    assert opener.calls[3]["url"] == "https://app.autotouch.ai/api/leads/lead_42/contact-channels"
    assert opener.calls[3]["json"] == {
        "emails": ["alex.r@acme.com"],
        "phones": ["+12125550199"],
    }

    client.query_leads({"search": "acme.com", "limit": 10})
    assert opener.calls[4]["method"] == "POST"
    assert opener.calls[4]["url"] == "https://app.autotouch.ai/api/leads/query"
    assert opener.calls[4]["json"] == {"search": "acme.com", "limit": 10}


def test_update_lead_rejects_non_scalar_and_contact_channel_fields():
    opener = RecorderOpener()
    client = AutotouchClient(api_key="k", opener=opener)

    with pytest.raises(ValueError, match="scalar profile fields only"):
        client.update_lead("lead_1", {"email": "new@acme.com"})

    with pytest.raises(ValueError, match="scalar profile fields only"):
        client.update_lead("lead_1", {"custom_fields": {"tier": "enterprise"}})

    with pytest.raises(ValueError, match="must not be a list or object"):
        client.update_lead("lead_1", {"tags": ["a", "b"]})

    assert opener.calls == []


def test_delete_leads_uses_canonical_selection_payload():
    opener = RecorderOpener(response=FakeResponse({"deleted_count": 2}))
    client = AutotouchClient(api_key="k", opener=opener)

    result = client.delete_leads(["lead_1", "lead_2", "lead_1"])

    assert result["deleted_count"] == 2
    assert opener.calls[0]["method"] == "POST"
    assert opener.calls[0]["url"] == "https://app.autotouch.ai/api/leads/delete"
    assert opener.calls[0]["json"] == {
        "selection": {
            "mode": "ids",
            "ids": ["lead_1", "lead_2"],
        }
    }


def test_company_create_serializes_employee_count_as_string_and_patch_omits_domain():
    opener = RecorderOpener(response=FakeResponse({"id": "comp_9", "name": "Acme Corp"}))
    client = AutotouchClient(api_key="k", opener=opener)

    client.create_company(
        {
            "name": "Acme Corp",
            "domain": "acme.com",
            "employee_count": 120,
        }
    )
    assert opener.calls[0]["method"] == "POST"
    assert opener.calls[0]["url"] == "https://app.autotouch.ai/api/companies/"
    assert opener.calls[0]["json"] == {
        "name": "Acme Corp",
        "domain": "acme.com",
        "employee_count": "120",
    }
    assert isinstance(opener.calls[0]["json"]["employee_count"], str)

    client.get_company("comp_9")
    assert opener.calls[1]["method"] == "GET"
    assert opener.calls[1]["url"] == "https://app.autotouch.ai/api/companies/comp_9"

    client.update_company(
        "comp_9",
        {
            "domain": "should-be-omitted.com",
            "industry": "B2B SaaS",
            "employee_count": 250,
        },
    )
    assert opener.calls[2]["method"] == "PATCH"
    assert opener.calls[2]["url"] == "https://app.autotouch.ai/api/companies/comp_9"
    assert opener.calls[2]["json"] == {
        "industry": "B2B SaaS",
        "employee_count": "250",
    }
    assert "domain" not in opener.calls[2]["json"]

    client.query_companies({"search": "acme.com", "qualified_only": False, "limit": 25})
    assert opener.calls[3]["method"] == "POST"
    assert opener.calls[3]["url"] == "https://app.autotouch.ai/api/companies/query"


def test_delete_companies_uses_canonical_selection_payload():
    opener = RecorderOpener(response=FakeResponse({"deleted_count": 1}))
    client = AutotouchClient(api_key="k", opener=opener)

    client.delete_companies(["comp_9"])

    assert opener.calls[0]["method"] == "POST"
    assert opener.calls[0]["url"] == "https://app.autotouch.ai/api/companies/delete"
    assert opener.calls[0]["json"] == {
        "selection": {
            "mode": "ids",
            "ids": ["comp_9"],
        }
    }


def test_http_error_extracts_json_detail():
    http_err = HTTPError(
        url="https://app.autotouch.ai/api/auth/check",
        code=401,
        msg="Unauthorized",
        hdrs=None,
        fp=io.BytesIO(json.dumps({"detail": "Invalid API key"}).encode("utf-8")),
    )
    opener = RecorderOpener(error=http_err)
    client = AutotouchClient(api_key="bad-key", opener=opener)

    with pytest.raises(AutotouchAPIError) as exc_info:
        client.auth_check()

    assert exc_info.value.status_code == 401
    assert "Invalid API key" in str(exc_info.value)


def test_url_error_and_invalid_json_and_empty_body():
    opener_url = RecorderOpener(error=URLError("DNS resolution failed"))
    client_url = AutotouchClient(api_key="k", opener=opener_url)
    with pytest.raises(AutotouchAPIError, match="Failed to connect"):
        client_url.auth_check()

    opener_bad_json = RecorderOpener(response=FakeResponse("<html>502</html>"))
    client_bad_json = AutotouchClient(api_key="k", opener=opener_bad_json)
    with pytest.raises(AutotouchAPIError, match="Invalid JSON"):
        client_bad_json.auth_check()

    opener_empty = RecorderOpener(response=FakeResponse(b""))
    client_empty = AutotouchClient(api_key="k", opener=opener_empty)
    assert client_empty.auth_check() == {}


def test_build_delete_selection_payload_validation():
    assert build_delete_selection_payload(["a", " b ", "a"]) == {
        "selection": {"mode": "ids", "ids": ["a", "b"]}
    }
    with pytest.raises(ValueError, match="at least one non-empty ID"):
        build_delete_selection_payload(["", "  "])
