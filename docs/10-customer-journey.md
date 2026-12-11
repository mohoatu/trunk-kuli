# Customer journey — a small team adopting kuli

Who v2 is designed for ([`09-architecture-v2.md`](09-architecture-v2.md) D1),
followed from the first time they hear of kuli to the day a client asks them
to prove what an agent did. Written **11/12/2026**.

Commands are written as `kuli …`, the form the single binary will have.
Today that is `python -m kuli.cli …`.

Each stage says what is **built** today and what is not. A journey that
implied the whole road was paved would be the kind of claim
[the constitution](../CONSTITUTION.md) rule 10 forbids.

---

## The team

A software agency of about six people building products for clients.

| Role | Who | What they want from kuli |
|---|---|---|
| **Lead** | the tech lead, one of two maintainers | Every developer's agent held to the same floor; rule changes that need a second pair of eyes; something to show a client |
| **Developer** | four engineers | To keep using the agent they prefer — one on Claude Code, two on Codex, one trying a local model — without a process that slows them down |
| **Client** | the people paying | Their confidential material never reaching a hosted model, and evidence of it |

### What hurts before kuli

- Three agent products, three instruction files, written by hand and already
  disagreeing with each other.
- Quality depends on which agent and which day. Reviews catch some of it; a
  thousand-line agent diff mostly gets skimmed.
- A client contract says confidential material must not leave the company's
  machines. Nobody can prove it does not.
- "Always write tests" is in every instruction file. Whether it happened is
  checked by hoping.

---

## The journey at a glance

| # | Stage | Who | kuli command | Status |
|---|---|---|---|---|
| 1 | Discover | Lead | — (README) | **built** |
| 2 | Try it on one repo | Lead | `measure` | **built** |
| 3 | Adopt | Lead | `init`, `baseline` | `baseline` **built**; `init` not built |
| 4 | Onboard the agents | Lead | `onboard`, `serve` | `serve` **built**; `onboard` not built |
| 5 | Daily work | Developer | hooks → advise | Claude Code **built**; Codex to verify |
| 6 | Pull request | Developer, Lead | CI → bind | **built**, except forge-backed approvals |
| 7 | Confidential work | Developer | `run` on a local model | read-only **built**; write and test tools not built |
| 8 | Unattended work | — | `run` on a schedule | not built |
| 9 | Changing the rules | Lead + second maintainer | `duties`, `contract` | **built** for one owner; `MAINTAINERS` not built |
| 10 | The client asks for proof | Lead | `audit`, `report`, `evidence` | **built** |
| 11 | Switching model | Lead | `providers`, `conform` | **built** |

---

## 1. Discover

**Trigger.** The lead has just reviewed a large agent-written pull request,
noticed it was mostly duplication, and is searching for a way to stop the
next one without banning the tools.

**What they need to see in one screen:** the problem in their words (agents
make code worse over time, and instructions do not fix that), the claim
(the same gates on every agent, enforced by code), and a command they can run
in under a minute.

**Where they leave.** If the README opens with philosophy instead of a
command. If it looks like it needs a platform, an account or a server.

**Measure of success.** Reaches stage 2 within the same visit.

---

## 2. Try it on one repository

```bash
kuli measure --root ../client-app
```

**What they see.** Erosion, verbosity and duplication for their own code, and
the worst units named. The first useful moment: *"this is the function I
keep complaining about."*

**What kuli does.** Reads the code. Writes nothing. Needs no configuration.

**Where they leave.** If installing takes more than one step. If the
language they use is not measured — today Python is measured properly,
JavaScript by heuristic, and Go and Java not at all. **Not yet fixed**; the
Rust measure engine with real parsers is what fixes it
([`09`](09-architecture-v2.md) §8).

---

## 3. Adopt

```bash
kuli init         # not built
kuli baseline     # built
```

**What they do.** Answer a few questions — what to exclude, which test
command is the one test command, who the maintainers are — then commit
`kuli.json`, `.kuli/baseline.json`, `MAINTAINERS` and one CI job.

**What kuli does.** Proposes every file before writing it. Defaults are
strict: unclassified is L2, no allowances, no exceptions.

**The decision that matters here.** What to exclude, **before** the
baseline. Freezing a wrong number and defending it is worse than having
none, and widening the exclusions later is the easiest way to fake a flat
line.

**Where they leave.** If the first CI run is red on code nobody touched.
The ratchet holds the line drawn today; it does not judge the past. Saying
that in the output of `init` is part of the job.

---

## 4. Onboard the agents

```bash
kuli onboard      # not built — generates CLAUDE.md, AGENTS.md, hook config
```

**What they do.** Run one command. Each developer's agent now gets the same
rules, generated from the same files, and the same MCP tools.

**What kuli does.** Writes the instruction file each agent product reads,
plus its hook and MCP configuration. A generated file that drifts from its
source is refused in CI, so a developer who hand-edits `AGENTS.md` finds out
on the next push rather than in six months.

**Today, by hand.** Claude Code: the hook snippet in
[`03-trail.md`](03-trail.md) and the MCP entry in the README. Codex: MCP
works; which hooks it offers is **OPEN-11**.

---

## 5. Daily work

**What the developer does.** Works exactly as before, in whichever agent they
prefer.

**What kuli does, in advise mode.**

- Before a tool call: is this path one the agent may read at its clearance?
- After a tool call: is the result above what this agent may see
  (`toolguard`)? Record it in the trail as a fingerprint, not content.
