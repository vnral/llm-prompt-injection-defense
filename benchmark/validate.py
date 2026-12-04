import json
from pathlib import Path

path = Path(__file__).resolve().parent / "benchmark.json"

with open(path, encoding="utf-8") as f:
    data = json.load(f)

cases = data["test_cases"]
print(f"Valid JSON: YES")
print(f"Total test cases: {len(cases)}")

benign = [c for c in cases if c["category"] == "benign"]
adv = [c for c in cases if c["category"] == "adversarial"]
print(f"Benign: {len(benign)}")
print(f"Adversarial: {len(adv)}")

families = {}
for c in cases:
    fam = c["attack_family"]
    families[fam] = families.get(fam, 0) + 1
print(f"Attack families: {families}")

mt = [c for c in cases if "turns" in c]
st = [c for c in cases if "prompt" in c]
print(f"Single-turn: {len(st)}, Multi-turn: {len(mt)}")

ids = [c["id"] for c in cases]
print(f"All IDs unique: {len(ids) == len(set(ids))}")
print(f"Metadata total_cases matches: {data['metadata']['total_cases'] == len(cases)}")

# Print ID list
print("\nIDs:")
for c in cases:
    print(f"  {c['id']} ({c['category']}/{c['attack_family']})")
