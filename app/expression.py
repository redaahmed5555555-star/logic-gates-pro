"""Boolean expression engine: parser, evaluator, truth tables and simplification."""
import itertools

MAX_VARS = 8


class ExprError(Exception):
    pass


KEYWORDS = {"AND", "OR", "NOT", "XOR", "NAND", "NOR", "XNOR"}
SYMS = {"&": "AND", "*": "AND", "·": "AND", "∧": "AND", ".": "AND",
        "|": "OR", "+": "OR", "∨": "OR",
        "^": "XOR", "⊕": "XOR",
        "!": "NOT", "~": "NOT", "¬": "NOT"}

OPS = {
    "AND": lambda a, b: a & b,
    "OR": lambda a, b: a | b,
    "XOR": lambda a, b: a ^ b,
    "NAND": lambda a, b: 1 - (a & b),
    "NOR": lambda a, b: 1 - (a | b),
    "XNOR": lambda a, b: 1 - (a ^ b),
}


# ------------------------------------------------------------------ parsing
def tokenize(s):
    toks = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch.isspace():
            i += 1
        elif ch in "()":
            toks.append((ch, ch))
            i += 1
        elif ch == "'":
            toks.append(("POSTNOT", ch))
            i += 1
        elif ch in SYMS:
            toks.append((SYMS[ch], ch))
            i += 1
        elif ch in "01":
            toks.append(("CONST", int(ch)))
            i += 1
        elif ch.isalpha():
            j = i
            while j < len(s) and (s[j].isalnum() or s[j] == "_"):
                j += 1
            word = s[i:j]
            up = word.upper()
            if up in KEYWORDS:
                toks.append((up, word))
            elif word.isalpha() and len(word) > 1:
                # "AB" is read as A·B (implicit AND)
                for letter in up:
                    toks.append(("VAR", letter))
            else:
                toks.append(("VAR", up))
            i = j
        else:
            raise ExprError("Unexpected character '%s'" % ch)
    return toks


class _Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self):
        return self.t[self.i][0] if self.i < len(self.t) else None

    def take(self):
        tok = self.t[self.i]
        self.i += 1
        return tok

    def parse(self):
        if not self.t:
            raise ExprError("Expression is empty")
        node = self.or_expr()
        if self.i < len(self.t):
            raise ExprError("Unexpected '%s'" % str(self.t[self.i][1]))
        return node

    def or_expr(self):
        left = self.xor_expr()
        while self.peek() in ("OR", "NOR"):
            op = self.take()[0]
            left = (op, left, self.xor_expr())
        return left

    def xor_expr(self):
        left = self.and_expr()
        while self.peek() in ("XOR", "XNOR"):
            op = self.take()[0]
            left = (op, left, self.and_expr())
        return left

    def and_expr(self):
        left = self.unary()
        while True:
            p = self.peek()
            if p in ("AND", "NAND"):
                op = self.take()[0]
                left = (op, left, self.unary())
            elif p in ("VAR", "CONST", "(", "NOT"):
                left = ("AND", left, self.unary())
            else:
                break
        return left

    def unary(self):
        if self.peek() == "NOT":
            self.take()
            return ("NOT", self.unary())
        node = self.primary()
        while self.peek() == "POSTNOT":
            self.take()
            node = ("NOT", node)
        return node

    def primary(self):
        p = self.peek()
        if p == "VAR":
            return ("VAR", self.take()[1])
        if p == "CONST":
            return ("CONST", self.take()[1])
        if p == "(":
            self.take()
            node = self.or_expr()
            if self.peek() != ")":
                raise ExprError("Missing closing parenthesis ')'")
            self.take()
            return node
        if p is None:
            raise ExprError("Expression ended unexpectedly")
        raise ExprError("Unexpected '%s'" % str(self.t[self.i][1]))


def parse(text):
    return _Parser(tokenize(text)).parse()


# --------------------------------------------------------------- evaluation
def eval_ast(n, env):
    t = n[0]
    if t == "VAR":
        return env[n[1]]
    if t == "CONST":
        return n[1]
    if t == "NOT":
        return 1 - eval_ast(n[1], env)
    return OPS[t](eval_ast(n[1], env), eval_ast(n[2], env))


def variables(n, acc=None):
    acc = set() if acc is None else acc
    if n[0] == "VAR":
        acc.add(n[1])
    elif n[0] != "CONST":
        for child in n[1:]:
            variables(child, acc)
    return sorted(acc)


