"""Split a model response into numbered steps, shared by the human grading page and the LLM judge,
so "first faulty step 3" means the same thing to both."""


def split_steps(text: str) -> list[str]:
    """Non-empty lines; a LaTeX display block (\\[ ... \\] or $$ ... $$) spanning lines stays one step."""
    steps, buf, in_math = [], [], None
    for line in text.splitlines():
        s = line.strip()
        if in_math:
            buf.append(line)
            if in_math in s:
                steps.append("\n".join(buf).strip())
                buf, in_math = [], None
            continue
        if not s:
            continue
        for open_, close in (("\\[", "\\]"), ("$$", "$$")):
            rest = s[s.find(open_) + len(open_):] if open_ in s else None
            if rest is not None and close not in rest:
                buf, in_math = [line], close
                break
        else:
            steps.append(s)
    if buf:
        steps.append("\n".join(buf).strip())
    # attach a display block to the line that introduces it ("...:" followed by \[ ... \])
    merged = []
    for st in steps:
        if merged and (st.startswith("\\[") or st.startswith("$$")) and merged[-1].rstrip().rstrip("*").endswith(":"):
            merged[-1] = merged[-1] + "\n" + st
        else:
            merged.append(st)
    return merged


def numbered(text: str) -> str:
    return "\n".join(f"[{i}] {s}" for i, s in enumerate(split_steps(text), 1))
