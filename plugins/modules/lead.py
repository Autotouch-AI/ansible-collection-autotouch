#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Autotouch AI <support@autotouch.ai>
# MIT License (see LICENSE or https://opensource.org/licenses/MIT)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: lead
short_description: Create, read, update, query, and delete leads in Autotouch AI
version_added: "0.1.0"
description:
  - Manages leads through the Autotouch AI REST API.
  - Supports creating leads (C(POST /leads/)), fetching a lead by ID
    (C(GET /leads/{id})), updating scalar profile fields (C(PUT /leads/{id})),
    adding contact channels (C(POST /leads/{id}/contact-channels)), querying
    leads (C(POST /leads/query)), and deleting leads by ID
    (C(POST /leads/delete)).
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
      - Operation to perform against the Autotouch leads API.
    type: str
    required: true
    choices:
      - create
      - get
      - update
      - add_contact_channels
      - query
      - delete
  lead_id:
    description:
      - Lead identifier used by C(get), C(update), C(add_contact_channels),
        and C(delete).
    type: str
  lead_ids:
    description:
      - List of lead identifiers to delete when C(action=delete).
      - May be combined with I(lead_id).
    type: list
    elements: str
  email:
    description:
      - Primary work email address when C(action=create).
      - Not accepted on C(action=update); use C(action=add_contact_channels) to
        attach additional emails to an existing lead.
    type: str
  first_name:
    description:
      - Lead first name for C(create) or C(update).
    type: str
  last_name:
    description:
      - Lead last name for C(create) or C(update).
    type: str
  title:
    description:
      - Job title for C(create) or C(update).
    type: str
  company_name:
    description:
      - Company name associated with the lead for C(create) or C(update).
    type: str
  company_domain:
    description:
      - Company domain associated with the lead for C(create) or C(update).
    type: str
  linkedin_url:
    description:
      - LinkedIn profile URL for C(create) or C(update).
    type: str
  phone_number:
    description:
      - Phone number when C(action=create).
      - Not accepted on C(action=update); use C(action=add_contact_channels) to
        attach phone numbers to an existing lead.
    type: str
  primary_phone:
    description:
      - Primary phone number when C(action=create).
      - Not accepted on C(action=update); use C(action=add_contact_channels) to
        attach phone numbers to an existing lead.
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
  location:
    description:
      - Free-form location string for C(create) or C(update).
    type: str
  lead_status:
    description:
      - Lead status value for C(create) or C(update).
    type: str
  notes:
    description:
      - Notes text for C(create) or C(update).
    type: str
  custom_fields:
    description:
      - Custom field key/value map used when C(action=create).
    type: dict
  emails:
    description:
      - Email entries to merge onto an existing lead when
        C(action=add_contact_channels).
    type: list
    elements: raw
  phones:
    description:
      - Phone entries to merge onto an existing lead when
        C(action=add_contact_channels).
    type: list
    elements: raw
  search:
    description:
      - Search string for C(action=query).
    type: str
  filter:
    description:
      - Filter descriptor object for C(action=query).
    type: dict
  sort:
    description:
      - Sort specification list for C(action=query).
    type: list
    elements: raw
  limit:
    description:
      - Maximum number of leads to return when C(action=query).
    type: int
    default: 25
  cursor:
    description:
      - Pagination cursor for C(action=query).
    type: str
  extra_fields:
    description:
      - Additional API fields to merge into the request body for C(create),
        C(update), or C(query).
    type: dict
"""

EXAMPLES = r"""
- name: Create a lead in Autotouch
  autotouch.outbound.lead:
    action: create
    email: alex@acme.com
    first_name: Alex
    last_name: Rivera
    title: VP of Sales
    company_name: Acme Corp
    company_domain: acme.com
    lead_status: qualified
  register: created_lead

- name: Fetch a lead by ID
  autotouch.outbound.lead:
    action: get
    lead_id: "{{ created_lead.lead_id }}"
  register: fetched_lead