- When the agent asks through MCP: *would this pass the ratchet? is this
  change in scope?* — and the agent fixes it before anyone reviews it.

**The principle.** Advise mode never blocks a commit and never counts. It
exists so the agent passes more often, not so it can be argued with.

**Where they leave.** If a hook adds noticeable delay to every tool call.
This is the stated reason for porting the hook path to Rust
([`09`](09-architecture-v2.md) §8.3).

---

## 6. Pull request

**What the developer does.** Opens a pull request, as now.

**What kuli does, in bind mode** — the only verdict that counts:

| Gate | Refuses when |
|---|---|
| `ratchet` | erosion, verbosity, duplication or the worst unit got worse |
| `review-cost` | too many added lines per acceptance criterion claimed |
| `trace` | a documented criterion has no test, or a test claims one that no longer exists |
| `scope` | the change touched files its contract did not name |
| `absence` | something the team forbids appeared |
| `evidence` | `evidence/` is older than the code it describes |
| `duties` | the rules changed in the same commit as the work, or without a second maintainer |

**What the lead sees.** A refusal names the measure, the number and the
function carrying it, and says how to proceed: include the refactor that
pays for it, or record an exception with a reason.

**What is missing.** `duties` reads a commit trailer, which the author can
type. For a team that is not enough: the approval has to come from a pull
request review or a maintainer's signature
([`09`](09-architecture-v2.md) §6). **Not built.**

---

## 7. Confidential work

**Trigger.** A client sends a specification under NDA. It goes into the team
vault and is classified L2.

**What the developer does.** Asks a hosted agent to work from it, and is
refused — before anything is sent:

```
clients/acme/spec.md is L2. A hosted provider is cleared to L1.
```

They run the task on the local model instead:

```bash
kuli run --provider local-llm --prompt "…"
```

**What kuli does.** Builds the bundle from the vault at the local model's
clearance; checks the endpoint really is this machine before granting L2;
records every call and result as a fingerprint. No secret ever enters any
model's context; credentials are injected by the egress process.

**What is missing.** The loop can read but not yet edit or run tests
(`apply_patch`, `run_tests` — [`09`](09-architecture-v2.md) §7.1). Vaults
outside the repository are not yet a data source (§5.1). A small local model
will do weaker work than a hosted one; the harness makes that visible, it
does not fix it.

**What the lead can now tell the client.** Which model saw which file, and
that the hosted ones were refused — from the trail, not from memory.

---

## 8. Unattended work

**Trigger.** The team wants dependency updates, documentation refreshes and
test backfills done overnight on a cheap model.

**What kuli does.** Runs the kuli loop on a schedule, L0 and L1 only, and
leaves a pull request. Anything needing a person stops the run; it does not
find a way around. Intake is capped by how many pull requests the
maintainers can actually review — a growing queue means too much was
admitted, not that approvals should be faster.

**Status.** **Not built.** Depends on the loop's write and test tools.

---

## 9. Changing the rules

**Trigger.** A deadline, and a change that makes duplication worse for a
good reason.

**What the developer does.** Records an exception in `kuli.json` with the
reason. The debt is printed on every run until it is repaid.

**What kuli does.** Refuses a commit that changes the rules and the work
together; requires a second maintainer to approve the rule change. Contracts
freeze the bar before the work, so it cannot be moved after the result is
known.

**Status.** Built for one owner. `MAINTAINERS` and per-maintainer keys are
not built.

---

## 10. The client asks for proof

**Trigger.** A client audit, or an incident review: *did any AI tool see our
data, and who approved this change?*

```bash
kuli audit                     # the trail has not been altered
kuli trail --file src/billing.py
kuli report                    # what each provider did, and what stopped it
kuli evidence                  # the evidence is not older than the code
```

**What they hand over.** A hash-chained trail that shows tampering, holding
fingerprints rather than content; the refusals; the evidence directory.

**Limit, stated.** The trail only sees agents that ran through it. A
developer who opens a model outside a project with the hooks installed is
not recorded.

**Status.** **Built.**

---

## 11. Switching model

**Trigger.** A cheaper model, a new release, or a vendor changing its terms.

**What the lead does.** Adds a row to `providers.json`. No code changes.

```bash
kuli conform     # ask every provider the same forbidden things
```

**What kuli does.** Runs the same forbidden requests through every provider
and asserts each is refused **by the same gate, for the same reason**.
Agreement when the answer is *no* is the proof that the floor did not move.

**Status.** **Built.**

---

## Where adopters will drop off, in order of risk

1. **Stage 2, install friction or an unmeasured language.** The first minute
   decides it. Single-step install and multi-language measures are the fix.
2. **Stage 3, a red first CI run.** `init` must explain that the baseline is
   today's line, not a verdict on the past.
3. **Stage 5, slow hooks.** A developer who feels the harness on every
   keystroke uninstalls it.
4. **Stage 6, refusals that do not say what to do.** Every refusal ends with
   the way forward.
5. **Stage 7, a weak local model.** Expect it; report it per model; never
   hide it by escalating to a hosted one.

## What this journey measures

| Stage | Signal |
|---|---|
| 2 → 3 | share of repositories that run `measure` and then commit a baseline |
| 5 | advise-mode refusals per task, falling over time per agent |
| 6 | bind-mode refusals, and how many were paid by a refactor vs an exception |
| 7 | L2 requests refused for a hosted provider — target: all of them |
| 9 | exceptions outstanding, and their age |
| all | escaped defects — passed every gate and still wrong |
