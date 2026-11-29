"""Reproduce the held known Identity child from the exact scoped source inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile

OWNER = "server/platform/persistence/owner-transaction.ts"
COMPILER = "node_modules/typescript/lib/typescript.js"
EMIT = "scripts/sql-review/cloud-p0d-known-work-v1/child/emit.cjs.txt"
WORK_MANIFEST = "scripts/sql-review/cloud-p0d-known-work-v1/child/manifest.json"
OLD_FIXTURE = "review-output/scoped-read-companion-rehearsal/fixtures.json"
PINS = {
    OWNER: "fb94f8843d89d33bd3025eab49aeed498101efd392983f76b3db2b6b4fca2c84",
    COMPILER: "3ae902c92cc44dace175c0e69e13a4b0899f6983c6121d76b9ab8dd5795e7675",
    "node_modules/typescript/package.json": "822ef7ca6452205657b6288b066481ecf508bfbf43455d715cf7d3ec457561e6",
    "package-lock.json": "89ed7e1a71409fbab67118d310ffde9f6e76d1cea65992d234bdd08d7e1bc3de",
    "contracts/shared/SH-001.v1.schema.json": "4c933fdf127de0169e4743c3e5eb197fb9a7ab36cd0a493a6431fdc942ac3aaa",
    EMIT: "3eba3b6b3dce407f2a881dd2597adb582984cb2c78c1ec60e98a4cbc7600e136",
    WORK_MANIFEST: "8f1f7aba261f6310ce2120f2220cdd9aa67f84ce4e0f3784407481a43cfbc9de",
    OLD_FIXTURE: "7f5bd6e713a1f0eaf330c2acf0267cd45aa2e8f47467e03d6f4c4c6dc754420c",
}
TOOL_SHA = "5a5deaff7aa721dd3b26be84f3ab1e9da1c1880ad902bced3be39dd5cc9e15f5"
TOOL_BYTES = 113920987
NODE_BYTES = 126879696
NODE_SHA = "e32e2d16081cf644f88392934288086e7662529d0d43277c34f7aad2207cfafb"
FIELDS_SHA = "5a777a31ee4f8a6f7ed35b53b1a23dd5dd0c647e169cefaf4f7e479e790cd8e1"
CHILD = "known-identity-child.mjs"
PROOF = "confirm-known-provider-account.ts"
SUPPORT = ("prepare.py", "emit.cjs", PROOF, "test-child.mjs", "test-binding.cjs")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def metadata(raw):
    return {"bytes": len(raw), "sha256": sha(raw)}


def pinned(root, name, expected):
    candidate = root / name
    assert candidate.resolve(strict=True) == candidate and candidate.is_file(), name
    raw = candidate.read_bytes()
    assert sha(raw) == expected, name
    return raw


def member(directory, name):
    path = directory / name
    if not path.exists() and name != "prepare.py":
        path = directory / (name + ".txt")
    assert path.resolve(strict=True) == path and path.is_file(), name
    return path.read_bytes()


def fixture_projection(fixture, child):
    source = json.loads(fixture)
    original = source["grants"]["authprovideraccount-positive-root"]
    assert original["database_login_role"] == "wa_app_runtime" and original["issuer_service"] == "wa_context_issuer"
    assert original["owner_module_id"] == "identity_access" and original["action"] == "SH-003.v1"
    assert original["target_kind"] == "AuthProviderAccount" and original["service_principal"] is None
    assert original["policy_version"] == "scoped-read-companion.v1"
    assert original["source_generation"] == original["security_generation"] == "0"
    target, user = original["target_id"], original["principal_user_id"]
    fields = [item for item in original["allowed_fields"] if item.startswith(f"AuthProviderAccount/{target}/")]
    assert len(fields) == 17 and fields == sorted(set(fields)) and sha("\n".join(fields).encode()) == FIELDS_SHA
    assert all(value.encode() in child for value in (target, user, FIELDS_SHA, original["policy_version"]))


def node_from_archive(tool):
    with tool.open("rb") as stream:
        assert tool.stat().st_size == TOOL_BYTES and hashlib.file_digest(stream, "sha256").hexdigest() == TOOL_SHA
        stream.seek(0)
        with tarfile.open(fileobj=stream, mode="r:gz") as archive:
            item = archive.getmember("node/bin/node")
            assert item.isfile() and item.size == NODE_BYTES
            binary = archive.extractfile(item).read()
    assert len(binary) == NODE_BYTES and sha(binary) == NODE_SHA
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--tool-archive", type=Path, required=True)
    parser.add_argument("destination", type=Path, help="New absolute scratch directory outside the checkout")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run with assertion checking enabled")
    here = Path(__file__).resolve().parent
    root, tool, destination = args.source_root, args.tool_archive, args.destination
    for path, directory in ((root, True), (tool, False), (destination.parent, True)):
        if path.resolve(strict=True) != path or not (path.is_dir() if directory else path.is_file()):
            parser.error("all paths must be absolute and canonical")
    if not destination.is_absolute() or destination.exists() or destination.is_relative_to(root):
        parser.error("destination must be fresh and outside the checkout")
    source = {name: pinned(root, name, expected) for name, expected in PINS.items()}
    child = member(here, CHILD)
    support = {name: member(here, name) for name in SUPPORT}
    assert support["emit.cjs"] == source[EMIT]
    fixture_projection(source[OLD_FIXTURE], child)
    binary = node_from_archive(tool)
    prior = json.loads(source[WORK_MANIFEST])
    assert metadata(binary) == prior["node"] and TOOL_SHA == prior["rehearsal_tool_archive_sha256"]
    destination.mkdir(mode=0o700)
    node = destination / "node"
    node.write_bytes(binary)
    node.chmod(0o700)
    environment = {"LANG": "C", "LC_ALL": "C", "TZ": "UTC"}
    assert subprocess.check_output([node, "--version"], timeout=5, env=environment) == b"v24.22.1\n"
    for name, raw in {CHILD: child, **support}.items():
        (destination / name).write_bytes(raw)
    proof = f"proof/{PROOF}"
    options = {"source": {OWNER: OWNER, str(destination / PROOF): proof}, "compiler": metadata(source[COMPILER])}
    compiled = json.loads(subprocess.check_output(
        [node, destination / "emit.cjs", root, destination / "compiled", json.dumps(options)],
        timeout=20, env=environment))
    assert set(compiled["files"]) == {"package.json", OWNER[:-3] + ".js", proof[:-3] + ".js"}
    for name in ("package.json", OWNER[:-3] + ".js"):
        assert compiled["files"][name] == prior["compiled"]["files"][name]
    runtime = {CHILD: metadata(child), **{f"compiled/{name}": value for name, value in compiled["files"].items()}}
    manifest = {
        "schema": "workinants.p0e-known-identity-child-source-manifest.v1",
        "author": "/root/track_node",
        "execution": "NOT_RUN",
        "posture": "D",
        "assertion_promotions": 0,
        "child": metadata(child),
        "compiled": compiled,
        "node": metadata(binary),
        "rehearsal_tool_archive_sha256": TOOL_SHA,
        "runtime_files": runtime,
        "source_pins": PINS,
        "support_files": {name: metadata(raw) for name, raw in support.items()},
    }
    payload = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    (destination / "manifest.json").write_bytes(payload)
    print(sha(payload))


if __name__ == "__main__":
    main()