- name: Update scalar profile fields on an existing lead
  autotouch.outbound.lead:
    action: update
    lead_id: "{{ created_lead.lead_id }}"
    title: SVP of Sales
    notes: Confirmed Q3 evaluation timeline.

- name: Add contact channels to an existing lead
  autotouch.outbound.lead:
    action: add_contact_channels
    lead_id: "{{ created_lead.lead_id }}"
    emails:
      - alex.rivera@acme.com
    phones:
      - "+1-212-555-0199"

- name: Query leads matching a domain
  autotouch.outbound.lead:
    action: query
    search: acme.com
    limit: 25
  register: lead_search

- name: Delete leads by ID
  autotouch.outbound.lead:
    action: delete
    lead_ids:
      - "{{ created_lead.lead_id }}"
"""

RETURN = r"""
lead:
  description:
    - Lead record returned by C(create), C(get), C(update), or
      C(add_contact_channels).
  returned: when action is create, get, update, or add_contact_channels and not in check mode
  type: dict
  sample:
    id: lead_123
    email: alex@acme.com
    first_name: Alex
    last_name: Rivera
    title: VP of Sales
lead_id:
  description:
    - Identifier of the created or modified lead.
  returned: when a single lead ID is available
  type: str
  sample: lead_123
leads:
  description:
    - List of leads returned by C(action=query).
  returned: when action is query
  type: list
  elements: dict
  sample:
    - id: lead_123
      email: alex@acme.com
deleted_ids:
  description:
    - Lead IDs targeted for deletion by C(action=delete).
  returned: when action is delete
  type: list
  elements: str
  sample:
    - lead_123
response:
  description:
    - Raw API response object for C(query), C(add_contact_channels), or C(delete).
  returned: when action is query, add_contact_channels, or delete and not in check mode
  type: dict
  sample:
    deleted_count: 1
request_payload:
  description:
    - Payload that would be sent to the Autotouch API during check mode.
  returned: when running a mutating action in check mode
  type: dict
  sample:
    title: SVP of Sales
