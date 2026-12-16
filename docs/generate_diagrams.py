"""Builds .puml and .png class diagrams from src/, so they match the code."""
import ast, html, pathlib, subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
LAYERS = ["models", "repositories", "services", "controllers", "views"]
classes = {}
for layer in LAYERS:
    for path in sorted((ROOT / "src" / layer).glob("*.py")):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if not isinstance(node, ast.ClassDef):
                continue
            bases = [ast.unparse(b).split("[")[0] for b in node.bases]
            attrs, ops = [], []
            for item in node.body:
                if isinstance(item, ast.AnnAssign):
                    name = item.target.id
                    sign = "-" if name.startswith("_") else "+"
                    ro = " {readOnly}" if (node.name, name) == ("Budget", "user_id") else ""
                    attrs.append(f"{sign}{name.lstrip('_')} : {ast.unparse(item.annotation)}{ro}")
                elif isinstance(item, ast.Assign):
                    attrs.append(f"+{item.targets[0].id}")
                elif isinstance(item, ast.FunctionDef) and any(
                        ast.unparse(d).endswith(".setter") for d in item.decorator_list):
                    # A property with a setter: validated write access, not read-only.
                    attrs = [a.replace(f"-{item.name} :", f"+{item.name} :").replace(" {readOnly}", "")
                             if a.startswith(f"-{item.name} :") else a for a in attrs]
                elif isinstance(item, ast.FunctionDef) and any(
                        ast.unparse(d) == "property" for d in item.decorator_list):
                    attrs = [a for a in attrs if not a.startswith(f"-{item.name} ")]
                    attrs.append(f"-{item.name} : {ast.unparse(item.returns)} {{readOnly}}")
                elif isinstance(item, ast.FunctionDef):
                    if item.name == "__init__":
                        # Plain classes: only parameters stored by this class itself
                        # (inherited ones are shown on the parent class).
                        stored = {t.attr.lstrip("_") for n in ast.walk(item) if isinstance(n, ast.Assign)
                                  for t in n.targets if isinstance(t, ast.Attribute)}
                        stored |= {e.attr.lstrip("_") for n in ast.walk(item) if isinstance(n, ast.Assign)
                                   for t in n.targets if isinstance(t, ast.Tuple)
                                   for e in t.elts if isinstance(e, ast.Attribute)}
                        attrs += [f"-{a.arg} : {ast.unparse(a.annotation)}"
                                  for a in item.args.args[1:] + item.args.kwonlyargs
                                  if a.annotation and a.arg in stored]
                    elif not item.name.startswith("_"):
                        args = ", ".join(ast.unparse(a) for a in item.args.args[1:])
                        ret = ast.unparse(item.returns) if item.returns else "None"
                        ops.append(f"+{item.name}({args}) : {ret}")
            classes[node.name] = (layer, bases, attrs, ops)

# (from, to, kind): inheritance and dependencies come from code; domain links from Phase 2.
edges = []
for name, (layer, bases, attrs, ops) in classes.items():
    edges += [(name, b, "--|>") for b in bases if b in classes]
    if layer in ("services", "controllers", "views"):
        edges += [(name, a.split(" : ")[1], "..>") for a in attrs
                  if " : " in a and a.split(" : ")[1] in classes]
for a, b, k in [("User","Appointment","*--"),("User","Task","--"),("User","PersonalGoal","--"),
                ("PersonalGoal","ProgressUpdate","*--"),("User","Event","--"),("Event","EventReminder","--"),
                ("User","Notification","--"),("User","Dashboard","--"),("User","Budget","--"),
                ("User","Expense","--"),("Budget","Expense","o--"),("Expense","Category","-->"),
                ("Budget","Category","-->"),("BudgetCalculator","Budget","..>"),
                ("BudgetCalculator","AlertType","..>")] + [("Dashboard", t, "..>") for t in
                ("Appointment","Task","Event","PersonalGoal","FinancialSummary")]:
    edges.append((a, b, k))

# Multiplicities (Phase 2 section 11.2).
MULT = {(a, b): ("1", "0..*") for a, b, k in edges if a in ("User", "PersonalGoal", "Event") and k in ("--", "*--")}
MULT.update({("User", "Dashboard"): ("1", "1"), ("Budget", "Expense"): ("0..*", "0..*"),
             ("Expense", "Category"): ("0..*", "1"), ("Budget", "Category"): ("0..*", "0..1")})

