"""Question generator for Challenge Mode (random + static bank)."""
import random

from .. import expression as ex
from .. import gates

LEVELS = ["Easy", "Medium", "Hard", "Mixed"]
POINTS = {"Easy": 10, "Medium": 20, "Hard": 30}
BINARY_GATES = [g for g in gates.GATE_ORDER if g != "NOT"]


class Question:
    def __init__(self, level, text, options, answer, explanation, kind=None, diagram=None):
        self.level, self.text, self.options = level, text, options
        self.answer, self.explanation = answer, explanation
        self.kind = kind
        self.diagram = diagram      # optional gate name to draw

    @property
    def points(self):
        return POINTS[self.level]


def _shuffle(correct, wrong):
    opts = [correct] + [w for w in wrong if w != correct]
    random.shuffle(opts)
    return opts, opts.index(correct)


# ------------------------------------------------------------------- easy
def q_gate_output():
    g = random.choice(gates.GATE_ORDER)
    if g == "NOT":
        a = random.randint(0, 1)
        out = gates.evaluate(g, a)
        return Question("Easy", "A NOT gate receives A = %d.\nWhat is its output?" % a, ["0", "1"], out,
                        "NOT inverts its input: NOT %d = %d." % (a, out), "gate", diagram="NOT")
    a, b = random.randint(0, 1), random.randint(0, 1)
    out = gates.evaluate(g, a, b)
    return Question("Easy", "What is the output of a %s gate when A = %d and B = %d?" % (g, a, b), ["0", "1"], out,
                    "%s: %s\nWith A = %d and B = %d the output is %d." % (g, gates.GATES[g]["short"], a, b, out),
                    "gate", diagram=g)


def q_describe_gate():
    g = random.choice(gates.GATE_ORDER)
    others = [x for x in gates.GATE_ORDER if x != g]
    opts, ans = _shuffle(g, random.sample(others, 3))
    return Question("Easy", "Which gate matches this description?\n\n“%s”" % gates.GATES[g]["short"], opts, ans,
                    "It is the %s gate. %s" % (g, gates.GATES[g]["desc"]), "describe")


# ----------------------------------------------------------------- medium
def q_identify_table():
    g = random.choice(BINARY_GATES)
    col = [gates.evaluate(g, a, b) for a in (0, 1) for b in (0, 1)]
    text = ("A 2-input gate has this truth table:\n\n   A B | Y\n   0 0 | %d\n   0 1 | %d\n   1 0 | %d\n   1 1 | %d\n\n"
            "Which gate is it?" % tuple(col))
    others = [x for x in BINARY_GATES if x != g]
    opts, ans = _shuffle(g, random.sample(others, 3))
    return Question("Medium", text, opts, ans, "The output column %s belongs to %s. %s" % (
        "".join(map(str, col)), g, gates.GATES[g]["short"]), "table")


