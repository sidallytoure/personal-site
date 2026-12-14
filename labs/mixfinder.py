"""Mix Finder (intent 06): harmonic and tempo matches on the Camelot wheel."""

import re
from fractions import Fraction

# Camelot numbers: minor keys are "A", major keys are "B".
_MAJOR = {"B": 1, "F#": 2, "Gb": 2, "Db": 3, "C#": 3, "Ab": 4, "G#": 4, "Eb": 5, "D#": 5, "Bb": 6, "A#": 6,
          "F": 7, "C": 8, "G": 9, "D": 10, "A": 11, "E": 12}
_MINOR = {"G#": 1, "Ab": 1, "D#": 2, "Eb": 2, "A#": 3, "Bb": 3, "F": 4, "C": 5, "G": 6, "D": 7, "A": 8, "E": 9,
          "B": 10, "F#": 11, "Gb": 11, "C#": 12, "Db": 12}
BPM_TOLERANCE = Fraction(6, 100)  # exact, so 6.000% is inside and float noise can't move the boundary


def to_camelot(key: str) -> str:
    """'8A', 'A minor', 'Am', 'F# major', 'Bbm', 'C' -> Camelot code. Raises ValueError."""
    k = (key or "").strip()
    m = re.fullmatch(r"(1[0-2]|[1-9])\s*([ABab])", k)
    if m:
        return f"{int(m.group(1))}{m.group(2).upper()}"
    # Case matters only for a one-letter mode: "m" is minor and "M" is major (some tools write C major as "CM").
    m = re.fullmatch(r"([A-Ga-g])\s*([#♯b♭]?)\s*(m|M|[Mm][Ii][Nn](?:[Oo][Rr])?|[Mm][Aa][Jj](?:[Oo][Rr])?)?", k)
    if not m:
        raise ValueError(f"can't read key {key!r}")
    note = m.group(1).upper() + m.group(2).replace("♯", "#").replace("♭", "b")
    mode = m.group(3) or "major"
    minor = mode == "m" or mode.lower().startswith("min")
    table = _MINOR if minor else _MAJOR
    if note not in table:
        raise ValueError(f"can't read key {key!r}")
    return f"{table[note]}{'A' if minor else 'B'}"


def key_relation(a: str, b: str) -> str | None:
    """How two Camelot keys mix, or None."""
    na, la = int(a[:-1]), a[-1]
    nb, lb = int(b[:-1]), b[-1]
    if a == b:
        return "same key"
    if la == lb and (na - nb) % 12 in (1, 11):
        return "one step on the wheel"
    if na == nb and la != lb:
        return "relative major/minor"
    return None


def tempo_relation(a: float, b: float) -> str | None:
    """`b` is the next track. A half-speed track mixes by playing it at double time, and the reverse."""
    fa, fb = Fraction(str(a)), Fraction(str(b))
    for factor, label in ((1, "tempo within 6%"), (2, "half tempo: mix at double time"), (Fraction(1, 2), "double tempo: mix at half time")):
        if abs(fb * factor - fa) <= fa * BPM_TOLERANCE:
            return label
    return None


def parse_tracks(rows: list[dict]) -> tuple[list[dict], list[str]]:
    tracks, problems, seen = [], [], set()
    for i, row in enumerate(rows or [], 1):
        if not isinstance(row, dict):
            problems.append(f"row {i}: needs a title, a BPM and a key")
            continue
        title = str(row.get("title") or "").strip() or f"track {i}"
        if title in seen:
            problems.append(f"{title}: a track with this title is already in the list (row {i} skipped)")
            continue
        try:
            bpm = float(str(row.get("bpm", "")).strip())
            if not 20 <= bpm <= 400:
                raise ValueError
        except ValueError:
            problems.append(f"{title}: BPM {row.get('bpm')!r} isn't a number between 20 and 400")
            continue
        try:
            camelot = to_camelot(str(row.get("key", "")))
        except ValueError as e:
            problems.append(f"{title}: {e}")
            continue
        seen.add(title)
        tracks.append({"title": title, "bpm": bpm, "key": camelot})
    return tracks, problems


_KEY_RANK = {"same key": 0, "one step on the wheel": 1, "relative major/minor": 2}


def matches(current: dict, tracks: list[dict]) -> list[dict]:
    """Tracks that mix after `current`, best first, each with its reasons."""
    out = []
    for t in tracks:
        if t is current or t["title"] == current["title"]:
            continue
        kr = key_relation(current["key"], t["key"])
        tr = tempo_relation(current["bpm"], t["bpm"])
        if kr and tr:
            factor = 2 if tr.startswith("half tempo") else 0.5 if tr.startswith("double tempo") else 1
            diff = abs(t["bpm"] * factor - current["bpm"])
            out.append({**t, "reasons": [f"{current['key']} → {t['key']}: {kr}", tr], "_rank": (_KEY_RANK[kr], diff)})
    out.sort(key=lambda m: (m["_rank"], m["title"]))
    return [{k: v for k, v in m.items() if k != "_rank"} for m in out]


def build_set(start_title: str, tracks: list[dict]) -> dict:
    """Greedy: from the start track, always take the best unused match. Stops when nothing mixes."""
    by_title = {t["title"]: t for t in tracks}
    if start_title not in by_title:
        return {"order": [], "unplaced": [t["title"] for t in tracks], "error": f"no track called {start_title!r}"}
    order = [by_title[start_title]]
    used = {start_title}
    while True:
        options = [m for m in matches(order[-1], tracks) if m["title"] not in used]
        if not options:
            break
        nxt = options[0]
        order.append(nxt)
        used.add(nxt["title"])
    return {"order": order, "unplaced": [t["title"] for t in tracks if t["title"] not in used]}


def run(rows: list[dict], current_title: str) -> dict:
    tracks, problems = parse_tracks(rows)
    current = next((t for t in tracks if t["title"] == current_title), None)
    if current is None:
        return {"ok": False, "error": f"pick a track from the list (no readable track called {current_title!r})", "problems": problems}
    return {"ok": True, "current": current, "matches": matches(current, tracks), "set": build_set(current_title, tracks),
            "problems": problems}
