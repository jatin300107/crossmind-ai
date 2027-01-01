import hashlib, json
from pathlib import Path
from check_puzzle import check
from creator import make_puzzle
from fetch import fetch_day
from learn import learn
from player import play, play_all
from log import get_logger

logger = get_logger(__name__)

cfg = json.loads(Path("config.json").read_text(encoding="utf-8"))
OUT = Path("out")
(OUT / "puzzles").mkdir(parents=True, exist_ok=True)

def save(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2), encoding="utf-8")

def puzzle_for(settings, date, puzzle_id="train"):
    key = hashlib.sha256(json.dumps([settings, date]).encode()).hexdigest()[:12]
    path = OUT / "puzzles" / f"{key}.json"
    if path.exists():
        puzzle = json.loads(path.read_text(encoding="utf-8"))
    else:
        puzzle = make_puzzle(cfg, settings, fetch_day(date), date, puzzle_id)
        path.write_text(json.dumps(puzzle), encoding="utf-8")
    puzzle["puzzle_id"] = puzzle_id
    return puzzle

def score(settings, dates, runs):
    hits = []
    for date in dates:
        puzzle = puzzle_for(settings, date)
        for run in range(runs):
            plays = play_all(cfg, puzzle, fetch_day(date), run)
            hits += [p["words_solved"] in (5, 6) for p in plays]
    return sum(hits) / len(hits)

versions, log = [cfg["creator"]], []
for i, date in enumerate(cfg["dates"]["train"], 1):
    puzzle = puzzle_for(versions[-1], date, f"round-{i}")
    puzzle["plays"] = play_all(cfg, puzzle, fetch_day(date))
    new, change = learn(cfg, versions[-1], puzzle, log)
    versions.append(new)
    log.append({"round": i, "date": date,
                "solved": {p["persona"]: p["words_solved"] for p in puzzle["plays"]}, **change})
    save("improvement_log.json", log)
    save(f"config_v{i}.json", new)
    logger.info("round done: %s", log[-1])

# pick on the validation day; ties go to the later version
val = [score(v, [cfg["dates"]["validation"]], 2) for v in versions]
best = max(range(len(versions)), key=lambda i: (val[i], i))
final = versions[best]

baseline = []
for i, date in enumerate(cfg["dates"]["test"], 1):
    puzzle = puzzle_for(final, date, f"final-{i}")
    puzzle["plays"] = play_all(cfg, puzzle, fetch_day(date))
    errors = check(puzzle)
    if errors:
        raise RuntimeError(errors)
    save(f"final-{i}.json", puzzle)
    blind = play(cfg, puzzle, [], "current_affairs_fan", blind=True)
    baseline.append(blind["words_solved"])

report = {"validation_scores": val, "chosen_version": best,
          "test_first": score(versions[0], cfg["dates"]["test"], 3),
          "test_final": score(final, cfg["dates"]["test"], 3),
          "no_news_solved": baseline}
save("evaluation.json", report)
logger.info("evaluation: %s", report)