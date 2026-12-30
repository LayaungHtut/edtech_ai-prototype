from app.learning import *


def event(day, result="Correct", level=0, mode="Check"):
    return dict(
        started=day * DAY, finished=day * DAY, result=result, level=level, mode=mode
    )


def test_retention():
    rows = [event(1, "Conceptual gap"), event(2, level=3, mode="Practice")]
    assert progress(rows, defaults)["due"] == 3 * DAY
    rows.extend([event(3), event(4), event(5)])
    assert progress(rows, defaults)["problem"]
    assert progress(rows + [event(11)], defaults)["status"] == "Mastered"
    assert (
        progress(rows + [event(11), event(12, "Time pressure")], defaults)["status"]
        == "Mastered"
    )
    assert progress(rows + [event(11, "Minor mistake")], defaults)["passes"] == 0


def test_cycles():
    assert cycle({1: [2], 2: [3]}, 3, 1)
    assert not cycle({1: [2]}, 2, 3)
