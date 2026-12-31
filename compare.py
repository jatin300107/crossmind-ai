import hashlib, json
from pathlib import Path
from creator import make_puzzle
from fetch import fetch_day
from player import play_all

cfg = json.loads(Path("config.json").read_text(encoding="utf-8"))
base = json.loads(Path("out/config_v5.json").read_text(encoding="utf-8"))

def puzzle_for(settings, date):
    key = hashlib.sha256(json.dumps([settings, date]).encode()).hexdigest()[:12]
    path = Path("out") / "puzzles" / f"{key}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    puzzle = make_puzzle(cfg, settings, fetch_day(date), date, "compare")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(puzzle), encoding="utf-8")
    return puzzle

report = {}
for name, settings in (("without_tool", base),
                       ("with_tool", {**base, "use_test_clue": True})):
    solved = []
    for date in cfg["dates"]["test"]:
        puzzle = puzzle_for(settings, date)
        for run in range(3):
            solved += [p["words_solved"] for p in play_all(cfg, puzzle, fetch_day(date), run)]
    report[name] = {"on_target": sum(s in (5, 6) for s in solved),
                    "runs": len(solved), "solved": solved}
Path("out/compare.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
print(report)
