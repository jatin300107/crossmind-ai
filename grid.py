import random

SIZE = 9
TARGET = 8
ACROSS, DOWN = (0, 1), (1, 0)
import time

start = time.perf_counter()
def fits(cells, word, r, c, d):
    """Return the number of crossings, or None if the placement is illegal."""
    dr, dc = d
    n = len(word)
    end_r, end_c = r + dr * (n - 1), c + dc * (n - 1)
    if r < 0 or c < 0 or end_r >= SIZE or end_c >= SIZE:
        return None
    # the cells just before and after the word must be empty
    if (r - dr, c - dc) in cells or (r + dr * n, c + dc * n) in cells:
        return None
    crosses = 0
    for i, ch in enumerate(word):
        rr, cc = r + dr * i, c + dc * i
        if (rr, cc) in cells:
            letter, dirs = cells[(rr, cc)]
            if letter != ch or d in dirs:
                return None
            crosses += 1
        # a new letter must not touch anything sideways
        elif (rr + dc, cc + dr) in cells or (rr - dc, cc - dr) in cells:
            return None
    if cells and not 0 < crosses < n:
        return None
    return crosses

def place(cells, word, r, c, d):
    for i, ch in enumerate(word):
        pos = (r + d[0] * i, c + d[1] * i)
        cells.setdefault(pos, (ch, set()))[1].add(d)

def remove(cells, word, r, c, d):
    for i in range(len(word)):
        pos = (r + d[0] * i, c + d[1] * i)
        cells[pos][1].discard(d)
        if not cells[pos][1]:
            del cells[pos]

def options(cells, words, used):
    found = set()
    for (r, c), (letter, dirs) in cells.items():
        if len(dirs) == 2:
            continue
        d = DOWN if ACROSS in dirs else ACROSS
        for word in words:
            if word in used:
                continue
            for i, ch in enumerate(word):
                if ch != letter:
                    continue
                sr, sc = r - d[0] * i, c - d[1] * i
                crosses = fits(cells, word, sr, sc, d)
                if crosses is not None:
                    found.add((crosses, word, sr, sc, d))
    found = sorted(found)
    random.shuffle(found)
    found.sort(key=lambda x: -x[0])  # most crossings first
    return found

def search(cells, words, placed, budget):
    if len(placed) == TARGET:
        return True
    budget[0] -= 1
    if budget[0] < 0:
        return False
    used = {p[0] for p in placed}
    for _, word, r, c, d in options(cells, words, used):
        place(cells, word, r, c, d)
        placed.append((word, r, c, d))
        if search(cells, words, placed, budget):
            return True
        placed.pop()
        remove(cells, word, r, c, d)
    return False

def build(words, attempts=200, seed=0):
    random.seed(seed)
    words = sorted({w.upper() for w in words if w.isalpha() and 3 <= len(w) <= SIZE})
    for _ in range(attempts):
        first = random.choice(words)
        r, c = SIZE // 2, (SIZE - len(first)) // 2
        cells, placed = {}, [(first, r, c, ACROSS)]
        place(cells, first, r, c, ACROSS)
        if search(cells, words, placed, [2000]):
            return cells, placed
    return None

if __name__ == "__main__":
    words = """
war aid law ban tax oil
GDP CEO MP vote poll
deal pact bill case court
news data leak hack cyber
fire flood storm quake rain
heat snow wind crash death
fraud probe trial arrest jail
fund loan debt rate hike
cost price trade stock share
bank cash bond asset profit
loss wage jobs labor union
firm brand sales launch
merger deal rival giant
vote party power state
mayor judge court senate
minister leader reform rights
peace talks envoy summit
border army navy troop
drone missile rocket space
earth mars lunar orbit
goal team match score
win loss draw race
cricket match coach squad
bat ball runs pitch
medal prize event final
league club player
film star actor drama
song album music band
singer award stage show
movie cast scene
trend viral post tweet
app tech AI chip code
cloud robot model agent
smart phone web site
data fraud scam
green solar power waste
carbon clean fuel plant
earth ocean river coast
health virus fever drug
vaccine nurse care ward
study test lab brain
book art game chess
school child youth exam
storm surge flood risk
""".split()

    success = 0
    failed = 0

    for seed in range(51):
        start = time.perf_counter()

        result = build(words, attempts=20, seed=seed)

        elapsed = time.perf_counter() - start
        if result is None:
            print("No grid found")
        else:
            cells, placed = result
            for r in range(SIZE):
                print("".join(cells[(r, c)][0] if (r, c) in cells else "#" for c in range(SIZE)))
            starts = sorted({(r, c) for _, r, c, _ in placed})
            for word, r, c, d in placed:
                number = starts.index((r, c)) + 1
                label = f"{number}{'A' if d == ACROSS else 'D'}"
                print(label, word, "row", r + 1, "col", c + 1)
        if result:
            success += 1
            print(f"Seed {seed}: SUCCESS | {elapsed:.3f}s", flush=True)
        else:
            failed += 1
            print(f"Seed {seed}: FAILED  | {elapsed:.3f}s", flush=True)

    print("\nFINAL RESULTS")
    print("Successful:", success)
    print("Failed:", failed)
    print("Success rate:", round(success / 51 * 100, 2), "%")