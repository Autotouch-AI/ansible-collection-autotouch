#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Autotouch AI <support@autotouch.ai>
# MIT License (see LICENSE or https://opensource.org/licenses/MIT)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: company
short_description: Create, read, update, query, and delete companies in Autotouch AI
version_added: "0.1.0"
description:
  - Manages company records through the Autotouch AI REST API.
  - Supports creating companies (C(POST /companies/), with C(employee_count)
    serialized as a string), fetching a company by ID
    (C(GET /companies/{id})), updating companies (C(PATCH /companies/{id}),
    omitting C(domain)), querying companies (C(POST /companies/query)), and
    deleting companies by ID (C(POST /companies/delete)).
author:
  - Autotouch AI (@Autotouch-AI)
options:
  api_key:
    description:
      - Autotouch Developer API Key sent as a Bearer token.
      - Falls back to the C(AUTOTOUCH_API_KEY) environment variable when omitted.
    type: str
    required: true
  base_url:
    description:
      - Base URL of the Autotouch AI REST API.
    type: str
    default: https://app.autotouch.ai/api
  timeout:
    description:
      - HTTP request timeout in seconds.
    type: int
    default: 30
  validate_certs:
    description:
      - Whether to validate TLS certificates when connecting to the API.
    type: bool
    default: true
  action:
    description:
      - Operation to perform against the Autotouch companies API.
    type: str
    required: true
    choices:
      - create
      - get
      - update
      - query
      - delete
  company_id:
    description:
      - Company identifier used by C(get), C(update), and C(delete).
    type: str
  company_ids:
    description:
      - List of company identifiers to delete when C(action=delete).
      - May be combined with I(company_id).
    type: list
    elements: str
  name:
    description:
      - Company name for C(create) or C(update).
    type: str
  domain:
    description:
      - Company website domain used when C(action=create).
      - Omitted on C(action=update) because C(PATCH /companies/{id}) does not
        modify C(domain).
    type: str
  industry:
    description:
      - Company industry for C(create) or C(update).
    type: str
  employee_count:
    description:
      - Employee count or range (for example C("120") or C("51-200")).
      - Always serialized as a string for the Autotouch API.
    type: str
  phone:
    description:
      - Company phone number for C(create) or C(update).
    type: str
  linkedin_url:
    description:
      - Company LinkedIn URL for C(create) or C(update).
    type: str
  location:
    description:
      - Free-form location string for C(create) or C(update).
    type: str
  city:
    description:
      - City for C(create) or C(update).
    type: str
  state:
    description:
      - State or region for C(create) or C(update).
    type: str
  country:
    description:
      - Country for C(create) or C(update).
    type: str
  zip_code:
    description:
      - Postal or ZIP code for C(create) or C(update).
    type: str
  timezone:
    description:
      - Company timezone for C(create) or C(update).
    type: str
  custom_fields:
    description:
      - Custom field key/value map used when C(action=create).
    type: dict
  search:
    description:
      - Search string for C(action=query).
    type: str
  qualified_only:
    description:
      - Restrict C(action=query) results to qualified companies.
    type: bool
    default: false
  filter:
    description:
      - Filter descriptor object for C(action=query).
    type: dict
  sort:
    description:
      - Field name to sort by when C(action=query).
    type: str
  order:
    description:
      - Sort direction when C(action=query).
    type: str
    choices:
      - asc
      - desc
  limit:
    description:
      - Maximum number of companies to return when C(action=query).
    type: int
    default: 25
  offset:
    description:
      - Pagination offset for C(action=query).
    type: int
  cursor:
    description:
      - Pagination cursor for C(action=query).
    type: str
  include_memory:
    description:
      - Whether to include company memory fields in C(action=query) responses.
    type: bool
  columns:
    description:
      - Specific column names to return when C(action=query).
    type: list
    elements: str
  extra_fields:
    description:
      - Additional API fields to merge into the request body for C(create),
        C(update), or C(query).
    type: dict
