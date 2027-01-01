import json
from pathlib import Path

for path in Path("out/puzzles").glob("*.json"):
    puzzle = json.loads(path.read_text(encoding="utf-8"))
    if not puzzle.get("agent_log"):
        continue
    print("\n==", puzzle["news_date"], path.name)
    for entry in puzzle["agent_log"]:
        if entry.get("tool") == "test_clue":
            r = entry["result"]
            print(" test", entry["word"], "| no news:", r["without_news"]["solved"],
                  "| with article:", r["with_article"]["solved"], "|", entry["clue"])
        else:
            print(" ", entry.get("action"), entry.get("rewrite", ""),
                  entry.get("drop", ""), "-", entry.get("reason"))