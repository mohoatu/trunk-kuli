# Architecture v2 — a team's process, enforced the same way on any agent

Decisions made by the owner on **11/12/2026**. This document changes the
specification ([`01-product-spec.md`](01-product-spec.md)) before any code
changes, as [the constitution](../CONSTITUTION.md) rule 1 requires. Where it
and §1–§14 of the spec disagree, this document wins and the spec says so at
the point of disagreement.

Nothing in this document is built yet unless it says **built**.

---

## 1. What changed, and why

v1 was written for **one owner**: a personal assistant, a single signing key,
two approval windows a day at fixed times, and one person whose word was
final.

v2 is written for **a small team or agency** adopting kuli as an open-source
tool: several developers, several agent products, client code, and a lead
who must be able to show what each agent did and who approved what.

The thesis does not change. **A gate is code, not a prompt**, and the floor
is the same whichever model is underneath. What changes is who the floor is
for and how many hands sit on the rules.

### 1.1 Decisions

| Ref | Decision | Replaces |
|---|---|---|
| **D1** | The audience is a **public open-source product**; the first adopter is a **small team or agency**. | "a personal assistant", single owner |
| **D2** | The product is **onboarding any model into the team's discipline** — rules written as files, every rule that matters backed by a gate. Sensitive data lives only in a local brain; secrets only in a secret store. | the "two halves" framing |
| **D3** | The agent loop is **switchable**: Claude Code, Codex, or kuli's own loop. | — |
| **D4** | kuli's own loop is **minimal**: read, write through the gates, and run the project's one test command. No arbitrary shell. | read-only `kuli run` |
| **D5** | Gates **advise during the task and bind at merge** (answers OPEN-5). | OPEN-5 |
| **D6** | Rule changes are approved by **named maintainers**, not by one owner. | "the owner" in §5, §6, §7 |
| **D7** | The brain has **two layers**: each developer's personal vault and a shared team vault, each classified by its own rules. | one local brain |
| **D8** | Secrets come from a **pluggable secret source**; none is privileged first. | `egress` reading an environment variable |
| **D9** | The core moves to **Rust**, for speed in hooks and credibility as a security boundary. Port order is open — see §8. | "standard library only" |

---

## 2. The shape

Four layers. Each has one job, and each rule is enforced in exactly one of
them (constitution rule 2).

```
 ┌──────────────────────────────────────────────────────────────────┐
 │ 1. PROCESS PACK        in the repository, L0                     │
 │    CONSTITUTION · specs with IDs · kuli.json · MAINTAINERS       │
 │    baselines · contracts · evidence/                             │
 │        │  kuli onboard  →  CLAUDE.md · AGENTS.md · hook config   │
 ├────────┼─────────────────────────────────────────────────────────┤
 │ 2. GATE ENGINE         one CLI, the authority                    │
 │    advise mode (hooks, MCP)  ·  bind mode (CI, merge)            │
 │    exit 0 pass · 1 refused · 2 cannot judge                      │
 ├──────────────────────────────────────────────────────────────────┤
 │ 3. BOUNDARY            who may see what                          │
 │    data sources: repo · personal vault · team vault              │
 │    secret sources: env · OS keychain · (1Password, Bitwarden…)   │
 │    classify · bundle · toolguard · grants · capability · egress  │
 ├──────────────────────────────────────────────────────────────────┤
 │ 4. LOOP ADAPTERS       the part that is swapped                  │
 │    Claude Code  ·  Codex  ·  kuli loop                           │
 │    all three write the same trail                                │
 └──────────────────────────────────────────────────────────────────┘
```

The product is layers 1–3. Layer 4 is deliberately thin: an adapter that is
more than thin is a second place a rule can live.

---

## 3. Layer 1 — the process pack

Everything a model must know to work the team's way, as files in the
repository. A model is "onboarded" when it has read them; it is *held* to
them because layer 2 reads the same files.

| File | Role | Status |
|---|---|---|
| `CONSTITUTION.md` | The rules, in prose, for people and models | **built** |
| `docs/` with identified criteria | The specification; IDs are what `trace` and `review-cost` read | **built** (format) |
| `kuli.json` | Gate configuration, classification rules, absence rules | **built** |
| `.kuli/baseline.json` | The line the ratchet holds | **built** |
| `MAINTAINERS` | Who may approve a rule change, a contract, a downgrade | new |
| `evidence/` | What was proven, regenerated with the code | **built** (gate) |
| contracts | The bar for an increment, agreed before the work | **built** |

### 3.1 `kuli onboard` — one source, every agent

A team should not hand-maintain `CLAUDE.md`, `AGENTS.md` and a hook file per
agent product. They drift, and a drifted instruction is a rule enforced in
two places that now disagree.

`kuli onboard` generates each agent's instruction file and integration config
from the process pack. Generated files carry a header naming their source and
are checked by a gate: **a generated file that no longer matches its source
is refused**, which keeps the explanation and the enforcement from drifting.

