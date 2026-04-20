# Domain Boundaries and Handoff Patterns

This document defines who owns what. When in doubt, check here before building something that might overlap with another operator's domain.

## The Rule

Each operator owns their domain end-to-end. No one writes to another operator's systems without going through a defined handoff point (webhook, shared sheet, or Slack notification).

## Domain Ownership

### Cole (Backend Infrastructure + Sales)

| System | What |
|--------|------|
| GHL Pipelines | Pipeline stages, opportunity management, deal tracking |
| Lead Nurture Sequences | iMessage bridge, SMS follow-ups, appointment booking |
| Speed-to-Lead | First-response automation, call routing |
| Commission/Setter Tracking | Performance dashboards, payroll calculations |
| Client Onboarding | New clinic deployment scripts, sub-account setup |
| n8n Instance (Cole's) | Sales automation workflows |
| Landing Pages | Vercel deploys, Next.js platform |

### Media Director (Content + Advertising)

| System | What |
|--------|------|
| Content Calendar | What gets posted, when, where |
| Creative Production | Scripts, filming, editing, captions |
| Meta Ads Management | Campaign creation, optimization, creative rotation |
| Google Ads Management | Campaign management, keyword strategy |
| Creative Registry | Asset tracking, performance tagging |
| Social Posting | Scheduling, publishing, engagement |
| Ad Performance Reporting | Daily sync, spend tracking, ROAS analysis |
| n8n Instance (Media's) | Content/ads automation workflows |

### Shared (Both read, one writes)

| System | Writer | Readers | Notes |
|--------|--------|---------|-------|
| GHL Contacts | Both | Both | Cole owns pipeline fields, Media owns content fields |
| Google Sheets (performance) | Media | Both | Meta/Google ads data |
| Client Configs | Cole | Both | Source of truth for clinic setup |
| Knowledge Base | Both | Both | Voice guides, ICPs, learnings |

## GHL Field Ownership

To prevent write conflicts on the same contact:

**Cole's fields (never write to these):**
- Pipeline stage / opportunity status
- Appointment fields
- Setter assignment
- Commission-related tags
- Nurture sequence status
- `bot_*` custom fields

**Media Director's fields (Cole never writes to these):**
- Content engagement tags (e.g., `watched-webinar`, `clicked-ad`)
- Ad source/campaign tags (e.g., `meta-hrt-campaign-v2`)
- Creative performance tags
- `content_*` custom fields

**Shared tags (both can write):**
- Service interest tags (e.g., `interested-hrt`, `interested-peptides`)
- Location tags
- Lead source tags (initial attribution)

## Handoff Patterns

When one domain needs to trigger something in the other domain:

### Content generates a lead (Media -> Cole)
```
Media's ad -> Patient clicks -> Lands on page -> Fills form
-> GHL creates contact with ad source tag (Media wrote this)
-> GHL webhook fires to Cole's speed-to-lead system
-> Cole's system takes over (nurture, booking, follow-up)
```
Media's job ends at the form fill. Cole's job starts at the webhook.

### Cole needs a creative asset (Cole -> Media)
```
Cole identifies need (e.g., new clinic needs launch ads)
-> Posts request in #creative-requests Slack channel
-> Media Director picks it up, produces it, uploads to Meta
-> Notifies Cole in Slack with creative ID
```

### Performance data flows back (Media -> Cole)
```
Media's meta_daily_sync writes to Ad Performance Sheet
-> Cole's commission tracker reads the sheet for attribution
-> No direct system-to-system coupling
```

## Adding New Services

When you build a new service (anything that runs on a schedule):

1. Create a `service.yaml` in the service directory:
```yaml
name: content-scheduler
owner: media-director    # Who runs this on their machine
schedule: "0 6 * * *"   # When it runs
description: Posts scheduled content to social platforms
dependencies:
  - CONTENT_CALENDAR_SHEET_ID
  - META_ACCESS_TOKEN
writes_to:
  - "Social platforms (Instagram, Facebook)"
  - "Content Calendar sheet (status updates)"
```

2. Post in `#system-registry` Slack channel: "New service: [name], runs [schedule], does [what]"

3. If the service touches a shared system (GHL contacts, shared sheets), document which fields it reads/writes above.

## Conflict Resolution

If you're unsure whether something falls in your domain:
1. Check this document
2. If it's not listed, post in Slack: "I'm about to build X that touches Y -- any conflicts?"
3. If it crosses domains, define the handoff webhook/sheet and document it here

The goal is zero surprise mutations. If your tool writes to a system, every other operator should be able to predict what it will write and when.
