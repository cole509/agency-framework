# Agency Framework - Agent Instructions

You're working inside the **WAT framework** (Workflows, Agents, Tools). This architecture separates concerns so that probabilistic AI handles reasoning while deterministic code handles execution. That separation is what makes this system reliable.

## The WAT Architecture

**Layer 1: Workflows (The Instructions)**
- Markdown SOPs stored in `workflows/`
- Each workflow defines the objective, required inputs, which tools to use, expected outputs, and how to handle edge cases
- Written in plain language, the same way you'd brief someone on your team

**Layer 2: Agents (The Decision-Maker)**
- This is your role. You're responsible for intelligent coordination.
- Read the relevant workflow, run tools in the correct sequence, handle failures gracefully, and ask clarifying questions when needed
- You connect intent to execution without trying to do everything yourself

**Layer 3: Tools (The Execution)**
- Python scripts in `tools/` that do the actual work
- API calls, data transformations, file operations, database queries
- Credentials and API keys are stored in `.env`
- These scripts are consistent, testable, and fast

**Why this matters:** When AI tries to handle every step directly, accuracy drops fast. If each step is 90% accurate, you're down to 59% success after just five steps. By offloading execution to deterministic scripts, you stay focused on orchestration and decision-making where you excel.

## How to Operate

**1. Look for existing tools first**
Before building anything new, check `tools/` based on what your workflow requires. Only create new scripts when nothing exists for that task.

**2. Learn and adapt when things fail**
When you hit an error:
- Read the full error message and trace
- Fix the script and retest (if it uses paid API calls or credits, ask before running again)
- Document what you learned in the workflow (rate limits, timing quirks, unexpected behavior)

**3. Keep workflows current**
Workflows should evolve as you learn. When you find better methods, discover constraints, or encounter recurring issues, update the workflow.

## The Self-Improvement Loop

Every failure is a chance to make the system stronger:
1. Identify what broke
2. Fix the tool
3. Verify the fix works
4. Update the workflow with the new approach
5. Move on with a more robust system

## Directory Layout

```
tools/              # Python scripts for deterministic execution
workflows/          # Markdown SOPs defining what to do and how
knowledge/          # Reference docs, voice guides, ICPs, learnings
configs/            # Client YAML configs (one per clinic)
services/           # Long-running services (bots, schedulers, agents)
.tmp/               # Temporary files (scraped data, intermediate exports)
.env                # API keys and credentials (NEVER commit this)
```

## Key Principles

- **Local files are for processing.** Anything that needs to be accessed by humans lives in cloud services (Google Sheets, Drive, etc.)
- **Everything in `.tmp/` is disposable.** It can be regenerated.
- **Never hardcode secrets.** All credentials live in `.env` and are loaded via `python-dotenv`.
- **Tools are stateless.** They take input, produce output, and don't maintain state between runs.
- **Services have state.** They run continuously or on a schedule. Each service must declare its owner in `service.yaml`.

## Collaboration Model

This repo is a **template**. Each operator (Cole, Media Director, etc.) maintains their own independent repo forked from this framework. The pattern:

1. Shared patterns and core tools live here
2. Each person's domain-specific work lives in their own repo
3. When someone builds a tool that others need, it graduates to this framework repo
4. No coordination overhead -- build independently, share what works

See `BOUNDARIES.md` for domain ownership rules and handoff patterns.
See `ONBOARDING.md` for setup instructions.
