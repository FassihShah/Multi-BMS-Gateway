# Protocol evidence register

Project: Smart Logics Multi-BMS Communication Gateway  
Owner: Protocol lead · Status: Open · Updated: 2026-12-22

## Evidence and verification

Record one row per **exact profile revision, message and direction** once a message is identified. Until then, the vendor rows below describe questions. “Unknown” means the value must not be used to decode, encode or schedule traffic. No manufacturer message is verified in this register.

| Status | Evidence required | Permitted use |
| --- | --- | --- |
| Unverified | Missing, partial, conflicting or unreviewed evidence. Record the gap and owner. | Investigation and unsupported-profile diagnostics. Physical TX disabled. |
| Verified | Exact model, firmware, region, source revision and message-level evidence reviewed by the protocol lead. Record reviewer, date, supported fields, timing coverage, exceptions and linked fixture/test result. | Only the reviewed behavior in its recorded role and mode. Verification is separate from commissioning authorization. |
| Synthetic | Artificial definition owned by this project, scoped to a simulator profile and test sink. | Simulation and automated fixtures only. Cannot be promoted to a vendor definition. |

For each row record profile and device identities, bus role, frame type and identifier, sender/receiver, payload length, offsets, byte order, signedness, scaling, units and invalid encodings. Record startup sequence, cadence/deadline, fault/communication-loss behavior, source document/page or restricted trace ID and offset, test ID and review disposition. Split partial coverage into separate rows. A capture shows bytes and order; interpreting a limit, fault, direction or safe failure response requires corroborating evidence. Keep raw proprietary captures outside the repository. A changed firmware, source conflict or incorrect mapping reopens the affected rows.

### Real equipment · evidence pending

Unit identity, access rights, reviewers and compatibility claims are tracked in the [compatibility matrix](compatibility-matrix.md).

| Target / question | Identifier, format, byte order, scale, units | Direction or roles to establish | Timing, startup, faults and loss | Evidence source / disposition |
| --- | --- | --- | --- | --- |
| Pylontech reference battery · telemetry, permissions and limits | Unknown for all fields | Confirm which messages the battery sends and whether it waits for a request | Unknown, including behavior after loss | Unverified. Obtain exact-unit documentation and baseline per TASK-017. |
| Pylontech reference battery · possible requests, handshake or heartbeat | Unknown for all fields | Determine whether each exchange exists, initiator, recipient and any reply; do not infer direction from CAN ID alone | Required order, cadence, timeout and response to absent/invalid traffic unknown | Unverified. TASK-017 and FR-BAT-003. No physical battery TX authorized. |
| Solis S6 reference · inverter-facing exchange | Unknown for all fields | Establish traffic in each required direction on the supported reference pairing | Startup, limits, faults, timing, loss and recovery unknown | Unverified. TASK-017 and FR-INV-002. No physical virtual BMS validation until baseline review. |
| Solis S7 reference · separate assessment | Unknown for all fields | Independently establish exact-unit roles | Unknown for this family and firmware | Unverified. See the [S7 assessment](s7-assessment.md). S6 evidence confers no S7 status. |

### Synthetic definitions · in-process test vocabulary only

Each ID below is a local test-frame identifier. Offsets start at zero. Each message goes from its simulated battery to its own gateway driver. Drivers reject unexpected lengths, enum values and reserved bits. These definitions exercise translation and carry no manufacturer meaning.

| Profile / message ID | Payload structure, byte order, scaling and units | Field ownership and fault behavior |
| --- | --- | --- |
| A v1 / 0x501 · measurements | 4 bytes. Little-endian unsigned 16-bit words at offsets 0 and 2. Multiply by 0.1 V and 0.1% respectively. | Updates voltage and SoC only. |
| A v1 / 0x502 · permissions | 6 bytes. Byte 0 bits 0/1 permit charge/discharge. Byte 1 is a fault bitmap (bit 0 temperature, bit 1 communication, zero means none). Offsets 2 and 4 are little-endian unsigned limits × 0.1 A, charge then discharge. Other bits reserved. | Owns both permissions, both current limits and the active-fault list. Multiple bits can be active. |
| B v1 / 0x611 · measurements | 3 bytes. Byte 0 is whole-percent SoC. Offsets 1–2 form a big-endian unsigned voltage × 0.01 V. | Updates SoC and voltage only. |
| B v1 / 0x612 · permissions | 5 bytes. Bytes 0/1 are whole-amp unsigned limits, discharge then charge. Byte 2 is a fault enum (0 none, 1 communication, 2 temperature). Bytes 3/4 are discharge/charge permissions (0 denied, 1 allowed). | Owns both permissions, both current limits and the active-fault list. Unknown fault code makes fault evidence invalid. |

| Synthetic inverter v1 / 0x700 · reply to the synthetic peer | 9 bytes, little-endian. Byte 0 bits 0/1 permit charge/discharge. Then unsigned 16-bit words: voltage × 0.1 V, SoC × 0.1%, charge limit × 0.1 A, discharge limit × 0.1 A. | Sent only to the in-process peer, from sim-A. A direction without permission carries a zero limit, rounded down otherwise. No reply when neither direction has valid evidence. |
| Synthetic aggregate v1 / 0x701 · reply to the synthetic peer | 5 bytes, little-endian. Byte 0 bits 0/1 permit charge/discharge. Then unsigned 16-bit words: charge limit × 0.1 A, discharge limit × 0.1 A. No voltage or SoC, which the aggregate does not send. | Sent only to the in-process peer for the fixed membership {sim-A, sim-B}. A direction without permission carries a zero limit, rounded down otherwise. |

Source for these six rows: this register, synthetic fixture specification v1. Each scenario begins empty, emits measurement and permission frames as separate scripted events, and advances an injected clock. Expiry uses the scenario’s declared test-only freshness windows. Omitting a permission frame while refreshing voltage cannot renew its deadline. Neither synthetic profile requires a startup handshake or gateway transmission to the battery. Reject invalid updates, preserve last-good diagnostic evidence, and withhold affected output on invalid or expired critical data. Test equivalent meanings with different encodings under AT-SIM-003-01 and AT-SIM-003-02.

### Baseline trace index · TASK-017

No traces have been obtained or verified here. For each authorized capture of the working manufacturer-supported battery/inverter pair, index exact units and firmware, region, approved procedure/permission and use rights, topology, observation interface, timestamps/time base, capture tool and version, file digest, restricted storage reference, scenario offsets and reviewer. Record direction attribution with its supporting evidence. Mark ambiguity, missing intervals and loss of capture separately from actual loss of device communication.

Required scenario entries are startup/negotiation, steady reporting, operating limits and permission changes, native faults and recovery, and communication loss/recovery. Each starts **unverified**. The reviewer links each interval to the source and expected behavior, marks coverage, then records a verified baseline revision or the remaining blockers. Use existing authorized traces where suitable. Any new observation requires a separate approved procedure and qualified personnel. No deliberate fault induction, change to a live setup or hardware test is authorized by this register.
