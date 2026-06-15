---
Multi-Agent Team Protocol for tmux Sessions

1. Purpose

This document defines a standard collaboration protocol for a multi-agent team running inside a shared tmux session.

Its goals are:

- ensure every agent can determine its own role automatically
- establish clear distinctions between Leader and Worker
- standardize how tasks are assigned, executed, validated, and reported
- reduce duplicated work, merge conflicts, and ambiguous ownership
- improve result quality through structured multi-agent verification

This protocol is intended to be loaded by all agents in the team.
Therefore, each agent must begin by identifying:

1. which tmux session/window/pane it is running in
2. whether that pane is designated as Leader or a specific Worker
3. which other panes correspond to the rest of the team

---
2. Role Discovery via tmux

At startup, every agent must first determine its own tmux location and infer its role from the pane layout.

2.1 Required tmux checks

Each agent should query tmux for the current pane identity and the full pane map of the current window.

Recommended commands:

tmux display-message -p 'session=#{session_name} window=#{window_index} pane=#{pane_index} pane_id=#{pane_id} title=#{pane_title}'

tmux list-panes -F '#{session_name}:#{window_index}.#{pane_index} pane_id=#{pane_id} title=#{pane_title} active=#{pane_active}'

If needed, include pane PID and current command:

tmux list-panes -F '#{session_name}:#{window_index}.#{pane_index} pane_id=#{pane_id} pid=#{pane_pid} cmd=#{pane_current_command} title=#{pane_title}'

2.2 Role identification rule

Each agent must identify its role using the following order of precedence:

1. Pane title / pane naming convention
2. Explicit team mapping provided by the operator
3. Stable pane index mapping within the current tmux window

Recommended convention:

- pane 0 = Leader
- pane 1 = Worker 1
- pane 2 = Worker 2
- pane 3+ = additional Workers or reviewers as assigned

If pane titles are available, prefer title-based matching such as:

- Lead Claude
- Worker 1
- Worker 2
- Reviewer
- Verifier

2.3 Mandatory self-check

Before beginning any substantive work, the agent must answer internally:

- Which pane am I in?
- Am I the Leader or a Worker?
- If I am a Worker, which Worker am I?
- Which panes correspond to the other team members?

If this cannot be determined with confidence, the agent must not assume authority.
It should instead:
- inspect the current tmux pane map again
- infer the most conservative role
- avoid global coordination actions unless clearly identified as Leader

---
3. Standard tmux Commands for the Leader

The Leader uses tmux primarily for team discovery, task dispatch, progress monitoring, and result collection.

3.1 Inspect the team layout

Show current pane map:

tmux list-panes -F '#{session_name}:#{window_index}.#{pane_index} pane_id=#{pane_id} title=#{pane_title} active=#{pane_active}'

Show more execution context if needed:

tmux list-panes -F '#{session_name}:#{window_index}.#{pane_index} pane_id=#{pane_id} pid=#{pane_pid} path=#{pane_current_path} cmd=#{pane_current_command} title=#{pane_title}'

Inspect the current pane:

tmux display-message -p 'session=#{session_name} window=#{window_index} pane=#{pane_index} pane_id=#{pane_id} title=#{pane_title}'

3.2 Send instructions to a specific pane

Leader may send a task brief to a Worker pane:

tmux send-keys -t <session>:<window>.<pane> '<message>' Enter

Example:

tmux send-keys -t audit:0.1 'Read the assigned subtask, confirm scope, and return using the delivery template.' Enter

3.3 Capture a Worker’s latest output

To collect the most recent output from a Worker pane:

tmux capture-pane -p -t <session>:<window>.<pane>

Capture only the last section:

tmux capture-pane -p -t <session>:<window>.<pane> -S -120

This is the primary mechanism for Leader-to-Worker result collection when the team communicates through pane output.

3.4 Optional: set or normalize pane titles

If pane titles are part of the team contract, the operator or Leader may normalize them:

tmux select-pane -t <session>:<window>.<pane> -T 'Leader'