"""

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.autotouch.outbound.plugins.module_utils.autotouch_api import (
    AutotouchAPIError,
    AutotouchClient,
    autotouch_argument_spec,
    build_delete_selection_payload,
    normalize_id,
    normalize_ids,
    strip_none,
)

SCALAR_UPDATE_FIELDS = (
    "first_name",
    "last_name",
    "title",
    "company_name",
    "company_domain",
    "linkedin_url",
    "city",
    "state",
    "country",
    "location",
    "lead_status",
    "notes",
)

CREATE_ONLY_FIELDS = (
    "email",
    "phone_number",
    "primary_phone",
    "custom_fields",
)


def _extract_resource_id(record, fallback=""):
    if isinstance(record, dict):
        raw = record.get("id") or record.get("_id")
        if raw:
            return str(raw)
    return str(fallback) if fallback else ""


def execute_lead_action(client, params, check_mode=False):
    """Execute the requested lead operation against AutotouchClient."""
    action = params["action"]

    if action == "create":
        payload = strip_none(
            {
                field: params.get(field)
                for field in (CREATE_ONLY_FIELDS + SCALAR_UPDATE_FIELDS)
            }
        )
        if params.get("extra_fields"):
            payload.update(strip_none(params["extra_fields"]))
        if check_mode:
            return {
                "changed": True,
                "msg": "Check mode: would create lead.",
                "request_payload": payload,
            }
        lead = client.create_lead(payload)
        return {
            "changed": True,
            "lead": lead,
            "lead_id": _extract_resource_id(lead),
        }

    if action == "get":
        lead_id = normalize_id(params.get("lead_id"), "lead_id")
        lead = client.get_lead(lead_id)
        return {
            "changed": False,
            "lead": lead,
            "lead_id": _extract_resource_id(lead, fallback=lead_id),
        }

    if action == "update":
        lead_id = normalize_id(params.get("lead_id"), "lead_id")
        disallowed_present = [
            field
            for field in ("email", "phone_number", "primary_phone", "emails", "phones", "custom_fields")
            if params.get(field) is not None
        ]
        if disallowed_present:
            raise ValueError(
                "action=update calls PUT /leads/{{id}} and accepts scalar profile fields only. "
                "Remove unsupported parameter(s): {0}. Use action=add_contact_channels for "
                "emails or phones.".format(", ".join(disallowed_present))
            )
        payload = strip_none({field: params.get(field) for field in SCALAR_UPDATE_FIELDS})
        if params.get("extra_fields"):
            payload.update(strip_none(params["extra_fields"]))
        if not payload:
            raise ValueError("At least one scalar profile field is required for action=update.")
        if check_mode:
            return {
                "changed": True,
                "msg": "Check mode: would update lead.",
                "lead_id": lead_id,
                "request_payload": payload,
            }
        lead = client.update_lead(lead_id, payload)
        return {
            "changed": True,
            "lead": lead,
            "lead_id": _extract_resource_id(lead, fallback=lead_id),
        }

    if action == "add_contact_channels":
        lead_id = normalize_id(params.get("lead_id"), "lead_id")
        payload = strip_none(
            {
                "emails": params.get("emails"),
                "phones": params.get("phones"),
            }
        )
        if not payload:
            raise ValueError(
                "action=add_contact_channels requires at least one of emails or phones."
            )
        if check_mode:
            return {
                "changed": True,
                "msg": "Check mode: would add contact channels to lead.",
                "lead_id": lead_id,
                "request_payload": payload,
            }
        response = client.add_lead_contact_channels(lead_id, payload)
        lead = response.get("lead", response) if isinstance(response, dict) else response
        return {
            "changed": True,
            "lead": lead,
            "lead_id": _extract_resource_id(lead, fallback=lead_id),
            "response": response,
        }

    if action == "query":
        limit = params.get("limit")
        if limit is not None and int(limit) < 1:
            raise ValueError("limit must be at least 1.")
        payload = strip_none(
            {
                "search": params.get("search"),
                "filter": params.get("filter"),
                "sort": params.get("sort"),
                "limit": limit,
                "cursor": params.get("cursor"),
            }
        )
        if params.get("extra_fields"):
            payload.update(strip_none(params["extra_fields"]))
        response = client.query_leads(payload)
        leads = response.get("leads", []) if isinstance(response, dict) else []
        return {
            "changed": False,
            "leads": leads,
            "response": response,
        }

    if action == "delete":
        ids = normalize_ids(
            single_id=params.get("lead_id"),
            many_ids=params.get("lead_ids"),
            label="lead_id/lead_ids",
        )
        payload = build_delete_selection_payload(ids)
        if check_mode:
            return {
                "changed": True,
                "msg": "Check mode: would delete leads.",
                "deleted_ids": ids,
                "request_payload": payload,
            }
        response = client.delete_leads(ids)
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
                    "add_contact_channels",
                    "query",
                    "delete",
                ],
            },
            "lead_id": {"type": "str"},
            "lead_ids": {"type": "list", "elements": "str"},
            "email": {"type": "str"},
            "first_name": {"type": "str"},
            "last_name": {"type": "str"},
            "title": {"type": "str"},
            "company_name": {"type": "str"},
            "company_domain": {"type": "str"},
            "linkedin_url": {"type": "str"},
            "phone_number": {"type": "str"},
            "primary_phone": {"type": "str"},
            "city": {"type": "str"},
            "state": {"type": "str"},
            "country": {"type": "str"},
            "location": {"type": "str"},
            "lead_status": {"type": "str"},
            "notes": {"type": "str"},
            "custom_fields": {"type": "dict"},
            "emails": {"type": "list", "elements": "raw"},
            "phones": {"type": "list", "elements": "raw"},
            "search": {"type": "str"},
            "filter": {"type": "dict"},
            "sort": {"type": "list", "elements": "raw"},
            "limit": {"type": "int", "default": 25},
            "cursor": {"type": "str"},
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
        result = execute_lead_action(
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
