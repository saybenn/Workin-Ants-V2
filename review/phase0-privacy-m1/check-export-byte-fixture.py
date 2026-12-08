"""Check one synthetic exact-byte manifest fixture with no runtime or provider calls."""

import hashlib
import json
import tempfile
from pathlib import Path


REQUEST = "10000000-0000-4000-8000-000000000001"
FIELDS = {
    "customer_buyer_profile": {"displayName": "Synthetic Café"},
    "track_subscription_entitlement": {"status": "active"},
}
SOURCES = {
    "customer_buyer_profile": ("fixture-customer-profile", "fixture-customer-source-1"),
    "track_subscription_entitlement": ("fixture-track-subscription", "fixture-track-source-1"),
}


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def sha256(content):
    return hashlib.sha256(content).hexdigest()


def manifest_for(archive):
    return {
        "subject": "10000000-0000-4000-8000-000000000002",
        "request": REQUEST,
        "job": "fixture-export-job",
        "generation": "1",
        "createdAt": "2026-12-08T00:00:00Z",
        "actor": "fixture-privacy-export-worker",
        "correlation": "fixture-export-correlation",
        "assemblyComplete": True,
        "exclusions": [],
        "archive": {"algorithm": "SHA-256", "digest": sha256(archive), "length": len(archive)},
        "contributions": {
            owner: {
                "id": SOURCES[owner][0],
                "sourceVersion": SOURCES[owner][1],
                "serializerVersion": "fixture-json.v1",
                "fields": sorted(fields),
                "digest": sha256(encode(fields)),
                "length": len(encode(fields)),
            }
            for owner, fields in FIELDS.items()
        },
    }


def verify(archive_path, manifest_path, manifest_digest):
    manifest_bytes = manifest_path.read_bytes()
    if sha256(manifest_bytes) != manifest_digest:
        raise ValueError("manifest digest mismatch")
    manifest = json.loads(manifest_bytes)
    archive = archive_path.read_bytes()
    expected_archive = {"algorithm": "SHA-256", "digest": sha256(archive), "length": len(archive)}
    if manifest["archive"] != expected_archive:
        raise ValueError("archive byte binding mismatch")
    document = json.loads(archive)
    if (document["request"], document["generation"]) != (manifest["request"], manifest["generation"]):
        raise ValueError("request or generation mismatch")
    sections = document["contributions"]
    if not manifest["assemblyComplete"] or set(sections) != set(FIELDS) or set(manifest["contributions"]) != set(FIELDS):
        raise ValueError("required contribution missing")
    for owner, fields in sections.items():
        contribution = manifest["contributions"][owner]
        if (contribution["id"], contribution["sourceVersion"]) != SOURCES[owner]:
            raise ValueError("source identity or version mismatch")
        if sorted(fields) != contribution["fields"] or set(fields) != set(FIELDS[owner]):
            raise ValueError("unauthorized field scope")
        section = encode(fields)
        if (sha256(section), len(section)) != (contribution["digest"], contribution["length"]):
            raise ValueError("owner section byte binding mismatch")


def check_fixture():
    document = {"request": REQUEST, "generation": "1", "contributions": FIELDS}
    archive = encode(document)
    manifest = encode(manifest_for(archive))
    manifest_digest = sha256(manifest)
    assert (len(archive), sha256(archive)) == (198, "bede3bc013ad7cceee9aeaf0401967afec2ecd6d47cd91b76a26830e576be240")
    assert (len(manifest), manifest_digest) == (953, "5fddec3f64236b5306a32deb0dc850581e1d672e24af445b72ac7bf1c5fa85c3")

    with tempfile.TemporaryDirectory(prefix="wa-m1-export-byte-fixture-") as directory:
        archive_path = Path(directory, "export.json")
        manifest_path = Path(directory, "manifest.json")

        def check(label, candidate_archive, candidate_manifest, expected, digest=manifest_digest):
            archive_path.write_bytes(candidate_archive)
            manifest_path.write_bytes(candidate_manifest)
            try:
                verify(archive_path, manifest_path, digest)
            except ValueError as exc:
                assert str(exc) == expected, (label, str(exc))
            else:
                assert expected is None, label
            print(f"PASS {label}")

        check("exact disk bytes and manifest", archive, manifest, None)
        check("identical bytes replay", encode(document), manifest, None)
        check("same-length byte change", archive.replace(b"active", b"paused"), manifest, "archive byte binding mismatch")
        check("truncated archive", archive[:-1], manifest, "archive byte binding mismatch")
        check("manifest change", archive, manifest + b"\n", "manifest digest mismatch")

        missing = encode({**document, "contributions": {"customer_buyer_profile": FIELDS["customer_buyer_profile"]}})
        rebound_manifest = encode(manifest_for(missing))
        check("missing required owner despite valid archive hash", missing, rebound_manifest,
              "required contribution missing", sha256(rebound_manifest))

        changed_owner = archive.replace(b"active", b"paused")
        rebound_manifest = encode(manifest_for(changed_owner))
        check("changed owner section despite valid archive hash", changed_owner, rebound_manifest,
              "owner section byte binding mismatch", sha256(rebound_manifest))

        changed_fields = {**FIELDS, "customer_buyer_profile": {"displayName": "Synthetic Café", "extraField": "fixture"}}
        expanded = encode({**document, "contributions": changed_fields})
        rebound_manifest = encode(manifest_for(expanded))
        check("extra field despite valid archive hash", expanded, rebound_manifest,
              "unauthorized field scope", sha256(rebound_manifest))

        changed_generation = encode({**document, "generation": "2"})
        rebound_manifest = encode(manifest_for(changed_generation))
        check("stale generation binding despite valid archive hash", changed_generation, rebound_manifest,
              "request or generation mismatch", sha256(rebound_manifest))

    assert not Path(directory).exists()
    print(f"archive bytes={len(archive)} sha256={sha256(archive)}")
    print(f"manifest bytes={len(manifest)} sha256={manifest_digest}")
    print("PASS exact temporary fixture directory removed")


if __name__ == "__main__":
    check_fixture()