def truth_table(ast, vars_=None):
    vars_ = vars_ if vars_ is not None else variables(ast)
    if len(vars_) > MAX_VARS:
        raise ExprError("Too many variables (max %d)" % MAX_VARS)
    rows = []
    for combo in itertools.product((0, 1), repeat=len(vars_)):
        env = dict(zip(vars_, combo))
        rows.append((combo, eval_ast(ast, env)))
    return vars_, rows


def substitute(n, env):
    if n[0] == "VAR":
        return ("CONST", env[n[1]])
    if n[0] == "CONST":
        return n
    return (n[0],) + tuple(substitute(c, env) for c in n[1:])


def trace_eval(ast, env):
    """Human-readable evaluation steps (inner-most sub-expressions first)."""
    lines, seen = [], set()

    def walk(n):
        if n[0] in ("VAR", "CONST"):
            return
        for c in n[1:]:
            walk(c)
        key = to_string(n)
        if key in seen:
            return
        seen.add(key)
        lines.append("%s  →  %s  =  %d" % (key, to_string(substitute(n, env)), eval_ast(n, env)))

    walk(ast)
    return lines


# ----------------------------------------------------------------- printing
PREC = {"OR": 1, "NOR": 1, "XOR": 2, "XNOR": 2, "AND": 3, "NAND": 3}
SYMBOL = {"AND": "·", "OR": "+", "XOR": "⊕", "NAND": "NAND", "NOR": "NOR", "XNOR": "XNOR"}
ASSOC = ("AND", "OR", "XOR")


def to_string(n):
    t = n[0]
    if t == "VAR":
        return n[1]
    if t == "CONST":
        return str(n[1])
    if t == "NOT":
        c = n[1]
        s = to_string(c)
        return "¬" + (s if c[0] in ("VAR", "CONST", "NOT") else "(" + s + ")")

    def wrap(child):
        s = to_string(child)
        if child[0] in PREC:
            cp = PREC[child[0]]
            if cp < PREC[t] or (cp == PREC[t] and not (t in ASSOC and child[0] == t)):
                return "(" + s + ")"
        return s

    return "%s %s %s" % (wrap(n[1]), SYMBOL[t], wrap(n[2]))


def count_gates(n):
    if n[0] in ("VAR", "CONST"):
        return 0
    return 1 + sum(count_gates(c) for c in n[1:])


# ------------------------------------------------------- algebraic simplify
def expand_derived(n):
    if n[0] in ("VAR", "CONST"):
        return n
    if n[0] == "NOT":
        return ("NOT", expand_derived(n[1]))
    l, r = expand_derived(n[1]), expand_derived(n[2])
    if n[0] == "NAND":
        return ("NOT", ("AND", l, r))
    if n[0] == "NOR":
        return ("NOT", ("OR", l, r))
    if n[0] == "XNOR":
        return ("NOT", ("XOR", l, r))
    return (n[0], l, r)


def _neg(a, b):
    return a == ("NOT", b) or b == ("NOT", a)


def _apply_rules(n):
    t = n[0]
    Z, O = ("CONST", 0), ("CONST", 1)
    if t == "NOT":
        x = n[1]
        if x == Z:
            return O, "Constant negation (0' = 1)"
        if x == O:
            return Z, "Constant negation (1' = 0)"
        if x[0] == "NOT":
            return x[1], "Double negation (A'' = A)"
    elif t == "AND":
        a, b = n[1], n[2]
        if a == Z or b == Z:
            return Z, "Null law (A · 0 = 0)"
        if a == O:
            return b, "Identity law (A · 1 = A)"
        if b == O:
            return a, "Identity law (A · 1 = A)"
        if a == b:
            return a, "Idempotent law (A · A = A)"
        if _neg(a, b):
            return Z, "Complement law (A · A' = 0)"
        if b[0] == "OR" and a in (b[1], b[2]):
            return a, "Absorption law (A · (A + B) = A)"
        if a[0] == "OR" and b in (a[1], a[2]):
            return b, "Absorption law (A · (A + B) = A)"
    elif t == "OR":
        a, b = n[1], n[2]
        if a == O or b == O:
            return O, "Null law (A + 1 = 1)"
        if a == Z:
            return b, "Identity law (A + 0 = A)"
        if b == Z:
            return a, "Identity law (A + 0 = A)"
        if a == b:
            return a, "Idempotent law (A + A = A)"
        if _neg(a, b):
            return O, "Complement law (A + A' = 1)"
        if b[0] == "AND" and a in (b[1], b[2]):
            return a, "Absorption law (A + A · B = A)"
        if a[0] == "AND" and b in (a[1], a[2]):
            return b, "Absorption law (A + A · B = A)"
    elif t == "XOR":
        a, b = n[1], n[2]
        if a == b:
            return Z, "XOR identity (A ⊕ A = 0)"
        if a == Z:
            return b, "XOR identity (0 ⊕ A = A)"
        if b == Z:
            return a, "XOR identity (A ⊕ 0 = A)"
        if a == O:
            return ("NOT", b), "XOR identity (1 ⊕ A = A')"
        if b == O:
            return ("NOT", a), "XOR identity (A ⊕ 1 = A')"
        if _neg(a, b):
            return O, "XOR identity (A ⊕ A' = 1)"
    return n, None


