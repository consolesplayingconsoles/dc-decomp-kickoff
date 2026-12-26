"""shifts.py: the shifts by a variable in the C a port compiles, made to do what the SH-4 does.

The SH-4 shifts by a register with one instruction (shad signed, shld unsigned): a negative count shifts right. SHC compiles
`y << n` to it, and `y >> n` to it with the count negated, so the game C relies on it (`0x8000 << -n` picks a bit from the
left). For the host a negative count means nothing: the compiler may drop the shift, and x86 shifts left by the low five bits.

rewrite() turns each shift by a variable into a call to port_shad or port_shld (port/runtime/shift.h). Which of the two
is the type of the shift, so the compiler says it: the text is a file already preprocessed, and `ast` the compiler report on
it (clang -Xclang -ast-dump=json), whose offsets are the bytes of that text. native_build.py applies it to its copy of a
source; src/ stays as proven.
"""
import re

SIGNED = ("int", "long")
UNSIGNED = ("unsigned int", "unsigned long")
FIXED = re.compile(rb"\s*(?:\(\s*(?:0[xX][0-9A-Fa-f]+|\d+)[uUlL]*\s*\)|(?:0[xX][0-9A-Fa-f]+|\d+)[uUlL]*)\s*(?![\s\w.+*/%-])")


def may_have(text):
    """whether the text may shift by a variable: a shift whose count is not simply a number. It only saves asking the
    compiler about the many files that have none"""
    return any(not FIXED.match(text, m.end()) for m in re.finditer(rb"<<=?|>>=?", text))


def varies(node):
    """whether an expression has a variable, a call or a load in it: anything but numbers and enumeration constants"""
    kind = node.get("kind")
    if kind in ("IntegerLiteral", "CharacterLiteral", "UnaryExprOrTypeTraitExpr"):
        return False
    if kind == "DeclRefExpr":
        return (node.get("referencedDecl") or {}).get("kind") != "EnumConstantDecl"
    inner = [c for c in node.get("inner", []) if c]
    return any(varies(c) for c in inner) if inner else True


def span(node):
    r = node["range"]
    return r["begin"]["offset"], r["end"]["offset"] + r["end"]["tokLen"]


def named(node):
    """whether an expression is a variable or a member of one: reading it twice does nothing more than reading it once"""
    if node.get("kind") == "DeclRefExpr":
        return True
    inner = [c for c in node.get("inner", []) if c]
    if len(inner) != 1 or not (node.get("kind") == "ParenExpr" or node.get("kind") == "MemberExpr" and not node.get("isArrow")):
        return False
    return named(inner[0])


def found(text, ast):
    """the shifts to replace, outer ones first: (start, end, the end of the left side, the start of the count, operator,
    function, whether what it assigns to is written by name: a bit-field, which has no address, or a variable, which has none
    when it is a register)"""
    out, todo = [], [ast]
    while todo:
        n = todo.pop()
        todo += [c for c in n.get("inner", []) if c]
        op = n.get("opcode")
        if n.get("kind") not in ("BinaryOperator", "CompoundAssignOperator") or op not in ("<<", ">>", "<<=", ">>="):
            continue
        left, count = n["inner"]
        t = n.get("computeResultType") or n["type"]
        t = t.get("desugaredQualType", t["qualType"])
        if not varies(count) or t not in SIGNED + UNSIGNED:
            continue
        (a, b), (c, d) = span(left), span(count)
        if text[b:c].strip() != op.encode():
            raise ValueError("a shift by a variable at byte %d whose place in the text was not found" % a)
        by_name = left.get("objectKind") == "bitfield" or named(left)
        out.append((a, d, b, c, op, b"port_shad" if t in SIGNED else b"port_shld", by_name))
    return sorted(out, key=lambda s: (s[0], -s[1]))


def rewrite(text, ast, helpers):
    """the text (bytes) with its shifts by a variable as calls, and the functions they call (`helpers`) ahead of it; the
    text as it is when it has none"""
    shifts = found(text, ast)
    if not shifts:
        return text

    def part(lo, hi, inside):
        """text[lo:hi] with the shifts inside it replaced"""
        out, at = [], lo
        for s in inside:
            if s[0] < at:                   # inside the shift just written
                continue
            out += [text[at:s[0]], call(s, [x for x in inside if x is not s and s[0] <= x[0] and x[1] <= s[1]])]
            at = s[1]
        return b"".join(out + [text[at:hi]])

    def call(s, inside):
        a, d, b, c, op, name, by_name = s
        left = part(a, b, [x for x in inside if x[1] <= b])
        count = part(c, d, [x for x in inside if x[0] >= c])
        if op[0] == ">":
            count = b"-(" + count + b")"
        if not op.endswith("="):
            return b"%s(%s, %s)" % (name, left, count)
        if by_name:
            return b"(%s = %s(%s, %s))" % (left, name, left, count)
        return b"({ __typeof__(%s) *port_to = &(%s); *port_to = %s(*port_to, %s); })" % (left, left, name, count)

    return helpers + part(0, len(text), shifts)
