# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Autotouch AI <support@autotouch.ai>
# MIT License (see LICENSE or https://opensource.org/licenses/MIT)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote

from ansible.module_utils.basic import env_fallback
from ansible.module_utils.urls import open_url

DEFAULT_BASE_URL = "https://app.autotouch.ai/api"
DEFAULT_TIMEOUT = 30
USER_AGENT = "ansible-collection-autotouch-outbound/0.1.0"

LEAD_UPDATE_FORBIDDEN_FIELDS = frozenset(
    (
        "email",
        "emails",
        "email_addresses",
        "emailAddresses",
        "phone_number",
        "primary_phone",
        "phones",
        "phone_numbers",
        "phoneNumbers",
        "custom_fields",
    )
)


class AutotouchAPIError(Exception):
    """Raised when the Autotouch REST API returns an error or cannot be reached."""

    def __init__(self, message, status_code=None, response_body=None):
        super(AutotouchAPIError, self).__init__(message)
        self.message = message
        self.status_code = status_code
        self.response_body = response_body


def autotouch_argument_spec():
    """Return shared AnsibleModule argument_spec entries for Autotouch API access."""
    return {
        "api_key": {
            "type": "str",
            "required": True,
            "no_log": True,
            "fallback": (env_fallback, ["AUTOTOUCH_API_KEY"]),
        },
        "base_url": {
            "type": "str",
            "default": DEFAULT_BASE_URL,
        },
        "timeout": {
            "type": "int",
            "default": DEFAULT_TIMEOUT,
        },
        "validate_certs": {
            "type": "bool",
            "default": True,
        },
    }


def normalize_id(value, label):
    """Validate and strip a single non-empty resource ID."""
    cleaned = str(value).strip() if value is not None else ""
    if not cleaned:
        raise ValueError("{0} must be a non-empty string.".format(label))
    return cleaned


def normalize_ids(single_id=None, many_ids=None, label="ids"):
    """Combine optional single ID and list of IDs into a deduplicated non-empty list."""
    raw = []
    if single_id is not None:
        raw.append(single_id)
    if many_ids is not None:
        raw.extend(many_ids)

    seen = set()
    cleaned = []
    for item in raw:
        if item is None:
            continue
        text = str(item).strip()
        if text and text not in seen:
            seen.add(text)
            cleaned.append(text)

    if not cleaned:
        raise ValueError("{0} must contain at least one non-empty ID.".format(label))
    return cleaned


def strip_none(mapping):
    """Return a shallow copy of mapping omitting keys whose value is None."""
    return {key: value for key, value in mapping.items() if value is not None}


def build_delete_selection_payload(ids):
    """Build the canonical Autotouch bulk-delete request payload."""
    normalized = normalize_ids(many_ids=ids, label="ids")
    return {
        "selection": {
            "mode": "ids",
            "ids": normalized,
        }
    }


def _extract_error_message(raw_body, default_message):
    if not raw_body:
        return default_message
    try:
        parsed = json.loads(raw_body)
    except ValueError:
        return "{0}: {1}".format(default_message, raw_body.strip())

    if isinstance(parsed, dict):
        for key in ("detail", "message", "error"):
            value = parsed.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
            if isinstance(value, (list, dict)):
                return json.dumps(value)
    return "{0}: {1}".format(default_message, raw_body.strip())