"""

EXAMPLES = r"""
- name: Create a company in Autotouch
  nicolonic.outbound.company:
    action: create
    name: Acme Corp
    domain: acme.com
    industry: B2B SaaS
    employee_count: "120"
    city: New York
    country: United States
  register: created_company

- name: Fetch a company by ID
  nicolonic.outbound.company:
    action: get
    company_id: "{{ created_company.company_id }}"
  register: fetched_company

- name: Update company fields (domain is omitted on PATCH)
  nicolonic.outbound.company:
    action: update
    company_id: "{{ created_company.company_id }}"
    industry: Enterprise Software
    employee_count: "150"

- name: Query companies matching a domain
  nicolonic.outbound.company:
    action: query
    search: acme.com
    qualified_only: false
    limit: 25
  register: company_search

- name: Delete companies by ID
  nicolonic.outbound.company:
    action: delete
    company_ids:
      - "{{ created_company.company_id }}"
"""

RETURN = r"""
company:
  description:
    - Company record returned by C(create), C(get), or C(update).
  returned: when action is create, get, or update and not in check mode
  type: dict
  sample:
    id: comp_123
    name: Acme Corp
    domain: acme.com
    employee_count: "120"
company_id:
  description:
    - Identifier of the created or modified company.
  returned: when a single company ID is available
  type: str
  sample: comp_123
companies:
  description:
    - List of companies returned by C(action=query).
  returned: when action is query
  type: list
  elements: dict
  sample:
    - id: comp_123
      name: Acme Corp
      domain: acme.com
deleted_ids:
  description:
    - Company IDs targeted for deletion by C(action=delete).
  returned: when action is delete
  type: list
  elements: str
  sample:
    - comp_123
response:
  description:
    - Raw API response object for C(query) or C(delete).
  returned: when action is query or delete and not in check mode
  type: dict
  sample:
    deleted_count: 1
request_payload:
  description:
    - Payload that would be sent to the Autotouch API during check mode.
  returned: when running a mutating action in check mode
  type: dict
  sample:
    industry: Enterprise Software