The prose explains; the gate enforces. A rule that exists only in the
generated prose is advice, and `kuli onboard` labels it as such.

### 3.2 `kuli init` — the first five minutes

Writes `kuli.json` with strict defaults, a `MAINTAINERS` stub, the CI job,
and runs `baseline` after asking what to exclude. Everything it writes is a
proposal shown before it is saved. See
[`10-customer-journey.md`](10-customer-journey.md) stage 2.

---

## 4. Layer 2 — the gate engine

### 4.1 Advise, then bind (D5)

The same gate, the same code, two modes:

| | **advise** | **bind** |
|---|---|---|
| When | during the task, on a hook or an MCP call | in CI, before merge |
| Who sees it | the agent, so it can correct itself | the maintainers |
| Does it count | **never** | **only this verdict counts** |
| Speed budget | must not slow a tool call noticeably | minutes are fine |
| Can be probed | yes, and that is acceptable | no — it runs once, on the result |

Advise mode makes agents better at passing; bind mode is what makes passing
mean something. The risk of advise mode — an agent learning the gate by
probing it — is accepted because the binding verdict is computed afterwards,
on the result, by a process the agent cannot reach.

### 4.2 Which gates ship in v2

| Gate | v2 | Why |
|---|---|---|
| ratchet | **ship** | the slope argument; built |
| review-cost | **ship** | slop as a ratio; built |
| trace | **ship** | the two-direction gate; built |
| absence | **ship** | built |
| scope | **ship** | built |
| evidence | **ship** | built |
| duties | **ship, rebuilt** — see §6 | built for one owner |
| contract | **ship** | built |
| onboard-drift | **new** | §3.1 |
| spec, test, current-API, standard | **deferred** | until a real workload shows a defect one of them would have caught (spec risk #1) |

### 4.3 Exit codes do not change

`0` pass, `1` refused, `2` cannot judge. A gate that cannot answer never
reports success.

---

## 5. Layer 3 — the boundary

### 5.1 Data sources (D7)

| Source | Where | Default level | Who classifies |
|---|---|---|---|
| repository | the project | per `kuli.json`; unclassified = L2 | maintainers |
| personal vault | each developer's machine, e.g. an Obsidian vault | **L2** | that developer |
| team vault | shared, synced | **L2** | maintainers |

A vault is a directory of plain files with a classification file at its root,
read by the same `classify` that reads the repository. kuli never syncs,
copies or uploads a vault; it decides what a given model may be shown from
it, and that decision is the bundle.

Two rules carry over unchanged: **unclassified is L2**, and **only a person
may lower a level** — for the team vault, a maintainer; for a personal vault,
its owner.

### 5.2 Secret sources (D8)

```
secret_source.get(name) -> bytes      # called only inside the egress process
```

v2 ships two sources: **environment** and **OS keychain** (macOS Keychain,
Windows Credential Manager, libsecret). Password-manager sources (1Password
`op`, Bitwarden `bws`) are adapters behind the same interface, added when a
team asks.

The rule that makes this safe is the existing one: **only `egress` calls a
secret source.** No adapter, loop or model process holds a credential, and a
test reads their source to prove it.

### 5.3 Unchanged

Earned clearance (a level above L1 needs a verified local endpoint),
`Grant.narrow` with no `widen`, signed and expiring capabilities, the
return-path check, and fail-closed parsing of `providers.json` and
`kuli.json`.

---

## 6. Approvals in a team (D6)

### 6.1 The hole

The duties gate today accepts a `Rules-approved-by:` trailer. **A trailer is
text the author writes.** With one honest owner that was enough; in a team,
anyone can type a maintainer's name into a commit message. An approval the
author can forge is not separation of duties.

### 6.2 The fix

A binding approval must come from a source **the author cannot write**:

1. **A pull-request approval** by someone listed in `MAINTAINERS` who is not
   the author, read from the forge's API in bind mode; or
2. **A signature** over the commit by a maintainer's own key, verified
   against the public keys in `MAINTAINERS`.

The trailer remains as a human-readable note and is never sufficient on its
own. With no forge access and no signature, `duties` **cannot judge** and
exits 2 — it does not fall back to trusting the trailer.

### 6.3 Capabilities

v1 had one signing key. v2 has **one key per maintainer**, public halves in
`MAINTAINERS`. A capability records who signed it; revoking a maintainer is
removing a line, and is itself a rule change needing a second maintainer.

### 6.4 What replaces the approval windows

v1's 10:00 and 16:00 windows (§6.2 of the spec) were one person's calendar.
For a team, **the approval queue is the pull-request queue.** Night runs
still touch L0 and L1 only and stop at anything needing a person; what they
leave behind is a pull request, not a queued unlock. The forward-pressure
rule (spec §6.3) still holds: intake is capped by how many pull requests the
maintainers can actually review.

---

## 7. Layer 4 — loop adapters (D3, D4)

| Loop | Attaches through | Advise | Bind | Trail |
|---|---|---|---|---|
| **Claude Code** | hooks + MCP (`kuli serve`) | full | CI | hook payloads — **built** |
| **Codex** | `AGENTS.md` + MCP, and hooks where Codex exposes them | partial — **to verify** | CI | MCP calls; tool events if hooks exist |
| **kuli loop** | built in | full | CI | written by the loop — **built** |

Bind mode is CI for every loop, which is why the loops can differ in how much
they advise without the floor moving.

### 7.1 The kuli loop

For the four jobs an agent product does not cover: **L2 work on a local
model**, **cheap bulk work** on a cheaper model, **unattended runs**, and
**not depending on one vendor's product**.

| Tool | Today | v2 |
|---|---|---|
| `list_files`, `read_file` | **built** | unchanged |
| `apply_patch` | — | new: refused unless the patch stays in the contract's scope; ratchet and absence advise on the result before it is written |
| `run_tests` | — | new: runs the project's **one** test command from `kuli.json`, nothing else; output passes through `toolguard` |

No shell, no network tool, no package install. The loop is not a competitor
to an agent product; it is the smallest loop that can finish an L2 task and
iterate to green.

---

## 8. Rust (D9)

### 8.1 Why

The owner's reasons: **speed in hooks**, and **credibility as a security
boundary** — a tool that holds the classification boundary and the egress
proxy is more trustworthy in a memory-safe compiled language, and a single
binary needs nothing installed.

### 8.2 The dependency rule becomes

> **No runtime dependency the user has to install.**

A static Rust binary meets it; so does the Python package with an empty
dependency list. Build-time crates are allowed when they are compiled in.
The CI job that fails on a dependency manifest, and the line in `CLAUDE.md`,
change **in a separate commit approved under §6** — the rule and the work it
judges do not change together.

### 8.3 Port order — open

The owner chose **the measure engine first**. The recommendation recorded
here is different, and the decision is the owner's:

| | Measure engine first (owner's choice) | Hook path, then boundary (recommended) |
|---|---|---|
| What moves | `measures`, `ratchet` via tree-sitter | `record`, `guard`, `classify` → then `egress`, `capability`, `bundle` |
| Serves "speed in hooks" | little — measures run in advise mode, not on every call | **yes** — these run on every tool call |
| Serves "security credibility" | no | **yes** — this is the boundary |
| Side effect | every baseline in the fleet resets (new parser) | none — no measure changes |
| Bonus | real JS/TS/Go/Java measures | — |

Whichever order: **the Python implementation stays the reference until
parity**, and the existing suite runs against both. Parity is proven by the
two agreeing on every check — the same standard the conformance suite holds
providers to — not asserted.

Measures move last in the recommended order because moving them is a
deliberate, announced re-baseline (`CLAUDE.md` trap 1), best done once.

---

## 9. What is cut, deferred, or kept

| Item | v2 |
|---|---|
| Fixed approval windows | **replaced** by the PR queue (§6.4) |
| Single owner, single key | **replaced** by `MAINTAINERS` (§6) |
| Cross-provider debate (spec §7) | **deferred**; adversarial review against a checklist stays optional |
| Spec, test, current-API, standard gates | **deferred** (§4.2) |
| Function-scoped permissions | unchanged: prepared for, not built |
| Cloud hosting | unchanged: out of scope |
| Trail, conformance suite, earned clearance | **kept** |

---

## 10. Order of work

1. **Run a real workload first.** `p2p-lending` Phase 3 through today's kuli
   on Claude Code, advise/bind split by hand. Record which gates fired,
   which got in the way, and which never fired. This decides §4.2 and §8.3
   with evidence instead of opinion.
2. `MAINTAINERS` and the duties rebuild (§6) — the one correctness hole.
3. `kuli init` and `kuli onboard` — what makes a team able to adopt it.
4. The two vault sources and the secret-source interface.
5. `apply_patch` and `run_tests` in the kuli loop.
6. The Rust port, in the order decided under §8.3.
7. A `LICENSE`, before the repository is announced.

---

## 11. Open questions

| Ref | Question | Blocks |
|---|---|---|
| OPEN-6 | After N failed attempts at a gate: stop, ask, or escalate? **Proposed default, not a decision:** stop and ask; never escalate silently, because escalation hides that the cheaper model never worked. | kuli loop |
| OPEN-10 | Rust port order — measure engine first, or hook path first (§8.3)? | §8 |
| OPEN-11 | Which hook points does Codex expose today, and do they carry enough to write a trail entry? Unverified. | §7 |
| OPEN-12 | Which forge APIs does `duties` read in bind mode — GitHub only, or GitLab too? | §6.2 |
| OPEN-13 | Which licence? | launch |
| OPEN-14 | How is a team vault synced, and does kuli need to know? Proposed: it does not — kuli reads a directory and is indifferent to how it got there. | §5.1 |