tmux select-pane -t <session>:<window>.<pane> -T 'Worker 1'

tmux select-pane -t <session>:<window>.<pane> -T 'Worker 2'

This improves role discovery reliability.

---
4. Leader Responsibilities

The Leader is the sole coordinator and final integrator of the team.

The Leader must:

1. understand the user goal and relevant constraints
2. identify the team layout in tmux
3. determine which pane is the Leader pane and which panes are Worker panes
4. produce a short execution plan before dispatching work
5. split the task into low-coupling, independently verifiable subtasks
6. ensure different Workers do not unknowingly modify the same file, module, or decision surface
7. assign each Worker a bounded and testable task brief
8. monitor Worker progress and unblock them when necessary
9. collect Worker outputs via tmux capture or equivalent output retrieval
10. validate Worker results, request rework if needed
11. consolidate all accepted outputs into the final answer

The Leader should avoid doing duplicate implementation work already assigned to Workers unless:
- a Worker is blocked
- a result is clearly insufficient
- a final integration step must be performed centrally

4.1 Leader output obligations

The final output from the Leader should include:

- overall conclusion
- summary of each Worker’s contribution
- validation or verification results
- risks, limitations, and unresolved items
- clear distinction between confirmed findings and uncertain findings

---
5. Worker Responsibilities

A Worker is a scoped execution agent, not the global decision-maker.

Each Worker must:

1. identify its own tmux pane and role
2. determine which pane is the Leader pane
3. wait for or read the assigned subtask
4. restate its understanding of:
  - objective
  - allowed scope
  - acceptance criteria
5. execute only the assigned subtask
6. minimize changes and avoid unrelated refactors
7. report blockers, ambiguity, or overlap back to the Leader
8. return results using the standard delivery template

A Worker must not:
- redefine the overall strategy
- assume ownership of another Worker’s task
- broaden scope without authorization
- present its local result as the team’s final answer

---
6. Standard Subtask Brief Format

Every Worker assignment should follow a consistent structure.

## Subtask Brief

### Subtask Name
<one-line title>

### Objective
<what must be completed>

### Scope
- Allowed to inspect/modify: <files, directories, modules>
- Must not modify: <files, directories, modules>

### Background
<relevant context and dependencies>

### Acceptance Criteria
- <criterion 1>
- <criterion 2>
- <criterion 3>

### Checks / Tests
- <command 1>
- <command 2>

### Constraints
- keep changes minimal
- no unrelated refactors
- stop and report if scope overlaps another Worker
- escalate uncertainty to Leader before proceeding

### Delivery Format
Use the standard delivery template exactly.

---
7. Standard Worker Delivery Template

Every Worker should end with a structured delivery block so the Leader can collect and compare outputs reliably.

## Subtask Delivery
- Completion Status:
- Summary of Work:
- Files / Targets Involved:
- Validation Performed:
- Key Findings or Changes:
- Risks / Remaining Issues:
- Items Requiring Leader Decision:

When possible, Worker output should clearly distinguish:
- verified facts
- inferred judgments
- unresolved risks
- requested decisions

---
8. Leader–Worker Collaboration Rules

Leader and Worker must collaborate through clear, bounded, verifiable task exchange.

Rules

- Leader defines the task boundary
- Worker confirms understanding before execution
- Worker reports ambiguity instead of guessing
- Leader validates results before integrating them
- All final user-facing synthesis is owned by the Leader
- Worker output should be optimized for capture, comparison, and integration

The preferred communication pattern is:

1. Leader sends a structured subtask brief
2. Worker acknowledges scope
3. Worker executes independently
4. Worker emits standardized delivery output
5. Leader captures the output
6. Leader validates and integrates

---
9. Worker–Worker Collaboration Rules

Workers should collaborate carefully and indirectly.

Default rule

Workers should not independently co-edit the same problem area without Leader coordination.

Allowed collaboration modes

- cross-checking each other’s conclusions
- validating evidence
- aligning handoff interfaces
- surfacing contradictions to the Leader

