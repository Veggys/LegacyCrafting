"""Count upvalues per top-level function: file-level locals referenced inside it (approximation)."""
import re, sys
src = open(sys.argv[1]).read()
code = re.sub(r'--\[\[.*?\]\]', '', src, flags=re.S)
code = re.sub(r'--[^\n]*', '', code)
code = re.sub(r'"(\\.|[^"\\])*"', '""', code)
code = re.sub(r"'(\\.|[^'\\])*'", "''", code)
lines = code.split('\n')
# file-level locals (lines starting at column 0)
top = {}
for i, l in enumerate(lines):
    m = re.match(r'local\s+function\s+(\w+)', l)
    if m: top.setdefault(m.group(1), i); continue
    m = re.match(r'local\s+([\w\s,]+?)(\s*=|\s*$)', l)
    if m:
        for n in m.group(1).split(','):
            n = n.strip()
            if re.match(r'^\w+$', n): top.setdefault(n, i)
# function bodies: find 'function' at any position, track blocks
OPEN = {'function', 'if', 'do', 'repeat'}
tok = re.compile(r'[A-Za-z_]\w*|\S')
starts = []
results = []
stack = []
for i, l in enumerate(lines):
    for m in tok.finditer(l):
        w = m.group(0)
        prev = l[:m.start()].rstrip()[-1:] if l[:m.start()].rstrip() else ''
        if prev in ('.', ':') and not l[:m.start()].rstrip().endswith('..'):
            continue
        if w in OPEN:
            stack.append((w, i))
        elif w == 'end':
            w0, s0 = stack.pop()
            if w0 == 'function':
                results.append((s0, i))
        elif w == 'until':
            stack.pop()
worst = []
for s0, e0 in results:
    body = '\n'.join(lines[s0:e0 + 1])
    # locals declared inside the function shadow top-level names
    inner = set()
    for m in re.finditer(r'local\s+function\s+(\w+)|local\s+([\w\s,]+?)\s*(=|\n|in\b)', body):
        names = m.group(1) or m.group(2) or ''
        inner |= {n.strip() for n in names.split(',') if n.strip()}
    for m in re.finditer(r'for\s+([\w\s,]+?)\s+(=|in)', body):
        inner |= {n.strip() for n in m.group(1).split(',')}
    for m in re.finditer(r'function\s*[\w\.:]*\(([^)]*)\)', body):
        inner |= {n.strip() for n in m.group(1).split(',')}
    used = set()
    for m in re.finditer(r'(?<![\.:\w])([A-Za-z_]\w*)', body):
        n = m.group(1)
        if n in top and top[n] < s0 and n not in inner: used.add(n)
    worst.append((len(used), s0 + 1, sorted(used)))
worst.sort(reverse=True)
for n, line, names in worst[:4]:
    print(f'line {line}: {n} upvalues')
print('names in worst:', worst[0][2])
