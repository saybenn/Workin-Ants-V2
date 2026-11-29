"""Derive the finite race entry from the accepted Work child bytes."""

from hashlib import sha256

ORIGINAL = "scripts/sql-review/cloud-p0d-known-work-v1/child/known-work-child.mjs.txt"
ORIGINAL_SHA = "f23476c8b59d6bc9a45a06c152e3a6808d3090955e73ee1fca1401fdd349a79a"
ENTRY = "known-work-claim-race-child.mjs"
HELPER = "claim-race.mjs"
SCHEMA = "workinants.p0d-known-work-claim-race-node.v1"
ACK = "WA_P0D_WORK_CLAIM_RACE_ACK|"
CODE = "P0D_KNOWN_WORK_CLAIM_RACE_DERIVATION_UNCONFIRMED"


def child(raw):
    if sha256(raw).hexdigest() != ORIGINAL_SHA:
        raise ValueError(CODE)
    begin = raw.index(b"const sequence = [")
    end = raw.index(b"\n];", begin) + len(b"\n];")
    replacements = {
        raw[begin:end]: b'''const sequence = [
  ["SOURCE", "app", "source", 0, "created"],
  ["SCHEDULE", "app", "schedule", 0, "scheduled"],
  ["CLAIM", "worker", "claim-0", 18000, "single_winner"],
];''',
        b'import source from "./compiled/fixture/fixture.js";': (
            b'import source from "./compiled/fixture/fixture.js";\n'
            b'import { claimRace } from "./claim-race.mjs";'),
        b'"workinants.p0d-known-work-node.v1"': f'"{SCHEMA}"'.encode(),
        b"WA_P0D_WORK_ACK|": ACK.encode(),
        b"      const pools = [];\n      let result;": b'''      if (phase === "CLAIM") {
        closed = false;
        const checked = await claimRace(createPool, poolOptions("worker", password.worker), poolOptions("issuer", password.issuer),
          scope(workerTemplates["claim-0"], now), intent.workId, due);
        closed = checked.closed;
        requireProof(closed, "POOL_CLOSE_UNCONFIRMED");
        requireProof(checked.value, "RACE_UNCONFIRMED");
        report("PHASE_PASS", { pools_closed: true, ...checked.value });
        continue;
      }
      const pools = [];
      let result;''',
        b'"OWNER_COMMIT_UNCONFIRMED", "OWNER_DATABASE_UNAVAILABLE", "UNEXPECTED_FAILURE"].includes(code)':
            b'"OWNER_COMMIT_UNCONFIRMED", "OWNER_DATABASE_UNAVAILABLE", "RACE_UNCONFIRMED", "UNEXPECTED_FAILURE"].includes(code)',
        b"requireProof(process.argv.length === 3 && process.argv[2] === driverPath, \"DRIVER_IDENTITY\");":
            b'requireProof(process.argv.length === 3 && process.argv[2] === driverPath && process.version === "v24.22.1", "DRIVER_IDENTITY");',
    }
    if any(raw.count(old) != 1 for old in replacements):
        raise ValueError(CODE)
    for old, new in replacements.items():
        raw = raw.replace(old, new)
    return raw