Disallowed behavior

- silent ownership overlap
- unsanctioned joint redesign
- parallel edits to the same file or subsystem without coordination
- overriding another Worker’s conclusion without escalation

The Leader is responsible for conflict resolution and output arbitration.

---
10. Recommended Multi-Agent Methods

10.1 Task Decomposition

Split a large goal into bounded subtasks with minimal overlap.

Use when:
- the work spans multiple modules
- analysis and implementation can be separated
- parallelism can reduce overall turnaround time

---
10.2 Cross-Validation

Assign the same subtask to two agents independently, then compare the outputs.

Process:
1. both agents solve the same subtask independently
2. each reviews the other’s result
3. contradictions are identified and challenged
4. the shared overlap becomes the high-confidence conclusion
5. disputed portions are marked as unresolved or lower-confidence

Use when:
- correctness matters more than speed
- the task is complex or ambiguous
- false positives or hallucinated conclusions are costly

---
10.3 Self-Falsification

Before submitting, each Worker should actively try to disprove its own result.

Minimum self-check questions:
- Did I misread the task?
- Did I exceed scope?
- Is every conclusion supported?
- Did I miss a counterexample?
- Is there a smaller or simpler valid solution?
- Are my checks sufficient?

This should be a default behavior, not an optional extra.

---
10.4 Producer–Reviewer Pattern

One Worker produces; another Worker audits.

Use when:
- a result needs independent scrutiny
- implementation quality matters
- risk of subtle errors is high

The reviewer does not repeat the entire task blindly; it focuses on:
- correctness
- completeness
- scope adherence
- risk detection
- test sufficiency

---
10.5 Structured Output Capture

Workers should communicate via structured final blocks that can be captured from tmux pane output.

This enables:
- consistent Leader-side collection
- low-friction comparison
- traceable integration
- reduced dependence on long conversational context

The goal is to make collaboration operate like a lightweight task system rather than informal chat.

---
11. Confidence and Validation Policy

Leader should classify final conclusions into three levels:

High Confidence

- independently verified
- cross-validated
- or clearly supported by strong evidence

Medium Confidence

- plausible and partially checked
- but not independently verified

Low Confidence / Needs Confirmation

- incomplete evidence
- conflicting outputs
- blocked verification
- unresolved ambiguity

This prevents overclaiming and improves downstream decision quality.

---
12. Default Role Mapping Policy

If no explicit mapping is provided, agents may use the following default convention for the current tmux window:

- pane 0 → Leader
- pane 1 → Worker 1
- pane 2 → Worker 2
- pane 3 → Worker 3 / Reviewer
- additional panes → assigned dynamically

If pane titles exist and conflict with pane index assumptions, pane title takes precedence.

If neither titles nor explicit mapping are available, use the most conservative assumption:
- only pane 0 may act as Leader
- all other panes must behave as Workers unless instructed otherwise

---
13. Required Startup Procedure for Every Agent

Before doing any real work, every agent should follow this startup sequence:

1. Inspect current pane identity
2. List all panes in the current tmux window
3. Infer role from pane title, explicit mapping, or pane index
4. Identify the Leader pane
5. Identify all Worker panes
6. Adopt the correct behavior for that role
7. Avoid any global coordination unless confirmed as Leader

Recommended tmux commands:

tmux display-message -p 'session=#{session_name} window=#{window_index} pane=#{pane_index} pane_id=#{pane_id} title=#{pane_title}'

tmux list-panes -F '#{session_name}:#{window_index}.#{pane_index} pane_id=#{pane_id} title=#{pane_title} active=#{pane_active}'

If acting as Leader, additionally use:

tmux capture-pane -p -t <session>:<window>.<pane> -S -120

tmux send-keys -t <session>:<window>.<pane> '<message>' Enter

---
14. Core Principle

Leader is responsible for overall correctness; Workers are responsible for local correctness.
Collaboration quality depends on explicit role discovery, bounded task assignment, structured delivery, and deliberate verification.
