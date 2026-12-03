#!/usr/bin/env python3
# PreToolUse hook: deny Edit/Write/MultiEdit that leaves a hard-wrapped comment in the edited region.
# Pygments finds comments (and docstrings) per language; we lex the whole post-edit file because an Edit fragment can start mid-comment or mid-string.
# Wrap = a comment line >= MIN columns that doesn't end a thought, followed by a non-blank, non-list line of the same comment. Fails open on anything unexpected.
import json, os, re, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.realpath(__file__)), "vendor"))
from pygments.lexers import get_lexer_by_name, get_lexer_for_filename
from pygments.token import Comment, String
from pygments.util import ClassNotFound

MIN = 80
NOT_PROSE = (Comment.Preproc, Comment.PreprocFile, Comment.Hashbang)
ERB_DELIMS = {"<%#", "%>", "-%>"}  # ERB comment delimiters lex as Preproc, like C #include
ALIASES = {".erb": "rhtml"}  # extensions Pygments has no filename mapping for
MARKER = re.compile(r"^\s*(?:/\*+|\*(?!/)|//+!?|#+|--+(?:\[=*\[)?|;+|<!--|<%#|\"\"\"|''')?\s*")
CLOSER = re.compile(r"\s*(?:\*+/|-->|-?%>|\]=*\]|\"\"\"|''')\s*$")
ENDS_THOUGHT = re.compile(r"[.:;!?)\]`\"',]$")
LIST_ITEM = re.compile(r"^(?:[*\-+]|\d+[.)])\s")
CODE_SAMPLE = re.compile(MARKER.pattern.replace(")?\\s*", ")\\s{2,}", 1))  # marker then 2+ spaces: an indented example, not prose
ENDS_IN_URL = re.compile(r"\S+://\S+$")  # unbreakable, so a legitimately long line


def apply_edit(text, spans, old, new, replace_all):
    # Returns post-edit text plus spans covering all inserted text; spans from earlier edits shift along.
    if not old:
        return new, [(0, len(new))]
    at, pos = [], 0
    while (i := text.find(old, pos)) != -1:
        at.append(i)
        pos = i + len(old)
        if not replace_all:
            break
    if not at:
        return text, spans  # old_string not found; the tool itself refuses the edit
    delta = len(new) - len(old)
    shift = lambda x: x + delta * sum(1 for i in at if i < x)
    new_spans = [(i + n * delta, i + n * delta + len(new)) for n, i in enumerate(at)]
    out, pos = [], 0
    for i in at:
        out += [text[pos:i], new]
        pos = i + len(old)
    out.append(text[pos:])
    return "".join(out), [(shift(s), shift(e)) for s, e in spans] + new_spans


def post_edit(inp):
    if "content" in inp:
        return inp["content"], [(0, len(inp["content"]))]
    try:
        with open(inp.get("file_path", ""), encoding="utf-8") as f:
            text = f.read()
    except OSError:
        text = ""
    spans = []
    for e in inp.get("edits") or [inp]:
        text, spans = apply_edit(text, spans, e.get("old_string", ""), e.get("new_string", ""), e.get("replace_all", False))
    return text, spans


def comment_mask(text, path):
    opts = dict(stripnl=False, ensurenl=False)
    alias = ALIASES.get(os.path.splitext(path)[1])
    lexer = get_lexer_by_name(alias, **opts) if alias else get_lexer_for_filename(path, text, **opts)
    mask = bytearray(len(text))
    for i, tok, val in lexer.get_tokens_unprocessed(text):
        if (tok in Comment or tok in String.Doc) and (val in ERB_DELIMS or not any(tok in n for n in NOT_PROSE)):
            mask[i:i + len(val)] = b"\x01" * len(val)
    return mask


def wraps(text, spans, mask):
    lines, offset = [], 0
    for raw in text.splitlines(keepends=True):
        line = raw.rstrip("\r\n")
        body = [j for j, c in enumerate(line, offset) if not c.isspace()]
        lines.append((line, offset, offset + len(line), bool(body) and all(mask[j] for j in body)))
        offset += len(raw)
    touched = lambda s, e: any(s <= se and ss <= e for ss, se in spans)
    for (a, a_s, a_e, a_c), (b, b_s, b_e, b_c) in zip(lines, lines[1:]):
        if not (a_c and b_c and len(a.rstrip()) >= MIN and (touched(a_s, a_e) or touched(b_s, b_e))):
            continue
        a_text = CLOSER.sub("", MARKER.sub("", a, count=1))
        b_text = CLOSER.sub("", MARKER.sub("", b, count=1))
        if CODE_SAMPLE.match(a) or ENDS_IN_URL.search(a_text):
            continue
        if a_text and b_text and not ENDS_THOUGHT.search(a_text) and not LIST_ITEM.match(b_text):
            yield a.strip()


def main():
    inp = json.load(sys.stdin).get("tool_input", {})
    text, spans = post_edit(inp)
    try:
        mask = comment_mask(text, inp.get("file_path", ""))
    except ClassNotFound:
        return
    hits = list(wraps(text, spans, mask))
    if hits:
        reason = "Hard-wrapped comment(s); join each thought onto one line, any length, then retry:\n" + "\n".join(f"  {h[:100]}" for h in hits[:5])
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}))


try:
    main()
except Exception as e:  # a broken hook must not block every edit
    print(f"no-wrapped-comments: {e!r}", file=sys.stderr)
