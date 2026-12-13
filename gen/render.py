"""Renders use case pages from the data modules into docs/use-cases/uc-XX.md."""

import importlib
import sys
from pathlib import Path

OUT = Path(sys.argv[1])
MODULES = ["uc_account", "uc_garage", "uc_diagnosis", "uc_knowledge", "uc_experience", "uc_ml"]

REQ = "../requirements/functional.md"
BR = "../requirements/business-rules.md"
NFR = "../requirements/non-functional.md"


def ref_links(ids):
    out = []
    for i in ids:
        page = REQ if i.startswith("FR") else NFR if i.startswith("NFR") else BR
        out.append(f"[{i}]({page})")
    return ", ".join(out) if out else "None"


def numbered(steps):
    return "\n".join(f"{n}. {s}" for n, s in enumerate(steps, 1))


def render(uc):
    lines = [f"# {uc['id']} {uc['name']}", ""]
    lines += [
        "| | |",
        "| --- | --- |",
        f"| Primary actor | {uc['actor']} |",
        f"| Secondary actors | {uc.get('secondary', 'None')} |",
        f"| Owner | {uc['owner']} |",
        f"| Priority | {uc['priority']} |",
        f"| Level | {uc.get('level', 'User goal')} |",
        f"| Requirements | {ref_links(uc['req'])} |",
        f"| Business rules | {ref_links(uc.get('br', []))} |",
        "",
        "## Goal",
        "",
        uc["goal"],
        "",
        "## Stakeholders and interests",
        "",
    ]
    lines += [f"- **{who}:** {what}" for who, what in uc["stakeholders"]]
    lines += ["", "## Preconditions", ""]
    lines += [f"- {p}" for p in uc["pre"]] or ["- None"]
    lines += ["", "## Trigger", "", uc["trigger"], "", "## Main success scenario", "", numbered(uc["main"]), ""]
    lines += ["## Alternative flows", ""]
    if uc.get("alt"):
        for ref, title, steps in uc["alt"]:
            lines += [f"### {ref}. {title}", "", numbered(steps), ""]
    else:
        lines += ["None.", ""]
    lines += ["## Exceptions", ""]
    if uc.get("exc"):
        for ref, title, text in uc["exc"]:
            lines += [f"### {ref}. {title}", "", text, ""]
    else:
        lines += ["None.", ""]
    lines += [
        "## Postconditions",
        "",
        f"**Success guarantee:** {uc['post_ok']}",
        "",
        f"**Minimal guarantee:** {uc['post_min']}",
        "",
        "## Sequence diagram",
        "",
        "```mermaid",
        uc["seq"].strip(),
        "```",
        "",
        "## Activity diagram",
        "",
        "```mermaid",
        uc["act"].strip(),
        "```",
        "",
        "## Implementation",
        "",
        "| | |",
        "| --- | --- |",
    ]
    for k, v in uc["impl"]:
        lines.append(f"| {k} | {v} |")
    lines += ["", "## Test cases", "", "| Id | Scenario | Expected result |", "| --- | --- | --- |"]
    for n, (scen, exp) in enumerate(uc["tests"], 1):
        tid = f"TC-{uc['id'][3:]}-{n:02d}"
        lines.append(f"| {tid} | {scen} | {exp} |")
    return "\n".join(lines) + "\n"


def main():
    sys.path.insert(0, str(Path(__file__).parent))
    count = 0
    for name in MODULES:
        mod = importlib.import_module(name)
        for uc in mod.UCS:
            (OUT / f"uc-{uc['id'][3:]}.md").write_text(render(uc), encoding="utf-8")
            count += 1
    print(f"rendered {count} use cases")


if __name__ == "__main__":
    main()
