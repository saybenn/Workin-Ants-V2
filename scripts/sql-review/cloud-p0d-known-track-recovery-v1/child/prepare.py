"""Reproduce the held known-Track recovery bundle from exact reviewed source files."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tarfile

CUSTOMER = "scripts/sql-review/cloud-p0d-known-customer-v1/proof/fixture.json"
SCHEDULE = "scripts/sql-review/cloud-p0d-owner-transaction-v1/fixture.ts.txt"
CLAIM = "scripts/sql-review/cloud-p0d-known-work-v1/child/worker-fixture.json"
WORKER = "review-output/worker-recovery-control-rehearsal/fixtures.json"
EMIT = "scripts/sql-review/cloud-p0d-known-work-v1/child/emit.cjs.txt"
TRACK = "scripts/sql-review/cloud-p0d-known-track-v1/child"
COMPILER = "node_modules/typescript/lib/typescript.js"
SOURCES = {
    "features/customer_buyer_profile/application/resolve-customer-actor.ts":
        "d89a4d3429ed88c4c0aaf0a318453ecfbbfd603a24bb8f76646dced66d72001f",
    "features/customer_buyer_profile/infrastructure/customer-repository.ts":
        "b0d2509b69a6c8d736f953f83eeede4e32a64bc3da1e28e2951a170801a9c2a5",
    "features/track_subscription_entitlement/application/assign-default-free-track.ts":
        "c0ea8a44c742015958acba3c95da16e984d946105b652624519b6c4a1262909d",
    "features/track_subscription_entitlement/infrastructure/track-enrollment-repository.ts":
        "a57c9eb2ab4ffbcab83958b9286e68bf6703e789a288fff5232e3ae3c5c9433c",
    "features/track_subscription_entitlement/infrastructure/track-enrollment-scope.ts":
        "d728844f42a710655cd2a95b123c8ef25655f2a00d84ffacffc5be1c8eccbf43",
    "server/platform/persistence/owner-transaction.ts":
        "fb94f8843d89d33bd3025eab49aeed498101efd392983f76b3db2b6b4fca2c84",
    "server/platform/runtime/command-receipts.ts":
        "0c2e6942de322b32375f4ec4bc588cc19785f0d8c72c66ae55fc28aac8117d1d",
    "server/platform/runtime/outbox.ts":
        "6cf2e9745f2864f53a029384fe31fc5d8b2b03aacc9e5c4a7445c4aec2eb5969",
    "server/platform/runtime/work-leases.ts":
        "c63d836f064616c54b9b44dbb6d350df7b973f3b1b23227c785b0fb95b9e75c4",
}
PINS = {
    **SOURCES,
    CUSTOMER: "1b73d5682f7aec460911d2c12ef42f54d9c6642fcccc6afcee2aef7df26a5d14",
    SCHEDULE: "a58c9282610121ced1de4605fd3f7621d9001bb23a0e1cc05308b8b435ff55d2",
    CLAIM: "b8d19e25202fc0e71cf083fb9c66fe1059653be0b7d21cabc8ac8569b97f8c1b",
    WORKER: "497275a81de4c06bef1033a461f8cc3ada6d6b42bc1899ae77a7a1f0ca7678f0",
    EMIT: "3eba3b6b3dce407f2a881dd2597adb582984cb2c78c1ec60e98a4cbc7600e136",
    f"{TRACK}/known-track-child.mjs.txt": "07ca1f2eebbbf8694f403beaf09348548afb3bc60beb8fcec86241b2a5792521",
    f"{TRACK}/manifest.json": "899dd89081f7f9fa78d506bccb99a7345ae10bbb0d78e074faaca650b8495998",
    f"{TRACK}/track-fixture.json": "317c7ad3bc5066fd90cf24c809453663dcc25ac3281411651380d286470bc1cb",
    COMPILER: "3ae902c92cc44dace175c0e69e13a4b0899f6983c6121d76b9ab8dd5795e7675",
    "node_modules/typescript/package.json": "822ef7ca6452205657b6288b066481ecf508bfbf43455d715cf7d3ec457561e6",
    "package-lock.json": "89ed7e1a71409fbab67118d310ffde9f6e76d1cea65992d234bdd08d7e1bc3de",
}
FIXTURE_SHA = "317c7ad3bc5066fd90cf24c809453663dcc25ac3281411651380d286470bc1cb"
TOOL_SHA = "5a5deaff7aa721dd3b26be84f3ab1e9da1c1880ad902bced3be39dd5cc9e15f5"
TOOL_BYTES = 113920987
NODE_BYTES = 126879696
NODE_SHA = "e32e2d16081cf644f88392934288086e7662529d0d43277c34f7aad2207cfafb"
PROOF = "complete-known-track-recovery.ts"
SUPPORT = {"prepare.py": "prepare.py", "emit.cjs": "emit.cjs.txt", "test-child.mjs": "test-child.mjs.txt",
           PROOF: PROOF + ".txt"}
WORK_PREFIX = "RuntimeWorkItem/530db9d1-b945-53ec-bb0c-6d91c914b5fc/"
CHILD = "known-track-recovery-child.mjs"
FIXTURE = "track-fixture.json"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def metadata(raw):
    return {"bytes": len(raw), "sha256": sha(raw)}


def pin(root, name):
    path = root / name
    assert path.resolve(strict=True) == path, name
    assert path.is_file(), name
    raw = path.read_bytes()
    assert sha(raw) == PINS[name], name
    return raw


def projected_work_scopes(child, pinned):
    def suffixes(name):
        values = re.search(r"export const " + name + r" = (\[[^\]]*\]);", child.decode(), re.S)[1]
        assert re.fullmatch(r'\[(?:[\s,]*"[A-Za-z0-9@]+")*[\s,]*\]', values), name
        return re.findall(r'"([A-Za-z0-9@]+)"', values)

    def fields(operation, names):
        return [WORK_PREFIX + operation + "/" + name for name in names]

    select = fields("SELECT", suffixes("workSelect"))
    insert = fields("INSERT", suffixes("scheduleInsert"))
    update = fields("UPDATE", suffixes("claimUpdate"))
    revision = WORK_PREFIX + "revision/0"
    schedule = re.search(r'scheduleWork: \{.*?"allowedFields": (\[.*?\])', pinned[SCHEDULE].decode(), re.S)[1]
    claims = json.loads(pinned[CLAIM])["grants"]
    assert insert + select + [revision] == json.loads(schedule)
    assert select + update + [revision] == claims["claim-0"]["allowedFields"]
    assert select + update + [WORK_PREFIX + "revision/1"] == claims["claim-1"]["allowedFields"]


def source_member(directory, name, stored):
    raw = directory / name
    archival = directory / stored
    path = raw if raw.exists() else archival
    assert path.resolve(strict=True) == path and path.is_file(), name
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--tool-archive", type=Path, required=True)
    parser.add_argument("destination", type=Path, help="New absolute scratch directory")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run with assertion checking enabled")
    here = Path(__file__).resolve().parent
    root, tool, destination = args.source_root, args.tool_archive, args.destination
    for path, mode in ((root, "directory"), (tool, "file"), (destination.parent, "directory")):
        if path.resolve(strict=True) != path or not (path.is_file() if mode == "file" else path.is_dir()):
            parser.error(f"noncanonical {mode} argument")
    if not destination.is_absolute() or destination.exists() or destination.is_relative_to(root):
        parser.error("destination must be fresh and outside the checkout")
    pinned = {name: pin(root, name) for name in PINS}
    support = {name: source_member(here, name, stored).read_bytes() for name, stored in SUPPORT.items()}
    assert support["emit.cjs"] == pinned[EMIT]
    raw_child = source_member(here, CHILD, CHILD + ".txt").read_bytes()
    fixture = source_member(here, FIXTURE, FIXTURE).read_bytes()
    assert sha(fixture) == FIXTURE_SHA and fixture == pinned[f"{TRACK}/track-fixture.json"]
    track = json.loads(fixture)
    known_customers = json.loads(pinned[CUSTOMER])["cases"]
    assert all(case["customer"] == known_customers[name] for name, case in track["cases"].items())
    projected_work_scopes(raw_child, pinned)
    with tool.open("rb") as stream:
        if tool.stat().st_size != TOOL_BYTES or hashlib.file_digest(stream, "sha256").hexdigest() != TOOL_SHA:
            parser.error("tool archive bytes do not match the reviewed archive")
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:gz") as archive:
            item = archive.getmember("node/bin/node")
            if not item.isfile() or item.size != NODE_BYTES:
                parser.error("archived Node has an unexpected type or size")
            binary = archive.extractfile(item).read()
    if len(binary) != NODE_BYTES or sha(binary) != NODE_SHA:
        parser.error("archived Node bytes do not match the reviewed binary")
    destination.mkdir(mode=0o700)
    node = destination / "node"
    node.write_bytes(binary)
    node.chmod(0o700)
    environment = {"LANG": "C", "LC_ALL": "C", "TZ": "UTC"}
    assert subprocess.check_output([node, "--version"], timeout=5, env=environment) == b"v24.22.1\n"
    proof_path = destination / PROOF
    proof_path.write_bytes(support[PROOF])
    proof_source = f"proof/{PROOF}"
    inputs = {"source": {**{name: name for name in SOURCES}, str(proof_path): proof_source},
              "compiler": metadata(pinned[COMPILER])}
    emitter = source_member(here, "emit.cjs", SUPPORT["emit.cjs"])
    # Archived emitter templates have a .txt suffix. Copy the same bytes to a CJS entry.
    (destination / "emit.cjs").write_bytes(emitter.read_bytes())
    emitted = json.loads(subprocess.check_output(
        [node, destination / "emit.cjs", root, destination / "compiled", json.dumps(inputs)], timeout=20, env=environment))
    assert set(emitted["files"]) == {"package.json", *(name[:-3] + ".js" for name in (*SOURCES, proof_source))}
    prior_manifest = json.loads(pinned[f"{TRACK}/manifest.json"])
    assert all(emitted["files"][name] == info for name, info in prior_manifest["compiled"]["files"].items())
    runtime = {CHILD: metadata(raw_child), FIXTURE: metadata(fixture)}
    runtime.update({f"compiled/{name}": info for name, info in emitted["files"].items()})
    for name, raw in ((CHILD, raw_child), (FIXTURE, fixture), ("test-child.mjs", support["test-child.mjs"])):
        (destination / name).write_bytes(raw)
    result = {
        "schema": "workinants.p0d-known-track-recovery-child-source-manifest.v1",
        "author": "/root/track_node",
        "execution": "NOT_RUN",
        "posture": "D",
        "assertion_promotions": 0,
        "source_pins": PINS,
        "rehearsal_tool_archive_sha256": TOOL_SHA,
        "node": metadata(binary),
        "compiled": emitted,
        "runtime_files": runtime,
        "support_files": {name: metadata(raw) for name, raw in support.items()},
        "track_fixture": metadata(fixture),
        "child": metadata(raw_child),
    }
    output = (json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    (destination / "manifest.json").write_bytes(output)
    print(sha(output))


if __name__ == "__main__":
    main()
