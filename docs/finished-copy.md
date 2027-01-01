# Checking the post the reader will see

`qg destination` accepts an offline report from the consumer's counter. Give the
counter the **final file** after links, tags, line breaks and edits. It owns URL
tokenization (including bare domains), weighting, normalization and role mapping.
Supply the exact UTF-8 bytes to both sides. A digest covers even a BOM or a change
from CRLF to LF. This check is independent of `qg length` and the prompt budget.

Save this as `brief.json`.

```json
{"policy":"demo","version":"1","limit":40,"required_links":{"store":"https://shop.example/g"}}
```

This small consumer counts code points, treats every whitespace-delimited token
beginning with https:// as seven units and recognizes one known store link.
It is an invented test policy. Run it in an empty scratch directory.

```python
from pathlib import Path
import hashlib, json, re
raw = "Новый рейс ⚓\nhttps://shop.example/g #рейс".encode()
Path("post.md").write_bytes(raw)
text = raw.decode()
url = "https://shop.example/g"
report = dict(policy="demo", version="1", draft_sha256=hashlib.sha256(raw).hexdigest(),
              links={"store":url} if url in text.split() else {},
              measured=len(re.sub(r"(?<!\S)https://\S+", "x"*7, text)))
Path("count.json").write_text(json.dumps(report), encoding="utf-8")
```

```text
qg destination --draft post.md --brief brief.json --report count.json
```

`quillgrain.destination/v1` reports the policy, version, digest, measured units,
limit and missing roles for a current report. PASS requires a matching count at
or below the limit and every required URL observed under the assigned role.
FAIL means excessive length or a missing required link. Without a report, after
an edit or on a policy mismatch, PENDING discards the obsolete count. FAIL and
PENDING exit 1. Malformed input exits 2. A new variant may specify different
required roles. Extra tags or links are a matter for its brief. Trust the counter
for token boundaries and measurement. The engine checks reported links against
literal text and cannot authenticate the report or authorize publishing.
