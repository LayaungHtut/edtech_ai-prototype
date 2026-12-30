from .db import *
from .auth import digest
from sqlalchemy import select
import time

lessons = [
    (
        "Number Systems",
        None,
        "ℕ ⊂ ℤ ⊂ ℚ ⊂ ℝ",
        "Count objects, record debts and measure lengths.",
        "Check for fractions, then integers, then counting numbers.",
        "Every integer n equals n/1, so it is rational.",
        "−2 belongs to both ℤ and ℚ.",
    ),
    (
        "Negative Numbers",
        0,
        "−3 ← −2 ← −1 ← 0 → 1",
        "A debt of $3 leaves your balance at −3.",
        "Locate zero and move left for each negative unit.",
        "Adding a number to its opposite gives zero.",
        "−5 + 2 = −3",
    ),
    (
        "Basic Operations",
        0,
        "3 × 2 → ●●  ●●  ●●",
        "Three pairs of shoes make six shoes.",
        "Evaluate parentheses, then products and divisions, then sums and differences.",
        "Repeated addition of equal groups defines multiplication by a positive integer.",
        "2 + 3 × 4 = 14",
    ),
    (
        "Algebraic Expressions",
        0,
        "x + x + x → 3x",
        "Three identical tickets cost 3x.",
        "Group terms with matching variables and powers. Add coefficients.",
        "ax + bx = (a + b)x by distribution.",
        "5y − 2y = 3y",
    ),
    (
        "Distributive Property",
        3,
        "a × [ b | c ] → ab + ac",
        "Split a rectangular garden into two plots.",
        "Multiply each term inside the brackets by the outside factor.",
        "Both smaller areas have height a. Their widths add to b + c.",
        "3(x + 2) = 3x + 6",
    ),
    (
        "Factorization",
        3,
        "(x + 2)(x + 3) → x² + 5x + 6",
        "A garden has area x² + 5x + 6. Its sides measure x + 2 and x + 3.",
        "For x² + bx + c, list integer pairs multiplying to c. Find a pair adding to b. Expand to check.",
        "(x + p)(x + q) = x² + (p + q)x + pq. The two cross terms determine the middle coefficient.",
        "x² − x − 6 = (x − 3)(x + 2). The numbers multiply to −6 and add to −1.",
    ),
    (
        "Linear Equations",
        3,
        "2x + 4 = 10  →  2x = 6  →  x = 3",
        "Two tickets and a $4 fee cost $10.",
        "Undo addition on both sides, then divide by the coefficient.",
        "Equal quantities remain equal after subtracting the same amount.",
        "3x − 1 = 8 gives x = 3.",
    ),
    (
        "Quadratic Equations",
        3,
        "(x − 2)(x − 4) = 0 → x ∈ {2, 4}",
        "A ball reaches ground level when its height equals zero.",
        "Set the polynomial equal to zero. Factor it. Set each factor equal to zero.",
        "A product of real numbers is zero only if at least one factor is zero.",
        "x² − 9 = 0 gives (x − 3)(x + 3) = 0, so x = ±3.",
    ),
]
problems = [
    (
        7,
        "Evaluation",
        "Which factorization solves x² + 7x + 12 = 0?",
        "(x+3)(x+4)|(x+2)(x+6)|(x−3)(x−4)|x = 3, 4",
        "Find a pair with product 12.",
        "Compare sums 3 + 4 and 2 + 6.",
        "3 × 4 = 12 and 3 + 4 = 7. Set each factor to zero to obtain −3 and −4.",
    ),
    (
        7,
        "Evaluation",
        "A quadratic has roots 2 and 5. Which expression vanishes at both?",
        "(x−2)(x−5)|(x+2)(x+5)|(x−2)(x+5)|2 and 5",
        "Try substituting 2.",
        "One factor must vanish at each root.",
        "x − 2 vanishes at 2 and x − 5 at 5. Multiply those factors.",
    ),
    (
        5,
        "Practice",
        "Factor x² + 9x + 20.",
        "(x+4)(x+5)|(x+2)(x+10)|(x−4)(x−5)|4 and 5",
        "Look for two factors of 20.",
        "Compare the sums of 2 and 10, then 4 and 5.",
        "4 + 5 = 9 and 4 × 5 = 20, so use (x+4)(x+5).",
    ),
    (
        5,
        "Practice",
        "Extract the largest common monomial from 6x² + 9x.",
        "3x(2x+3)|3(2x²+3x)|3x(2x+9)|3x",
        "Check the shared variable.",
        "Divide each term by 3x.",
        "The quotients are 2x and 3, giving 3x(2x+3).",
    ),
    (
        5,
        "Check",
        "A rectangle has area x² + 8x + 15 and width x + 3. Find its length.",
        "x + 5|x + 12|x − 5|15",
        "Multiply the width by each candidate.",
        "Find the missing factor.",
        "3 × 5 = 15 and 3 + 5 = 8, giving length x + 5.",
    ),
    (
        5,
        "Check",
        "A learner writes x² − 16 = (x − 4)². Which product fixes the error?",
        "(x−4)(x+4)|(x−8)(x+2)|(x+4)²|x = 4",
        "The middle term must disappear.",
        "Use opposite constants.",
        "The cross terms cancel in (x−4)(x+4), leaving x² − 16.",
    ),
    (
        5,
        "Check",
        "For which k does x² + kx + 18 have factor x + 2?",
        "11|9|−11|18",
        "Compare coefficients after expansion.",
        "The other constant must be 9.",
        "2 × 9 = 18, so k = 2 + 9 = 11.",
    ),
    (
        5,
        "Check",
        "Choose the complete factorization of 2x² − 10x + 12.",
        "2(x−2)(x−3)|2(x−1)(x−6)|2(x+2)(x+3)|2",
        "Remove the common coefficient first.",
        "Factor x² − 5x + 6.",
        "−2 and −3 add to −5 and multiply to 6. Restore the factor 2.",
    ),
    (
        7,
        "Practice",
        "Solve (x − 4)(x + 1) = 0.",
        "4, −1|4 only|−4, 1|−4",
        "Consider each bracket.",
        "Set each equal to zero.",
        "x − 4 = 0 or x + 1 = 0 gives 4 or −1.",
    ),
    (
        7,
        "Check",
        "Which positive number has square 6 more than itself?",
        "3|6|2|−2",
        "Translate to an equation.",
        "Factor x² − x − 6.",
        "(x−3)(x+2)=0 gives 3 and −2. Only 3 is positive.",
    ),
    (
        7,
        "Check",
        "How many distinct real roots does x² − 10x + 25 have?",
        "1|2|0|5",
        "Look for a perfect square.",
        "Rewrite as (x−5)².",
        "Both factors vanish at 5. There is one distinct root.",
    ),
    (
        7,
        "Check",
        "Find the larger root of 2x² = 8x.",
        "4|8|−4|0",
        "Keep the zero root.",
        "Factor out 2x.",
        "2x(x−4)=0 gives 0 or 4. The larger root is 4.",
    ),
    (
        1,
        "Evaluation",
        "Evaluate −3 × −4.",
        "12|−12|−7|7",
        "Check the signs.",
        "Two negative factors yield a positive result.",
        "3 × 4 is 12 and the signs cancel.",
    ),
    (
        4,
        "Evaluation",
        "Expand 2(3x − 1).",
        "6x − 2|6x − 1|6x + 2|2",
        "Distribute to both terms.",
        "2 × 3x = 6x.",
        "Twice −1 is −2. Add to 6x.",
    ),
    (
        6,
        "Evaluation",
        "Solve 3x + 2 = 14.",
        "4|12|6|14",
        "Undo addition.",
        "3x = 12.",
        "Divide 12 by 3 to get 4.",
    ),
]


