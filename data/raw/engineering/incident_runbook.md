# Incident Runbook
When a production alert fires, the on-call engineer acknowledges within 5 minutes.

## Severity levels
SEV1 means full outage, page everyone and open a bridge call. SEV2 is partial degradation. SEV3 is minor.

## Rollback
To roll back a bad deploy, run the rollback pipeline in CI and confirm health checks pass.
Write a postmortem within 3 working days of any SEV1.