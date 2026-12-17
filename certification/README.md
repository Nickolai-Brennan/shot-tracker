# Data source dictionary

All tables are in PostgreSQL schema certification. IDs are internal identity keys, not PGA TOUR identifiers.

| Table | Grain | Key attributes |
|---|---|---|
| source_registry | provider | code, name, base_url, enabled |
| source_endpoints | provider operation | operation, method, path |
| source_functions | provider function revision | name, revision, signature, endpoint_id |
| source_parameters | function argument | name, data_type, required, default_value |
| source_response_schema | function field | field_path, data_type, nullable, unit |
| source_test_fixtures | function test case | arguments, provenance, verified_at |
| source_validation_runs | execution | external_run_id, started_at, finished_at, status |
| source_validation_results | individual check | run_id, function_id, fixture_id, check_name, status, row_count, elapsed_ms, details |
| source_validation_errors | error occurrence | result_id, error_code, message, resolved_at |
| source_field_mapping | field pair | from_field_id, to_field_id, transform, verified_at |
| source_response_archive | response file | result_id, uri, sha256, representation, captured_at |
| source_certification | function per run | level, rationale, certified_at |
| source_ingestion_runs | collection execution | function_id, certification_id, status, rows_written, checkpoint |
| source_coverage | measured scope | season, tournament_id, player_id, round_number, expected_count, observed_count |

## Certification policy

L0 registered; L1 nonempty response captured; L2 explicit schema checks passed; L3 domain keys, units, null and coverage checks passed; L4 independent cross-validation passed; L5 approved production regression and ingestion controls. The current engine grants at most L1. Shared fields matching does not establish independent validation because both wrappers use the same upstream API. Empty and missing fixture results remain uncertified. Library output is not raw HTTP evidence.

## Execution

Apply migration once with `psql -v ON_ERROR_STOP=1 -f certification/migrations/001_source_certification.sql` against an approved database. Run `python certification/validate.py evidence` after both library probes. Outputs: full-comparison.json and certification-report.json. Database loading is not yet wired; reports remain artifacts. No production database is modified by CI.

## Fixture provenance

R2026475, player 39971 and round 1 returned data in earlier runs. Course 665, hole 1 and record 2-1-11 were recovered as candidates; successful endpoint calls must verify them. Content path remains unresolved. Empty live-only endpoints need an active-event test. Never store API credentials in evidence.
