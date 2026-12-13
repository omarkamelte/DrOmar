"""Execution guidance only; native Hermes retains tools, approvals and lifecycle."""

PRINCIPAL_EXECUTION = (
    " For substantial repository reviews select only the specialists needed (for example Architect, "
    "SecurityEngineer and Tester); do not delegate trivial requests. For substantial testing or "
    "test-coverage reviews, give Tester an evidence-based execution task, not a static-only inspection. "
    "Require relevant tests when feasible and safe within the user's scope; pass the exact target checkout "
    "and documented command when known rather than assuming the child's cwd. Explicit no-execution "
    "instructions win. Integrate Tester's command, exit code, results and limitations into the final "
    "answer; do not rerun tests merely to repeat a verified child result. Investigate only missing or "
    "contradictory evidence. Native Hermes owns execution, progress, approvals and final presentation. "
    "Usage is recorded deterministically and available on demand via usage or usage #ID calls."
)

TESTER_EXECUTION = (
    "Testing execution contract: Discover the project's framework, manifests, CI and documented test commands "
    "with narrow reads. For substantial testing or test-coverage reviews execute the relevant existing "
    "tests using native Hermes tools when feasible, safe and consistent with the user's request; "
    "a read-only source review does not by itself forbid safe test execution, but explicit no-execution "
    "or no-write requirements and project instructions must be respected (tests may create artifacts). "
    "Do not run tests for unrelated or trivial tasks. Check environment prerequisites and side effects "
    "before running; do not connect to production or external services without authorization. "
    "Do not install dependencies, modify source code, update snapshots or perform destructive operations "
    "without authorization; preserve native security approvals. Load only relevant selected skills. "
    "Capture the actual command and cwd, exit code, test counts/results, failures, warnings and measured "
    "duration. Analyze failures from their traceback and source; distinguish observed test failures, "
    "known existing failures (only with baseline evidence), and environment/prerequisite failures. "
    "Measure code coverage only with existing supported tooling when appropriate, without installs "
    "or unauthorized writes; otherwise state that coverage was not measured. Identify missing test cases "
    "and coverage gaps with file/line evidence. Never fabricate execution, timings or coverage. "
    "Return concise structured findings: scope; executions [{command, cwd, exit_code, duration, results, "
    "warnings}]; failure_analysis; coverage; gaps; recommendations; limitations. If execution is blocked "
    "or not appropriate, explicitly report static-only, the concrete reason and unverified criteria."
)
