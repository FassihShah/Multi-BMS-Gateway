# Smart Logics gateway deployment, release and recovery

Project: Smart Logics Multi-BMS Communication Gateway  
Complexity: Advanced  
Status: In review  
Version: 0.2  
Owner: Smart Logics technical lead (proposed), with qualified electrical review for physical deployments  
Last updated: 2026-12-22  
Based on: [Approved V1 PRD v0.1](PRD.md). Companion to [V1 architecture v0.1](architecture.md).

## Installations and isolation

| Installation | Allowed resources | Setup, evidence and teardown |
| --- | --- | --- |
| Developer laptop and CI | Synthetic fixtures, in-memory transport, temporary event DB, test clock. No physical CAN device, commissioning record or bench credential. | Build from the locked manifest. Exercise the documented entry point and read-only API. Delete test state at the end of the run. |
| Authorized replay or Linux virtual CAN | Approved fixture copies and a dedicated test sink or virtual interfaces. Separate credentials, run IDs, directories and DB. | Verify fixture origin, profile and usage rights. Restrict the runtime to test interfaces. Close them and expire fixture copies under their access policy. |
| Pi passive monitoring | One approved passive battery receive path and a dedicated local evidence directory. Neither interface has output capability. | Verify artifact digest, exact configuration, permissions, electrical review and approved observation method. Record platform and reference results. Close the receiver before changing mode. |
| Supervised bench | Separate configuration and service identity with only the approved interfaces. One operator session and one physical gateway owner. Native protections and approved independent instrumentation remain in place. | Verify exact units, the reviewed supported-pair baseline from TASK-017, isolation, profile, deadlines, fault policy, signatories and scoped approval. Record the test outcome and close the session. Decommission any active authorization before removing access. |

Build the application once per supported target. Ship the tested package, pinned dependency manifest, built UI, schema and redacted configuration examples together. Record architecture/OS, dependency and artifact digests, configuration schema, and supported profile revisions. Provision real profiles and protected credentials separately. A supervisor such as systemd can restart the process into an unarmed state. Do not start a physical run solely because installation, CI or a service restart succeeded.

## Proposed release gates

| Gate | Owner and evidence | Stop or limit the claim when |
| --- | --- | --- |
| Change review and CI | Developer and reviewer check formatting, types, dependencies and secrets. Run deterministic unit, integration, API and fault tests from a clean install, including denied physical opens. Archive the revision, environment, test IDs and results. | Any mandatory check fails, a critical test is missing, or a fixture lacks redistribution rights. |
| Laptop M0 | Technical lead reproduces two distinguishable batteries, synthetic peer response and denied stale permission with the laptop offline. Record the command, results and package digest. | The demonstration requires physical dependencies, or stale evidence can authorize output. |
| Verified-profile replay | Protocol reviewer links each mapping to authorized evidence and profile revision. Compare normal, startup, missing-field and failure behavior. S6 and S7 have independent records. | Trace coverage, timing or resolution is unknown. Mark the affected capability blocked. |
| Target Pi qualification | Technical lead records measured operating headroom under expected receive rates, dashboard polling, export, storage pressure, reconnect and faults. Check isolation, installation and restore. | Queue residence, scheduler delay, transport buffering or load exceeds a verified budget or that budget is unknown. |
| Physical observation and supervised test | Qualified electrical reviewer approves the appropriate arrangement and specific failure/recovery procedure. A passive reference capture under TASK-017 has its own prior approval. For physical virtual BMS validation the reviewer must first accept that baseline and the exact unit, role and profile evidence for each enabled direction. An authorized operator records exact units and session. Review measured results against the baseline. | Missing approval blocks the affected mode. A fault ends ordinary authority. Follow only the approved device-specific procedure. |
| Four-week handover | Smart Logics project owner reviews software, verified profiles, BOM, matrix, results, deviations, backup/recovery evidence and limitations. | A hardware result lacks evidence. Record the actual narrower release scope, including simulation or passive monitoring as applicable. |

## Runtime visibility and capacity

Keep health independent of API traffic. Expose mode, run and snapshot revisions, per-field age, current safety reason, link status, last successful input, rejected frames, queue depth/high-water marks, dropped events, write errors and last observed transport submission result. Count misses, uncertain submissions and errors separately from successful exchanges. Record faults, denied sends, authorization transitions, configuration revision, export attempts and operator evidence references. Restrict high-cardinality labels and omit raw frames, secret values and vendor content.

Start with the approved load envelope of two independent synthetic devices for M0 and one physical battery for a possible bench run. Derive critical deadlines from verified profiles. Measure inter-arrival time, expiry evaluation, processing delay and bounded transport submission under the worst tested mix of inbound traffic and diagnostics. Exercise event queue saturation and retention turnover. Size queues and storage from measured rates, maximum permitted residence, event size and the approved retention period. Record headroom, maximum observed delay and test duration. These are qualification measurements; no contractual uptime target or numerical hardware deadline has been agreed.

If diagnostic writes fail, preserve bounded in-memory counters and show degraded evidence capture. Do not block the communication loop on disk recovery. If the approved bench procedure requires intact evidence, close ordinary authorization on loss of that evidence and apply only its verified failure policy. At handover disclose dropped records and the period affected.

## Evidence storage, rollback and restore

- Persist only bounded event history and approved configuration/evidence records. Keep runtime authority, cached permissions, queued output and monotonic deadlines out of backups. Store approved evidence copies separately from the Pi under Smart Logics access controls and applicable vendor terms. Set retention, copy cadence, encryption and access owners before bench deployment.
- Use a consistent SQLite backup or a quiesced, verified copy. Record schema version, artifact/config/profile digests, backup time and checksum. Keep restricted source traces separate from redacted exports. Log export scope and evidence gaps.
- Before a schema change, back up and restore a copy in an isolated test environment. Check migration integrity and previous-release readability. If incompatible, recover the matching previous application, configuration and database together. Preserve newer evidence separately under its access rules. Block rollout when recovery is unverified.
- During a recovery drill, start with empty volatile state and physical access disabled. Restore into an isolated destination, verify integrity, compare selected event IDs and revisions, run a synthetic smoke test, and demonstrate that old authorizations cannot be replayed. Capture elapsed restore time and age of the latest recoverable event. A return to physical use needs fresh acquisition and the appropriate human approval.
- **Recovery targets.** No numerical recovery time objective (RTO) or recovery point objective (RPO) is approved. For M0, software must be reproducible from the release materials. For bench evidence, the owner sets the tolerable outage and evidence-loss window before qualification. Compare the measured drill results to those targets. A successful restore establishes historical evidence only.

The Smart Logics project owner approved this operating design with architecture v0.1 on 2026-12-17. Deployment artifacts, measured timings, backups, restore drills and release results belong to later implementation and verification.
