"""Choose a remaining question without exposing answer keys to the client."""


def recommend(topics, report, prerequisites, now):
    by_id = {n["id"]: n for n in topics if n["active"]}
    history = report["history"]
    states = report["progress"]
    threshold = report["effective"]["passes"]

    def offer(key, mode, message):
        if by_id.get(key, {}).get("available", {}).get(mode):
            return dict(topic=key, mode=mode, message=message)

    if any(not a["finished"] for a in history):
        return None
    for key in sorted(by_id, key=lambda k: states[k]["due"]):
        p = states[key]
        if p["due"] and p["due"] <= now:
            check = offer(
                key,
                "Check",
                "Your review is due. Try a new problem with at most one clue.",
            )
            if check:
                return check
    recent = history[-1] if history else None
    if recent and recent["topic"] in by_id:
        key = recent["topic"]
        p = states[key]
        if recent["result"] == "Conceptual gap":
            for edge in prerequisites:
                if (
                    edge["topic"] != key
                    or states[edge["requires"]]["passes"] >= threshold
                ):
                    continue
                task = offer(
                    edge["requires"],
                    "Practice",
                    "This earlier skill may explain your answer. Try it with a hint, then return to the original topic.",
                )
                if task:
                    return task
        if recent["result"] != "Correct":
            task = offer(
                key,
                "Practice",
                "Work through an example with optional hints before trying again.",
            )
            if task:
                return task
        if p["passes"] < threshold:
            task = offer(
                key,
                "Check",
                f"Check your understanding on a new problem. {p['passes']} of {threshold} passes so far.",
            )
            if task:
                return task
    for key in reversed(by_id):
        p = states[key]
        if p["problem"] and p["passes"] < threshold:
            task = offer(
                key, "Check", "Return to the original topic and try a fresh question."
            )
            if task:
                return task
    for key in reversed(by_id):
        if not states[key]["due"]:
            task = offer(
                key,
                "Evaluation",
                "Begin with a timed question to find your starting point.",
            )
            if task:
                return task
    for key in reversed(by_id):
        if not states[key]["due"]:
            task = offer(
                key, "Practice", "Explore a worked example with adjustable hints."
            ) or offer(key, "Check", "Try a fresh problem.")
            if task:
                return task
    return None
