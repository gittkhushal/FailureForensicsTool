"""Token-level edit accounting relative to a single approved reference."""
import re
from difflib import SequenceMatcher

def edits(source, target):
    tokens = lambda s: re.findall(r"\w+|[^\w\s]", s)
    a, b = tokens(source), tokens(target)
    return {(i,j,tuple(b[k:l])) for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes() if tag!="equal"}

def assess(case, actual):
    required=edits(case["input"],case["expected"])
    applied=edits(case["input"],actual)
    return {"exact":actual==case["expected"],"missed":len(required-applied),"off_reference":len(applied-required),"output":actual}