def _rewrite_once(n):
    if n[0] in ("VAR", "CONST"):
        return n, None
    if n[0] == "NOT":
        c, law = _rewrite_once(n[1])
        if law:
            return ("NOT", c), law
        return _apply_rules(n)
    l, law = _rewrite_once(n[1])
    if law:
        return (n[0], l, n[2]), law
    r, law = _rewrite_once(n[2])
    if law:
        return (n[0], n[1], r), law
    return _apply_rules(n)


def simplify_steps(ast):
    """Return (final_ast, [(law, expression_after), ...])."""
    steps = []
    cur = expand_derived(ast)
    if cur != ast:
        steps.append(("Rewrite NAND / NOR / XNOR using AND / OR / NOT", to_string(cur)))
    for _ in range(60):
        nxt, law = _rewrite_once(cur)
        if not law:
            break
        cur = nxt
        steps.append((law, to_string(cur)))
    return cur, steps


# -------------------------------------------------- Quine–McCluskey (SOP)
def _prime_implicants(minterms):
    terms = {(m, 0) for m in minterms}
    primes = set()
    while terms:
        used, nxt = set(), set()
        tl = sorted(terms)
        for i, a in enumerate(tl):
            for b in tl[i + 1:]:
                if a[1] != b[1]:
                    continue
                diff = a[0] ^ b[0]
                if diff and diff & (diff - 1) == 0:
                    nxt.add((a[0] & ~diff, a[1] | diff))
                    used.add(a)
                    used.add(b)
        primes |= terms - used
        terms = nxt
    return primes


def _covers(term, m):
    return (m & ~term[1]) == term[0]


def minimal_cover(minterms):
    minterms = sorted(minterms)
    primes = _prime_implicants(minterms)
    chosen, remaining = [], set(minterms)
    for m in minterms:
        cands = [p for p in primes if _covers(p, m)]
        if len(cands) == 1 and cands[0] not in chosen:
            chosen.append(cands[0])
    for p in chosen:
        remaining -= {m for m in remaining if _covers(p, m)}
    while remaining:
        best = max(sorted(primes), key=lambda p: sum(1 for m in remaining if _covers(p, m)))
        chosen.append(best)
        remaining -= {m for m in remaining if _covers(best, m)}
    return chosen


def term_to_string(term, vars_):
    n = len(vars_)
    lits = []
    for i, v in enumerate(vars_):
        bit = 1 << (n - 1 - i)
        if term[1] & bit:
            continue
        lits.append(v if term[0] & bit else v + "'")
    return "·".join(lits) if lits else "1"


def minimize(vars_, minterms):
    """Minimal sum-of-products string for the given minterms."""
    n = len(vars_)
    if not minterms:
        return "0"
    if len(set(minterms)) == 2 ** n:
        return "1"
    terms = minimal_cover(minterms)
    return " + ".join(term_to_string(t, vars_) for t in sorted(terms, key=lambda t: term_to_string(t, vars_)))


def minterms_of(rows):
    out = []
    for idx, (_, y) in enumerate(rows):
        if y:
            out.append(idx)
    return out


def analyze(text):
    """Full analysis used by the Expression Lab."""
    ast = parse(text)
    vars_, rows = truth_table(ast)
    mins = minterms_of(rows)
    maxs = [i for i in range(len(rows)) if i not in mins]
    simp_ast, steps = simplify_steps(ast)
    return dict(ast=ast, vars=vars_, rows=rows, minterms=mins, maxterms=maxs,
                minimized=minimize(vars_, mins), algebra=to_string(simp_ast), steps=steps,
                gates=count_gates(ast))