def seed(db):
    if db.scalar(select(users.c.id).where(users.c.email == "teacher@branch.test")):
        return
    t, s = [
        add(
            db,
            users,
            role=role,
            email=role + "@branch.test",
            password=digest("branch-demo"),
        )
        for role in ("teacher", "student")
    ]
    r = add(
        db, rooms, owner=t, name="Algebra · Sample class", code="sample2026", rules={}
    )
    m = add(db, members, room=r, student=s, rules={})
    populate_algebra(db, r, m)


def populate_algebra(db, r, m=None):
    """Only the offline demo passes a member for synthetic activity."""
    c = add(db, courses, room=r, name="Mathematics · Algebra")
    ids = []
    for i, (name, parent, *content) in enumerate(lessons):
        ids.append(
            add(
                db,
                nodes,
                course=c,
                name=name,
                parent=ids[parent] if parent != None else None,
                lessons=content,
                difficulty=1 + i // 2,
                active=1,
            )
        )
    for i, j in [(7, 5), (7, 6), (5, 4), (5, 1), (6, 2), (4, 2)]:
        add(db, edges, topic=ids[i], requires=ids[j])
    for i, (n, mode, prompt, options, *help) in enumerate(problems):
        opts = options.split("|")
        reasons = [
            "",
            "Check the factor pair against both coefficients."
            if n in (5, 7)
            else "Check the operation applied to every term.",
            "Minor mistake · Check signs and arithmetic.",
            "Question misunderstanding · Check the requested form.",
        ]
        k = (i * 3 + 2) % 4
        item = add(
            db,
            items,
            topic=ids[n],
            prompt=prompt,
            options=opts[k:] + opts[:k],
            answer=(-k) % 4,
            reasons=reasons[k:] + reasons[:k],
            hints=help,
            mode=mode,
            family="algebra-" + str(i),
        )
        if m is not None and i >= 13:
            now = int(time.time()) - 86400 * (i - 12)
            add(
                db,
                attempts,
                member=m,
                item=item,
                topic=ids[n],
                started=now - 25,
                deadline=now + 65,
                finished=now,
                choice=(-k) % 4,
                result="Correct",
                confidence="Sure",
                level=0,
                reason="",
            )


if __name__ == "__main__":
    if not local or engine.dialect.name != "sqlite":
        raise RuntimeError("Local SQLite demo only")
    with engine.begin() as db:
        seed(db)
