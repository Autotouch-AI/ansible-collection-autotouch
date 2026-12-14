#!/usr/bin/python
# -*- coding: utf-8 -*-

# Copyright: (c) 2026, Autotouch AI <support@autotouch.ai>
# MIT License (see LICENSE or https://opensource.org/licenses/MIT)

from __future__ import absolute_import, division, print_function

__metaclass__ = type

DOCUMENTATION = r"""
---
module: auth_check
short_description: Verify Autotouch AI API credentials and inspect granted scopes
version_added: "0.1.0"
description:
  - Calls C(GET /auth/check) on the Autotouch AI REST API to confirm that the
    configured Developer API Key is valid and return the authenticated account
    and granted scopes.
  - This module is read-only and always reports C(changed=false), including in
    check mode.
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
"""

EXAMPLES = r"""
- name: Verify Autotouch API credentials using AUTOTOUCH_API_KEY
  nicolonic.outbound.auth_check:
  register: autotouch_auth

- name: Verify Autotouch API credentials with explicit API key
  nicolonic.outbound.auth_check:
    api_key: "{{ autotouch_api_key }}"
    base_url: https://app.autotouch.ai/api
  register: autotouch_auth

- name: Display granted scopes
  ansible.builtin.debug:
    var: autotouch_auth.auth
"""

RETURN = r"""
auth:
  description:
    - JSON payload returned by C(GET /auth/check), including account details
      and granted API scopes.
  returned: success
  type: dict
  sample:
    email: ops@acme.com
    organization_id: org_123456
    granted_scopes:
      - leads:read
      - leads:write
      - companies:read
      - companies:write
"""

from ansible.module_utils.basic import AnsibleModule
from ansible_collections.nicolonic.outbound.plugins.module_utils.autotouch_api import (
    AutotouchAPIError,
    AutotouchClient,
    autotouch_argument_spec,
)


def execute_auth_check(client):
    """Execute GET /auth/check and return the Ansible result dictionary."""
    auth_info = client.auth_check()
    return {
        "changed": False,
        "auth": auth_info,
    }


def main():
    module = AnsibleModule(
        argument_spec=autotouch_argument_spec(),
        supports_check_mode=True,
    )

    try:
        client = AutotouchClient(
            api_key=module.params["api_key"],
            base_url=module.params["base_url"],
            timeout=module.params["timeout"],
            validate_certs=module.params["validate_certs"],
        )
        result = execute_auth_check(client)
    except (AutotouchAPIError, ValueError) as exc:
        module.fail_json(
            msg=str(exc),
            status_code=getattr(exc, "status_code", None),
        )

    module.exit_json(**result)


if __name__ == "__main__":
    main()
