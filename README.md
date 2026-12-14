# Ansible Collection - nicolonic.outbound

Official Ansible Galaxy collection for [Autotouch AI](https://www.autotouch.ai).

Autotouch is the AI-first sales engagement platform for growing sales teams. AI agents research accounts, find verified emails and mobiles, build sequences and queue parallel-dialer calls. Reps approve every email and message before it goes out, and have the conversations.

Use `nicolonic.outbound` to verify Autotouch API credentials and manage leads, contact channels, and companies from Ansible playbooks and automation workflows.

## Requirements

- `ansible-core >= 2.15.0`
- Python 3.9+
- An Autotouch Developer API Key (generate one in Autotouch under **Settings → Developer API Keys**; see the [Autotouch API documentation](https://www.autotouch.ai/docs/api) for required scopes such as `leads:read`, `leads:write`, `companies:read`, and `companies:write`).

## Installation

Install the collection from Ansible Galaxy:

```bash
ansible-galaxy collection install nicolonic.outbound
```

Or include it in a `requirements.yml` file:

```yaml
collections:
  - name: nicolonic.outbound
    version: ">=0.1.0"
```

Then install with:

```bash
ansible-galaxy collection install -r requirements.yml
```

## Authentication

Set the `AUTOTOUCH_API_KEY` environment variable or pass `api_key` directly to any module:

```bash
export AUTOTOUCH_API_KEY="your-api-key"
```

All requests target `https://app.autotouch.ai/api` by default (configurable via `base_url`) and authenticate with `Authorization: Bearer <api_key>`.

## Included Modules

| Module | Description |
| --- | --- |
| `nicolonic.outbound.auth_check` | Verify API credentials and inspect granted scopes (`GET /auth/check`). |
| `nicolonic.outbound.lead` | Create, read, update scalar profile fields, add contact channels, query, and delete leads. |
| `nicolonic.outbound.company` | Create, read, update (omitting `domain`), query, and delete companies. |

## Playbook Examples

### Verify API credentials

```yaml
- name: Verify Autotouch API access
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Check API key and scopes
      nicolonic.outbound.auth_check:
      register: auth_result

    - name: Print authenticated workspace details
      ansible.builtin.debug:
        var: auth_result.auth
```

### Manage leads and contact channels

```yaml
- name: Manage leads in Autotouch
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Create a lead
      nicolonic.outbound.lead:
        action: create
        email: alex@acme.com
        first_name: Alex
        last_name: Rivera
        title: VP of Sales
        company_name: Acme Corp
        company_domain: acme.com
        lead_status: qualified
      register: created_lead

    - name: Fetch lead by ID
      nicolonic.outbound.lead:
        action: get
        lead_id: "{{ created_lead.lead_id }}"

    - name: Update scalar profile fields on the lead
      nicolonic.outbound.lead:
        action: update
        lead_id: "{{ created_lead.lead_id }}"
        title: SVP of Sales
        notes: Synced from CRM automation.

    - name: Add email and phone contact channels
      nicolonic.outbound.lead:
        action: add_contact_channels
        lead_id: "{{ created_lead.lead_id }}"
        emails:
          - alex.rivera@acme.com
        phones:
          - "+1-212-555-0199"

    - name: Query leads by domain
      nicolonic.outbound.lead:
        action: query
        search: acme.com
        limit: 25
      register: queried_leads

    - name: Delete leads by ID
      nicolonic.outbound.lead:
        action: delete
        lead_ids:
          - "{{ created_lead.lead_id }}"
```

### Manage companies

```yaml
- name: Manage companies in Autotouch
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Create a company
      nicolonic.outbound.company:
        action: create
        name: Acme Corp
        domain: acme.com
        industry: B2B SaaS
        employee_count: "120"
        city: New York
        country: United States
      register: created_company

    - name: Fetch company by ID
      nicolonic.outbound.company:
        action: get
        company_id: "{{ created_company.company_id }}"

    - name: Update company profile fields
      nicolonic.outbound.company:
        action: update
        company_id: "{{ created_company.company_id }}"
        industry: Enterprise Software
        employee_count: "150"

    - name: Query companies
      nicolonic.outbound.company:
        action: query
        search: acme.com
        qualified_only: false
        limit: 25
      register: queried_companies

    - name: Delete companies by ID
      nicolonic.outbound.company:
        action: delete
        company_ids:
          - "{{ created_company.company_id }}"
```

## Documentation and Links

- Website: [https://www.autotouch.ai](https://www.autotouch.ai)
- API Documentation: [https://www.autotouch.ai/docs/api](https://www.autotouch.ai/docs/api)
- Source Repository: [https://github.com/Autotouch-AI/ansible-collection-autotouch](https://github.com/Autotouch-AI/ansible-collection-autotouch)

## License

MIT License. See [LICENSE](LICENSE).