"""

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.nicolonic.outbound.plugins.module_utils.autotouch_api import (
    AutotouchAPIError,
    AutotouchClient,
    autotouch_argument_spec,
    build_delete_selection_payload,
    normalize_id,
    normalize_ids,
    strip_none,
)

UPDATABLE_COMPANY_FIELDS = (
    "name",
    "industry",
    "employee_count",
    "phone",
    "linkedin_url",
    "location",
    "city",
    "state",
    "country",
    "zip_code",
    "timezone",
)

CREATE_ONLY_COMPANY_FIELDS = (
    "domain",
    "custom_fields",
)


def _extract_resource_id(record, fallback=""):
    if isinstance(record, dict):
        raw = record.get("id") or record.get("_id")
        if raw:
            return str(raw)
    return str(fallback) if fallback else ""


def execute_company_action(client, params, check_mode=False):
    """Execute the requested company operation against AutotouchClient."""
    action = params["action"]

    if action == "create":
        payload = strip_none(
            {
                field: params.get(field)
                for field in (UPDATABLE_COMPANY_FIELDS + CREATE_ONLY_COMPANY_FIELDS)
            }
        )
        if params.get("extra_fields"):
            payload.update(strip_none(params["extra_fields"]))
        if "employee_count" in payload:
            payload["employee_count"] = str(payload["employee_count"])
        if check_mode:
            return {
                "changed": True,
                "msg": "Check mode: would create company.",
                "request_payload": payload,
            }
        company = client.create_company(payload)
        return {
            "changed": True,
            "company": company,
            "company_id": _extract_resource_id(company),
        }

    if action == "get":
        company_id = normalize_id(params.get("company_id"), "company_id")
        company = client.get_company(company_id)
        return {
            "changed": False,
            "company": company,
            "company_id": _extract_resource_id(company, fallback=company_id),
        }

    if action == "update":
        company_id = normalize_id(params.get("company_id"), "company_id")
        payload = strip_none({field: params.get(field) for field in UPDATABLE_COMPANY_FIELDS})
        if params.get("extra_fields"):
            extra = strip_none(params["extra_fields"])
            extra.pop("domain", None)
            payload.update(extra)
        payload.pop("domain", None)
        if "employee_count" in payload:
            payload["employee_count"] = str(payload["employee_count"])
        if not payload:
            raise ValueError(
                "At least one updatable field (excluding domain) is required for action=update."
            )
        if check_mode:
            return {
                "changed": True,
                "msg": "Check mode: would update company.",
                "company_id": company_id,
                "request_payload": payload,
            }
        company = client.update_company(company_id, payload)
        return {
            "changed": True,
            "company": company,
            "company_id": _extract_resource_id(company, fallback=company_id),
        }

    if action == "query":
        limit = params.get("limit")
        if limit is not None and int(limit) < 1:
            raise ValueError("limit must be at least 1.")
        payload = strip_none(
            {
                "search": params.get("search"),
                "qualified_only": bool(params.get("qualified_only", False)),
                "filter": params.get("filter"),
                "sort": params.get("sort"),
                "order": params.get("order"),
                "limit": limit,
                "offset": params.get("offset"),
                "cursor": params.get("cursor"),
                "include_memory": params.get("include_memory"),
                "columns": params.get("columns"),
            }
        )
        if params.get("extra_fields"):
            payload.update(strip_none(params["extra_fields"]))
        response = client.query_companies(payload)
        companies = response.get("companies", []) if isinstance(response, dict) else []
        return {
            "changed": False,
            "companies": companies,
            "response": response,
        }

    if action == "delete":
        ids = normalize_ids(
            single_id=params.get("company_id"),
            many_ids=params.get("company_ids"),
            label="company_id/company_ids",
        )
        payload = build_delete_selection_payload(ids)
        if check_mode:
            return {
                "changed": True,
                "msg": "Check mode: would delete companies.",
                "deleted_ids": ids,
                "request_payload": payload,
            }
        response = client.delete_companies(ids)
        return {
            "changed": True,
            "deleted_ids": ids,
            "response": response,
        }

    raise ValueError("Unsupported action: {0}".format(action))


def build_argument_spec():
    spec = autotouch_argument_spec()
    spec.update(
        {
            "action": {
                "type": "str",
                "required": True,
                "choices": [
                    "create",
                    "get",
                    "update",
                    "query",
                    "delete",
                ],
            },
            "company_id": {"type": "str"},
            "company_ids": {"type": "list", "elements": "str"},
            "name": {"type": "str"},
            "domain": {"type": "str"},
            "industry": {"type": "str"},
            "employee_count": {"type": "str"},
            "phone": {"type": "str"},
            "linkedin_url": {"type": "str"},
            "location": {"type": "str"},
            "city": {"type": "str"},
            "state": {"type": "str"},
            "country": {"type": "str"},
            "zip_code": {"type": "str"},
            "timezone": {"type": "str"},
            "custom_fields": {"type": "dict"},
            "search": {"type": "str"},
            "qualified_only": {"type": "bool", "default": False},
            "filter": {"type": "dict"},
            "sort": {"type": "str"},
            "order": {"type": "str", "choices": ["asc", "desc"]},
            "limit": {"type": "int", "default": 25},
            "offset": {"type": "int"},
            "cursor": {"type": "str"},
            "include_memory": {"type": "bool"},
            "columns": {"type": "list", "elements": "str"},
            "extra_fields": {"type": "dict"},
        }
    )
    return spec


def main():
    module = AnsibleModule(
        argument_spec=build_argument_spec(),
        supports_check_mode=True,
    )

    try:
        client = AutotouchClient(
            api_key=module.params["api_key"],
            base_url=module.params["base_url"],
            timeout=module.params["timeout"],
            validate_certs=module.params["validate_certs"],
        )
        result = execute_company_action(
            client=client,
            params=module.params,
            check_mode=module.check_mode,
        )
    except (AutotouchAPIError, ValueError) as exc:
        module.fail_json(
            msg=str(exc),
            status_code=getattr(exc, "status_code", None),
        )

    module.exit_json(**result)


if __name__ == "__main__":
    main()