STYLE = {"--|>": 'arrowhead=empty', "..>": 'style=dashed arrowhead=vee', "-->": 'arrowhead=vee',
         "--": 'arrowhead=none', "*--": 'dir=back arrowtail=diamond', "o--": 'dir=back arrowtail=odiamond'}

def write(title, layers):
    names = [n for n, c in classes.items() if c[0] in layers]
    shown = [e for e in edges if e[0] in names or (e[1] in names and len(layers) > 1)]
    nodes = set(names) | {x for e in shown for x in e[:2]}
    puml, dot = ["@startuml"], ['digraph G { rankdir=LR; ranksep=1.3; nodesep=0.6; node [shape=plain fontname="Helvetica" fontsize=11];']
    for n in sorted(nodes):
        _, _, attrs, ops = classes[n] if n in names else (None, None, [], [])
        puml += [f"class {n} {{", *attrs, *ops, "}"]
        stereo = "«Protocol»<BR/>" if "Protocol" in str(classes.get(n, ("", []))[1]) else ""
        rows = "".join('<TR><TD ALIGN="LEFT" BALIGN="LEFT">' + "<BR/>".join(map(html.escape, part)) + "</TD></TR>"
                       for part in (attrs, ops) if part)
        dot.append(f'{n} [label=<<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0"><TR><TD BGCOLOR="#dbe7f3">{stereo}<B>{n}</B></TD></TR>{rows}</TABLE>>];')
    for a, b, k in shown:
        m = MULT.get((a, b))
        puml.append(f'{a} "{m[0]}" {k} "{m[1]}" {b}' if m else f"{a} {k} {b}")
        label = f' taillabel="{m[0]}" headlabel="{m[1]}" labeldistance=2' if m else ""
        dot.append(f"{a} -> {b} [{STYLE[k]}{label}];")
    out = ROOT / "docs" / title
    out.with_suffix(".puml").write_text("\n".join(puml + ["@enduml"]), encoding="utf-8")
    subprocess.run(["dot", "-Tpng", "-Gdpi=110", "-o", str(out.with_suffix(".png"))],
                   input="\n".join(dot + ["}"]), text=True, check=True)

write("model_detail", ["models"])
write("repository_detail", ["repositories"])
write("services_detail", ["services"])
write("controllers_views_detail", ["controllers", "views"])


# mvc_overview.puml is written by hand; render it to PNG with Graphviz as well.
def render_overview(path=ROOT / "docs" / "mvc_overview.puml"):
    import re
    text = path.read_text(encoding="utf-8")
    dot = ['digraph G { rankdir=LR; ranksep=1.0; nodesep=0.35; compound=true;',
           'node [shape=box fontname="Helvetica" fontsize=11]; edge [arrowsize=0.7];']
    cluster_of = {}
    for i, (title, body) in enumerate(re.findall(r'package "([^"]+)" \{(.*?)\n\}', text, re.S)):
        dot.append(f'subgraph cluster_{i} {{ label="{title}"; fontname="Helvetica";')
        for name, alias in re.findall(r"\[([^\]]+)\] as (\w+)", body):
            dot.append(f'{alias} [label="{name}"];')
            cluster_of[alias] = i
        dot.append("}")
    styles = {"-->": "", "..>": "style=dashed", "..|>": "style=dashed arrowhead=empty",
              "--|>": "arrowhead=empty"}
    groups = {}
    for a, arrow, b in re.findall(r"^(\w+) (-->|\.\.>|\.\.\|>|--\|>) (\w+)$", text, re.M):
        groups.setdefault((cluster_of.get(a), arrow, b), []).append(a)
    for (cluster, arrow, b), sources in groups.items():
        if len(sources) >= 3 and cluster_of.get(b) != cluster:   # the whole layer depends on b: draw one line from the layer box
            dot.append(f"{sources[len(sources) // 2]} -> {b} [{styles[arrow]} ltail=cluster_{cluster} label=\"all services\" fontsize=9];")
        else:
            dot += [f"{a} -> {b} [{styles[arrow]}];" for a in sources]
    subprocess.run(["dot", "-Tpng", "-Gdpi=110", "-o", str(path.with_suffix(".png"))],
                   input="\n".join(dot + ["}"]), text=True, check=True)


render_overview()
