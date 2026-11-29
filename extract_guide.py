"""Creates every project file from REPAIRX_Day1_Guide.md (section 5).
Run from the repairx folder:  python extract_guide.py
Existing files are skipped unless you add --force."""
import os
import re
import sys

guide = next((a for a in sys.argv[1:] if not a.startswith("--")), "REPAIRX_Day1_Guide.md")
force = "--force" in sys.argv

text = open(guide, encoding="utf-8").read()
text = text[text.index("## 5. All the code"):]
pattern = re.compile(r"### `([^`]+)`\n\n(`{3,4})[a-z]*\n(.*?)\n\2\n", re.S)

created = skipped = 0
for m in pattern.finditer(text):
    rel, _, body = m.groups()
    folder = os.path.dirname(rel)
    if folder:
        os.makedirs(folder, exist_ok=True)
    if os.path.exists(rel) and not force:
        print("skip (exists):", rel)
        skipped += 1
        continue
    with open(rel, "w", encoding="utf-8", newline="\n") as f:
        f.write(body + "\n")
    print("created:", rel)
    created += 1

print(f"\nDone. {created} created, {skipped} skipped. Expected 32 files in total.")