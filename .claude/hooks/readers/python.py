"""The python reader of the architecture model (.claude/hooks/model.py): the description of a file is its docstring, the relationships are its imports."""
import ast
import re

LANG = {".py": "Python"}
TEST = re.compile(r"(^|/)(test_[^/]*\.py|conftest\.py|[^/]*_test\.py)$")
SKIP = {"__pycache__", "build", "dist"}


def describe(rel, text):
    try:
        return ast.get_docstring(ast.parse(text)) or ""
    except SyntaxError:
        return ""


def edges(files, texts, prefixes):
    """Imports of python files that name another project file."""
    trees = {}
    for f in files:
        try:
            trees[f] = ast.parse(texts[f])
        except SyntaxError:
            pass
    dotted, modmap = {}, {}
    for f in files:
        for p in sorted(prefixes, key=len, reverse=True) + [""]:
            if p and not f.startswith(p + "/"):
                continue
            mod = f[len(p) + 1 if p else 0:-3].replace("/", ".")
            mod = mod[: -len(".__init__")] if mod.endswith(".__init__") else mod
            modmap.setdefault(mod, f)
            dotted.setdefault(f, mod)

    def resolve(name):   # the longest dotted prefix that is a project module
        while name:
            if name in modmap:
                return modmap[name]
            name = name.rpartition(".")[0]
        return None

    found = set()
    for f, tree in trees.items():
        pkg = dotted[f] if f.endswith("__init__.py") else dotted[f].rpartition(".")[0]
        for node in ast.walk(tree):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    up = pkg.split(".")[: max(len(pkg.split(".")) - (node.level - 1), 0)] if pkg else []
                    base = ".".join(up + ([node.module] if node.module else []))
                names = [f"{base}.{a.name}".strip(".") for a in node.names]   # the longest project module of each name
            for n in names:
                t = resolve(n) if n else None
                if t and t != f:
                    found.add((f, t))
    return found
