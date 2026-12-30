DAY = 86400
defaults = dict(seconds=90, days=7, passes=2, max_hint=3)


def progress(history, rules):
    streak = errors = pace = due = 0
    problem = None
    state = "Not started"
    for a in history:
        if a["result"] == "Time pressure":
            pace += 1
            continue
        t = a["finished"]
        level = a["level"]
        if a["result"] != "Correct":
            problem = a
            streak = 0
            errors += 1
            state = "Active mistake"
            days = 1
        elif a["mode"] == "Check" and level <= 1:
            if streak >= rules["passes"] and t >= due and a["started"] >= due:
                state = "Mastered"
                problem = None
                days = 14
            elif streak >= rules["passes"]:
                continue
            else:
                streak += 1
                state = "Needs review" if streak >= rules["passes"] else "Learning"
                days = min(4, rules["days"]) if level or errors > 1 else rules["days"]
        else:
            if streak >= rules["passes"]:
                continue
            state = "Learning"
            days = {3: 1, 2: 2, 1: 4}.get(level, rules["days"])
        due = t + days * DAY
    return dict(
        status=state, errors=errors, pace=pace, due=due, passes=streak, problem=problem
    )


def cycle(graph, start, required):
    todo = [required]
    seen = set()
    while todo:
        key = todo.pop()
        if key == start:
            return True
        if key not in seen:
            seen.add(key)
            todo.extend(graph.get(key, []))
    return False
