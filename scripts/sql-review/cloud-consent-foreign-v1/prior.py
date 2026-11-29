"""Load only the pinned predecessor used by the finite Cloud Consent proof."""

from pathlib import Path
import hashlib
import os
import stat
import sys
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent.relative_to(ROOT).as_posix()
ACCEPTED = "scripts/sql-review/cloud-consent-context-adversarial-v1"
FILES = {
    "protocol": "1a99bf6cb960d5dc8de2dd50c07f98cbd25bb2ff7c18ec72e07c95442e33a0d3",
    "prepare": "51e1977e9b0b9c91233213477e1a5a9af027f2a416c824f4d0c521ac6190253e",
    "child": "733941fc1554cdd810b3d56689dee0903eda3f7fa76617eda4d311c6c0aab144",
    "operation": "30ccce8c174f956437143ad5ecf8a9bb3852353be8422c94d0909f5cc01cdd00",
}
PINS = {f"{ACCEPTED}/{name}.py": digest for name, digest in FILES.items()}


def read(root, relative, expected):
    path = root / relative
    observed = path.lstat()
    size = 4 * 1024 * 1024
    if path.resolve(strict=True) != path or not stat.S_ISREG(observed.st_mode) or observed.st_nlink != 1:
        raise ValueError("FOREIGN_PIN_PATH")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        current = os.fstat(stream.fileno())
        raw = stream.read(size + 1)
    if current != observed or len(raw) != observed.st_size or len(raw) > size or hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("FOREIGN_PIN_DRIFT")
    return raw


def modules(root):
    before, loaded = {}, {}
    try:
        for name in FILES:
            path = f"{ACCEPTED}/{name}.py"
            source = read(root, path, PINS[path])
            module = ModuleType(f"_workinants_foreign_consent_prior_{name}")
            module.__file__ = str(root / path)
            before[name] = sys.modules.get(name)
            sys.modules[name] = module
            exec(compile(source, module.__file__, "exec", dont_inherit=True), module.__dict__)
            loaded[name] = module
    finally:
        for name, value in before.items():
            if value is None:
                del sys.modules[name]
            else:
                sys.modules[name] = value
    return SimpleNamespace(**loaded)
