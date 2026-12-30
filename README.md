# Ops Runbook Agent

![Ops Runbook Agent demo](docs/launch.svg)

A read-only incident-triage agent for IT operations logs. It classifies common
production failures, matches them to a runbook, redacts secrets from the
evidence, and produces a structured report with checks, safe next actions,
rollback notes, and escalation criteria.

Built by [Ian Guo](https://github.com/GuoYuxuan666) — an enterprise IT operations engineer
in Shanghai working on Python automation and practical AI agents for reliable
operational workflows.

> **Safety rule:** deterministic code decides what is known, an AI model may
> only add advisory analysis on top of redacted evidence, and no code path in
> this project executes a remediation action. A human approves and performs
> every change.

## Why this exists

In enterprise operations, the expensive part of an incident is rarely typing a
command. It is answering, quickly and defensibly:

1. What actually failed, and what is the evidence?
2. Which runbook applies?
3. What should we check first, in what order?
4. What is safe to do now, what needs approval, and how do we roll back?

Ops Runbook Agent turns a raw log into that first triage report in seconds,
while keeping a clear line between facts, hypotheses, and actions.

## What it does today

- Classifies IIS 503 / application-pool failures, SQL Server timeouts and
  blocking, disk-full events, expired TLS certificates, DNS/network failures,
  and authentication/permission failures.
- Extracts the most relevant evidence lines and redacts passwords, tokens,
  bearer credentials, email addresses, IP addresses, and domain accounts
  before anything is shown in a report or sent to an AI model.
- Matches each category to a runbook with likely causes, ordered checks, safe
  next actions, rollback guidance, and escalation criteria.
- Outputs Markdown for humans or JSON for automation.
- Optionally asks Grok for advisory analysis over the redacted evidence only.
- Ships with synthetic example logs — no production data, ever.

Sample output: [`docs/demo-output.md`](docs/demo-output.md)

## Quick start

Requires Python 3.10+. No third-party dependencies.

```bash
git clone <your-repo-url>
cd ops-runbook-agent
PYTHONPATH=src python3 -m ops_runbook_agent analyze examples/iis-503.log
```

Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m ops_runbook_agent analyze examples\iis-503.log
```

Write a report to a file, or emit JSON:

```bash
PYTHONPATH=src python3 -m ops_runbook_agent analyze examples/sql-timeout.log --output report.md
PYTHONPATH=src python3 -m ops_runbook_agent analyze examples/disk-full.log --format json
```

Try the other synthetic incidents:

```bash
PYTHONPATH=src python3 -m ops_runbook_agent analyze examples/certificate-expired.log
```

## Optional Grok analysis

The offline report needs no API key. To add advisory Grok analysis over the
redacted evidence:

```bash
export XAI_API_KEY="your-key"
# optional overrides:
# export GROK_MODEL="grok-4.7"
# export GROK_BASE_URL="https://api.grok.com/v1"
PYTHONPATH=src python3 -m ops_runbook_agent analyze examples/iis-503.log --ai grok
```

Only the category, severity, matched signals, redacted evidence lines, and
runbook checks are sent. The API key is read from the environment and is never
written to disk or included in reports. If the API is unavailable, the
deterministic report is still produced and the failure is noted in the report.

## How it works

```text
log file
  -> redaction (secrets, IPs, emails, domain accounts)
  -> deterministic keyword classification with confidence
  -> runbook matching (data/runbooks.json inside the package)
  -> structured report (Markdown / JSON)
  -> optional Grok analysis over redacted evidence (advisory only)
  -> human approval gate before any real-world change
```

Project layout:

```text
src/ops_runbook_agent/
  cli.py            command-line interface
  engine.py         classification, evidence extraction, report rendering
  redaction.py      secret and identifier masking
  grok_client.py    optional Grok Responses API client (stdlib only)
  data/runbooks.json
examples/           synthetic incident logs
tests/              unittest suite
docs/demo-output.md generated sample report
```

## Tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Roadmap

- [ ] Runbook authoring in Markdown with front matter, for teams that already
      keep runbooks in a wiki or repo
- [ ] Windows Event Log (`.evtx` export) and IIS log parsers
- [ ] Confidence calibration against a larger synthetic incident corpus
- [ ] Evaluation harness comparing deterministic-only vs. Grok-assisted triage
      on accuracy, unsafe suggestions, and time-to-first-check
- [ ] Optional approval workflow that records who approved which action,
      without executing it

## Data and privacy

All example logs in this repository are synthetic. Do not paste production
logs containing customer data, credentials, or internal hostnames into public
issues or demos. Redaction reduces risk; it does not make sensitive data safe
to publish. Follow your employer's policy for personal projects.

## License

MIT — see [`LICENSE`](LICENSE).