def q_rows():
    n = random.choice([2, 3, 4, 5])
    correct = str(2 ** n)
    wrong = sorted({str(2 ** n // 2), str(2 * n), str(2 ** n + 2), str(n * n), str(2 ** (n + 1))} - {correct})
    random.shuffle(wrong)
    opts, ans = _shuffle(correct, wrong[:3])
    return Question("Medium", "How many rows does a truth table have for a circuit with %d inputs?" % n, opts, ans,
                    "Each input can be 0 or 1, so there are 2^%d = %s combinations." % (n, correct), "rows")


def random_expr(vs, depth, ops=("AND", "OR", "XOR", "NAND", "NOR", "XNOR"), p_not=0.25):
    if depth == 0 or random.random() < 0.12:
        v = ("VAR", random.choice(vs))
        return ("NOT", v) if random.random() < p_not else v
    return (random.choice(ops), random_expr(vs, depth - 1, ops, p_not), random_expr(vs, depth - 1, ops, p_not))


def _eval_question(level, depth, nvars, ops, p_not):
    vs = ["A", "B", "C", "D"][:nvars]
    for _ in range(100):
        ast = random_expr(vs, depth, ops, p_not)
        used = ex.variables(ast)
        if len(used) >= min(nvars, 2) and ast[0] != "VAR":
            break
    env = {v: random.randint(0, 1) for v in used}
    result = ex.eval_ast(ast, env)
    vals = ", ".join("%s = %d" % (k, env[k]) for k in used)
    text = "Evaluate  Y = %s\n\nwhen %s" % (ex.to_string(ast), vals)
    expl = "\n".join(ex.trace_eval(ast, env)) + "\n\nTherefore Y = %d." % result
    return Question(level, text, ["0", "1"], result, expl, "eval")


def q_two_gate():
    return _eval_question("Medium", 2, 3, ("AND", "OR", "XOR", "NAND", "NOR"), 0.0)


# ------------------------------------------------------------------- hard
def q_eval_hard():
    return _eval_question("Hard", 3, 3, ("AND", "OR", "XOR", "NAND", "NOR", "XNOR"), 0.3)


def _random_function_expr(nvars=3):
    vs = ["A", "B", "C", "D"][:nvars]
    for _ in range(200):
        ast = random_expr(vs, 3)
        used = ex.variables(ast)
        if len(used) != nvars:
            continue
        _, rows = ex.truth_table(ast, vs)
        ones = sum(y for _, y in rows)
        if 2 <= ones <= 2 ** nvars - 2:
            return ast, vs, rows
    ast = ("OR", ("AND", ("VAR", "A"), ("VAR", "B")), ("VAR", "C"))
    return ast, vs, ex.truth_table(ast, vs)[1]


def q_simplify():
    ast, vs, rows = _random_function_expr(3)
    mins = ex.minterms_of(rows)
    correct = "Y = " + ex.minimize(vs, mins)
    wrong = set()
    tries = 0
    while len(wrong) < 3 and tries < 80:
        tries += 1
        flip = random.randrange(len(rows))
        new = set(mins) ^ {flip}
        if new and len(new) != 2 ** len(vs):
            cand = "Y = " + ex.minimize(vs, sorted(new))
            if cand != correct:
                wrong.add(cand)
    while len(wrong) < 3:
        wrong.add("Y = " + "".join(random.sample(vs, 2)) + "'")
    opts, ans = _shuffle(correct, list(wrong))
    text = "Which expression is the simplest equivalent form of\n\nY = %s ?" % ex.to_string(ast)
    expl = ("Truth table has 1s at minterms %s.\nGrouping adjacent minterms (Quine–McCluskey / Karnaugh map) gives:\n%s"
            % (", ".join(map(str, mins)), correct))
    return Question("Hard", text, opts, ans, expl, "simplify")


def q_count_ones():
    ast, vs, rows = _random_function_expr(3)
    ones = sum(y for _, y in rows)
    pool = [str(i) for i in range(0, 9) if i != ones]
    random.shuffle(pool)
    opts, ans = _shuffle(str(ones), pool[:3])
    mins = ex.minterms_of(rows)
    text = "For Y = %s\nhow many of the 8 input combinations make Y = 1?" % ex.to_string(ast)
    expl = "Evaluating all 8 rows gives Y = 1 for minterms %s, i.e. %d rows." % (", ".join(map(str, mins)), ones)
    return Question("Hard", text, opts, ans, expl, "count")


# ------------------------------------------------------------- static bank
BANK = [
    ("Easy", "Which gate is called the “inverter”?", ["AND", "NOT", "XOR", "NOR"], 1,
     "The NOT gate has one input and produces its complement."),
    ("Easy", "In digital logic, what do the values 0 and 1 usually represent?",
     ["Low and high voltage", "Positive and negative numbers", "Speed and power", "Input and output"], 0,
     "Logic 0 is a low voltage level (≈ 0 V) and logic 1 a high level (e.g. 3.3 V or 5 V)."),
    ("Easy", "Which gate outputs 1 only when both inputs are 1?", ["OR", "XOR", "AND", "NOR"], 2,
     "AND multiplies its inputs, so it is 1 only for A = B = 1."),
    ("Medium", "Which gate can be used alone to build ANY other logic gate?",
     ["AND", "OR", "NAND", "XOR"], 2, "NAND (and NOR) are universal gates. NOT A = NAND(A, A), and AND/OR follow from it."),
    ("Medium", "What is the decimal value of the binary number 1011?", ["9", "10", "11", "13"], 2,
     "1011 = 8 + 0 + 2 + 1 = 11."),
    ("Medium", "Which gate gives the SUM bit of a half adder?", ["AND", "XOR", "NOR", "NAND"], 1,
     "SUM = A ⊕ B. The carry bit is A · B."),
    ("Medium", "According to De Morgan's law, (A · B)' equals:", ["A' · B'", "A' + B'", "A + B", "A ⊕ B"], 1,
     "De Morgan: the complement of an AND is the OR of the complements."),
    ("Hard", "How many NAND gates are needed to build a 2-input XOR gate (minimum)?", ["2", "3", "4", "5"], 2,
     "XOR = NAND(NAND(A, N), NAND(B, N)) with N = NAND(A, B), which uses 4 NAND gates."),
    ("Hard", "A full adder has inputs A = 1, B = 1, Cin = 1. What are SUM and COUT?",
     ["SUM = 0, COUT = 1", "SUM = 1, COUT = 1", "SUM = 1, COUT = 0", "SUM = 0, COUT = 0"], 1,
     "1 + 1 + 1 = 3 = binary 11, so SUM = 1 and COUT = 1."),
    ("Hard", "Which Boolean law states A + A·B = A?", ["Distributive law", "Absorption law", "Idempotent law", "Complement law"], 1,
     "The absorption law removes the redundant term A·B."),
    ("Hard", "How many different 2-input Boolean functions exist?", ["4", "8", "16", "32"], 2,
     "A 2-input truth table has 4 rows, each can be 0 or 1: 2^4 = 16 functions."),
]


def q_static(level):
    pool = [b for b in BANK if b[0] == level]
    lvl, text, opts, ans, expl = random.choice(pool)
    # shuffle options but keep track of the right one
    correct = opts[ans]
    o2 = opts[:]
    random.shuffle(o2)
    return Question(lvl, text, o2, o2.index(correct), expl, "bank")


GENERATORS = {
    "Easy": [q_gate_output, q_gate_output, q_describe_gate, lambda: q_static("Easy")],
    "Medium": [q_identify_table, q_rows, q_two_gate, q_two_gate, lambda: q_static("Medium")],
    "Hard": [q_eval_hard, q_simplify, q_count_ones, q_eval_hard, lambda: q_static("Hard")],
}


def make_round(level, n=10):
    """Return n questions, avoiding exact duplicates."""
    questions, seen = [], set()
    guard = 0
    while len(questions) < n and guard < 400:
        guard += 1
        lvl = random.choice(["Easy", "Medium", "Hard"]) if level == "Mixed" else level
        q = random.choice(GENERATORS[lvl])()
        if q.text in seen:
            continue
        seen.add(q.text)
        questions.append(q)
    return questions