class AutotouchClient(object):
    """HTTP client for the Autotouch AI REST API."""

    def __init__(
        self,
        api_key,
        base_url=DEFAULT_BASE_URL,
        timeout=DEFAULT_TIMEOUT,
        validate_certs=True,
        opener=open_url,
    ):
        cleaned_key = str(api_key).strip() if api_key is not None else ""
        if not cleaned_key:
            raise ValueError("api_key must be a non-empty string.")
        self.api_key = cleaned_key
        self.base_url = (base_url or DEFAULT_BASE_URL).rstrip("/")
        self.timeout = int(timeout)
        self.validate_certs = bool(validate_certs)
        self._opener = opener

    def _headers(self):
        return {
            "Authorization": "Bearer {0}".format(self.api_key),
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        }

    def request(self, method, path, payload=None):
        """Send an authenticated JSON request to the Autotouch REST API."""
        normalized_path = path if path.startswith("/") else "/{0}".format(path)
        url = "{0}{1}".format(self.base_url, normalized_path)
        data = None
        if payload is not None:
            data = json.dumps(payload)

        try:
            response = self._opener(
                url,
                method=method.upper(),
                headers=self._headers(),
                data=data,
                timeout=self.timeout,
                validate_certs=self.validate_certs,
            )
            raw_bytes = response.read()
        except HTTPError as exc:
            status_code = getattr(exc, "code", None)
            raw_error = ""
            try:
                error_bytes = exc.read()
                if isinstance(error_bytes, bytes):
                    raw_error = error_bytes.decode("utf-8", errors="replace")
                elif error_bytes is not None:
                    raw_error = str(error_bytes)
            except Exception:
                raw_error = ""
            default_msg = "Autotouch API HTTP {0} error on {1} {2}".format(
                status_code, method.upper(), normalized_path
            )
            message = _extract_error_message(raw_error, default_msg)
            raise AutotouchAPIError(
                message=message,
                status_code=status_code,
                response_body=raw_error,
            )
        except URLError as exc:
            raise AutotouchAPIError(
                message="Failed to connect to Autotouch API ({0}): {1}".format(
                    url, getattr(exc, "reason", exc)
                ),
                status_code=None,
                response_body=None,
            )
        except Exception as exc:
            raise AutotouchAPIError(
                message="Unexpected error calling Autotouch API ({0}): {1}".format(
                    url, exc
                ),
                status_code=None,
                response_body=None,
            )

        if not raw_bytes:
            return {}

        if isinstance(raw_bytes, bytes):
            body_text = raw_bytes.decode("utf-8")
        else:
            body_text = str(raw_bytes)

        body_text = body_text.strip()
        if not body_text:
            return {}

        try:
            return json.loads(body_text)
        except ValueError as exc:
            raise AutotouchAPIError(
                message="Invalid JSON response from Autotouch API on {0} {1}: {2}".format(
                    method.upper(), normalized_path, exc
                ),
                status_code=None,
                response_body=body_text,
            )

    def auth_check(self):
        """Verify API credentials via GET /auth/check."""
        return self.request("GET", "/auth/check")

    def create_lead(self, payload):
        """Create a lead via POST /leads/."""
        body = strip_none(payload)
        return self.request("POST", "/leads/", payload=body)

    def get_lead(self, lead_id):
        """Fetch a lead by ID via GET /leads/{id}."""
        cleaned_id = normalize_id(lead_id, "lead_id")
        return self.request("GET", "/leads/{0}".format(quote(cleaned_id, safe="")))

    def update_lead(self, lead_id, payload):
        """Update scalar lead profile fields via PUT /leads/{id}."""
        cleaned_id = normalize_id(lead_id, "lead_id")
        body = strip_none(payload)
        forbidden = sorted(key for key in body if key in LEAD_UPDATE_FORBIDDEN_FIELDS)
        if forbidden:
            raise ValueError(
                "PUT /leads/{{id}} accepts scalar profile fields only; remove unsupported "
                "field(s): {0}. Use add_contact_channels for email or phone updates.".format(
                    ", ".join(forbidden)
                )
            )
        for key, value in body.items():
            if isinstance(value, (list, dict)):
                raise ValueError(
                    "PUT /leads/{{id}} accepts scalar profile fields only; field '{0}' "
                    "must not be a list or object.".format(key)
                )
        if not body:
            raise ValueError("At least one scalar profile field is required to update a lead.")
        return self.request("PUT", "/leads/{0}".format(quote(cleaned_id, safe="")), payload=body)

    def add_lead_contact_channels(self, lead_id, payload):
        """Merge contact channels onto a lead via POST /leads/{id}/contact-channels."""
        cleaned_id = normalize_id(lead_id, "lead_id")
        body = strip_none(payload)
        if not any(
            body.get(key) is not None
            for key in ("emails", "phones", "email_addresses", "phone_numbers")
        ):
            raise ValueError(
                "Provide at least one of emails, phones, email_addresses, or phone_numbers."
            )
        return self.request(
            "POST",
            "/leads/{0}/contact-channels".format(quote(cleaned_id, safe="")),
            payload=body,
        )

    def query_leads(self, payload=None):
        """Query leads via POST /leads/query."""
        body = strip_none(payload or {})
        return self.request("POST", "/leads/query", payload=body)

    def delete_leads(self, lead_ids):
        """Delete one or more leads via POST /leads/delete."""
        body = build_delete_selection_payload(lead_ids)
        return self.request("POST", "/leads/delete", payload=body)

    def create_company(self, payload):
        """Create a company via POST /companies/ (coercing employee_count to str)."""
        body = strip_none(payload)
        if "employee_count" in body:
            body["employee_count"] = str(body["employee_count"])
        return self.request("POST", "/companies/", payload=body)

    def get_company(self, company_id):
        """Fetch a company by ID via GET /companies/{id}."""
        cleaned_id = normalize_id(company_id, "company_id")
        return self.request("GET", "/companies/{0}".format(quote(cleaned_id, safe="")))

    def update_company(self, company_id, payload):
        """Update a company via PATCH /companies/{id} (omitting domain)."""
        cleaned_id = normalize_id(company_id, "company_id")
        body = strip_none(payload)
        body.pop("domain", None)
        if "employee_count" in body:
            body["employee_count"] = str(body["employee_count"])
        if not body:
            raise ValueError(
                "At least one updatable field (excluding domain) is required to update a company."
            )
        return self.request(
            "PATCH",
            "/companies/{0}".format(quote(cleaned_id, safe="")),
            payload=body,
        )

    def query_companies(self, payload=None):
        """Query companies via POST /companies/query."""
        body = strip_none(payload or {})
        return self.request("POST", "/companies/query", payload=body)

    def delete_companies(self, company_ids):
        """Delete one or more companies via POST /companies/delete."""
        body = build_delete_selection_payload(company_ids)
        return self.request("POST", "/companies/delete", payload=body)
