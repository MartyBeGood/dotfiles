#!/usr/bin/env python3
# PostToolUse hook: after Edit/Write/MultiEdit, tells Claude about hard-wrapped comments in the edited region. Advisory only: the heuristic has false positives (two separate adjacent comments) and misses (wraps below MIN columns).
# Pygments finds comments (and docstrings) per language; we lex the whole file because an edited fragment can start mid-comment or mid-string.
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


def edited(inp):
    # Returns the file as written plus spans covering the text this tool call wrote.
    with open(inp.get("file_path", ""), encoding="utf-8") as f:
        text = f.read()
    if "content" in inp:
        return text, [(0, len(text))]
    spans = []
    for e in inp.get("edits") or [inp]:
        new, pos = e.get("new_string", ""), 0
        while new and (i := text.find(new, pos)) != -1:
            spans.append((i, i + len(new)))
            pos = i + len(new)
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
    text, spans = edited(inp)
    try:
        mask = comment_mask(text, inp.get("file_path", ""))
    except ClassNotFound:
        return
    hits = list(wraps(text, spans, mask))
    if hits:
        note = ("Possibly hard-wrapped comment(s); if a line break splits one thought, join it onto one line, any length. "
                "Leave deliberate breaks and separate comments as they are:\n" + "\n".join(f"  {h[:100]}" for h in hits[:5]))
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": note}}))


try:
    main()
except Exception as e:  # a broken hook must not get in the way of edits
    print(f"no-wrapped-comments: {e!r}", file=sys.stderr)
