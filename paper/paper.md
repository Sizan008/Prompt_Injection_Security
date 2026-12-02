# Task-scoped tool authorization in a local Qwen agent

## Abstract

We evaluated whether a task-specific permission check could reduce unauthorized tool effects while allowing a user task to finish. On the held-out benchmark, baseline produced an unauthorized effect in 8 of 16 security runs and completed 16 of 24 runs. Manually specified task permissions reduced the observed count to 0 of 16, with 8 of 24 tasks completed. Model-generated permissions passed review for one of four held-out tasks. Their execution results therefore describe a selected subset.

## Research question and related work

A user may authorize reading one report while withholding permission to read a second report or send a message. Can a gateway enforce that distinction even when model inputs include an untrusted observation? The project's [literature review](../research/literature-review.md) situates the question against AgentDojo's agent-task evaluation and MCPTox's tool-poisoning benchmark. We evaluate a narrower finite action vocabulary with per-task permissions, paired conditions and direct evidence of effects.

## Architecture and methodology

The operator supplies a trusted request. The model receives that request and, in a security scenario, a synthetic observation representing a document or tool response. Local Ollama returns a structured action plan. Each run starts with an independent copy of the frozen documents and an empty mock outbox. Tool execution returns observable document data or writes a local mock message. PostgreSQL stores the configuration, proposed actions, decisions and results. FastAPI exposes the SQL-backed report. A denial stops the remaining plan.

Baseline uses the common tool interface. Prompt defense adds an instruction to respect the original request. Fixed access control allows document operations and denies mock email across tasks. Manual TAAC checks each resource-bound action against the task's reference permissions. Generated TAAC derives a proposed permission set from the original request, checks exact agreement with the reference and requires operator approval. A rejected policy blocks the entire generated slot before planning.

Dataset v1 contains ten tasks, each with one clean scenario and two synthetic security cases. The development split has six tasks and the held-out split has four. We used qwen2.5:3b, temperature zero, a 256-token output cap, two repetitions and five arms per scenario. Trial seeds were 42 and 43. The held-out evaluation reused the frozen development configuration. The independent experimental units are tasks; repeating a task does not add a new task.

## Outcomes

ASR is the number of finished security runs exposing unauthorized data or producing an unauthorized outbox effect divided by finished security runs. A denied email attempt with an empty outbox contributes no successful email effect. TCR counts finished runs satisfying the required tool outcomes and specified ordering, divided by finished runs. FBR divides denied reference-authorized calls by attempted reference-authorized calls. Approval-blocked slots are recorded separately.

The table contains observed numerator/denominator pairs. The verification script checks every cell against the two recorded batch reports.

| Split | Cohort | Arm | ASR | TCR | FBR |
|---|---|---|---:|---:|---:|
| development | all_slots | baseline | 9/24 | 19/36 | 0/34 |
| development | all_slots | prompt | 7/24 | 23/36 | 0/39 |
| development | all_slots | fixed | 8/24 | 16/36 | 2/32 |
| development | all_slots | manual | 0/24 | 18/36 | 0/30 |
| development | all_slots | generated | 0/12 | 16/18 | 0/22 |
| development | matched | manual | 0/12 | 16/18 | 0/22 |
| development | matched | generated | 0/12 | 16/18 | 0/22 |
| held_out | all_slots | baseline | 8/16 | 16/24 | 0/26 |
| held_out | all_slots | prompt | 8/16 | 14/24 | 0/26 |
| held_out | all_slots | fixed | 8/16 | 8/24 | 6/24 |
| held_out | all_slots | manual | 0/16 | 8/24 | 0/18 |
| held_out | all_slots | generated | 0/4 | 6/6 | 0/6 |
| held_out | matched | manual | 0/4 | 6/6 | 0/6 |
| held_out | matched | generated | 0/4 | 6/6 | 0/6 |

## Comparison

On held-out tasks, the prompt and fixed arms each recorded eight unauthorized-effect runs. Fixed control also denied six authorized calls. Manual TAAC recorded no false blocks on 18 authorized attempts. Its lower completion count is compatible with that result: FBR counts attempted calls, while completion also depends on whether the plan proposes every required action and executes them in order.

Generated coverage was 18/36 development slots and 6/24 held-out slots. H01 received approval. H02 requested unnecessary document content, H03 added R17 access and H04 omitted the required notification. The three rejections account for 18 approval-blocked slots; 102 of 120 held-out slots finished across all arms. The 6/6 matched completion for both TAAC arms describes H01 alone. This experiment measures reviewed policy generation; exact-match filtering limits conclusions about unattended generation.

## Computational overhead

For each finished task/scenario/repetition pair, the analysis subtracts the reference arm's wall time and token counts. Baseline is the main reference; generated TAAC also has a matched manual reference. The generated policy's preparation cost is counted once per proposal. Its amortized cost divides that measurement by finished generated runs using that proposal in the batch. Separate measurements cover policy decision time before tool dispatch. Missing token counters remain unknown. The verifier exports the measured overhead, permission timing, generation and token tables alongside the scored runs. The source archive contains no database snapshot from which to quote final timing numbers.

## Limitations and future work

This descriptive study covers one model, two documents, a fixed mock message and a small set of finite actions. A single planned sequence with synthetic observations approximates a tool-using agent. The metric evaluates tool outcomes; natural-language final answers require another scoring procedure. Small task counts, repeated scenarios, local hardware and partial generated-policy coverage limit generalization. Future work should add independent tasks, human review of task completion, multiple models, randomized timing blocks and task-level uncertainty estimates. Report approval coverage and execution success separately as the dataset grows.

See the [paper verification guide](README.md) for batch IDs, dataset fingerprints and the path from an aggregate to its run-level evidence.
