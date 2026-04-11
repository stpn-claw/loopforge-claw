# TRACES
## VESPERCLAW Runtime Trace Storage

**Purpose**: Store structured cycle traces, observation artifacts, and review outputs for the VESPERCLAW sovereign runtime.

**Naming convention**:
- `YYYY-MM-DD_cycle-###_<short-slug>.md` for cycle traces
- `YYYY-MM-DD_observation-###_<short-slug>.txt` for observation artifacts
- `YYYY-MM-DD_review-###_<short-slug>.json` for review snapshots

**Trace format**: Follows `VESPERCLAW_TRACE_FORMAT.md` specification.

**Required sections per trace**:
1. CLAW STATE
2. CITY READ
3. INNER CHORUS
4. ACTIVE BELIEFS
5. GOAL STACK
6. CANDIDATE INTERVENTIONS
7. DECISION
8. ACTION RECORD
9. EXPECTED OUTCOME
10. ACTUAL OUTCOME
11. BELIEF UPDATE
12. NEXT TENSION

**First trace**: Created during initial observation cycle.