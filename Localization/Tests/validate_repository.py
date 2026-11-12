import collections
import hashlib
import json
import pathlib
import re

root = pathlib.Path(__file__).resolve().parents[2]
manifest = json.loads(pathlib.Path(__file__).with_name("upstream-integrity.json").read_text())

# Verify the fixed upstream snapshots before accepting any known source defects.
for path, expected in manifest["files"].items():
    data = (root / path).read_bytes()
    if not path.endswith(".png"):
        data = data.replace(b"\r\n", b"\n")
    assert hashlib.sha256(data).hexdigest() == expected, ("Upstream resource changed", path)

known_duplicates = manifest.get("duplicate_keys", {})
for file in root.rglob("*.json"):
    if ".git" in file.parts:
        continue
    duplicates = collections.Counter()

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                duplicates[key] += 1
            result[key] = value
        return result

    path = file.relative_to(root).as_posix()
    json.loads(file.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    assert dict(duplicates) == known_duplicates.get(path, {}), ("Unexpected duplicate JSON keys", path, duplicates)

text_extensions = {".lua", ".json", ".md", ".txt", ".ps1", ".cmd"}
for file in root.rglob("*"):
    if not file.is_file() or ".git" in file.parts:
        continue
    if file.suffix not in text_extensions and file.name not in {".gitignore", ".gitattributes"}:
        continue
    text = file.read_text(encoding="utf-8-sig")
    assert not re.search(r"^(<<<<<<<|=======|>>>>>>>)", text, re.M), file
    assert "\ufffd" not in text, file

for settings in ("Config/Settings.json", "Config/JSON/Settings.json"):
    assert not (root / settings).exists(), "Do not ship personal language/settings files"
print("JSON uniqueness (fixed upstream duplicate recorded), merge markers, encoding and",
      len(manifest["files"]), "upstream resources: pass.")
