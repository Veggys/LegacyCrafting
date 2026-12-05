"""Minimal Lua structure checker: strings, comments, block keywords, brackets."""
import re, sys

def check(path):
    src = open(path, encoding='utf-8').read()
    i, n, line = 0, len(src), 1
    stack, errors = [], []
    OPEN = {'function', 'if', 'do', 'repeat'}
    pairs = {')': '(', '}': '{', ']': '['}
    ident = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
    prev_word = None
    while i < n:
        c = src[i]
        if c == '\n':
            line += 1; i += 1; continue
        if src.startswith('--', i):
            m = re.match(r'--\[(=*)\[', src[i:])
            if m:
                end = src.find(']' + m.group(1) + ']', i)
                if end < 0: errors.append(f'{line}: unclosed long comment'); break
                line += src.count('\n', i, end); i = end + len(m.group(1)) + 2
            else:
                j = src.find('\n', i); i = n if j < 0 else j
            continue
        m = re.match(r'\[(=*)\[', src[i:])
        if m:
            end = src.find(']' + m.group(1) + ']', i)
            if end < 0: errors.append(f'{line}: unclosed long string'); break
            line += src.count('\n', i, end); i = end + len(m.group(1)) + 2; continue
        if c in '"\'':
            j = i + 1
            while j < n and src[j] != c:
                if src[j] == '\\': j += 1
                elif src[j] == '\n': errors.append(f'{line}: newline in string'); break
                j += 1
            if j >= n: errors.append(f'{line}: unclosed string'); break
            i = j + 1; continue
        if c in '({[':
            stack.append((c, line)); i += 1; continue
        if c in ')}]':
            if not stack or stack[-1][0] != pairs[c]:
                errors.append(f'{line}: unexpected {c!r} (open: {stack[-1] if stack else None})'); return errors
            stack.pop(); i += 1; continue
        m = ident.match(src, i)
        if m:
            w = m.group(0)
            # field access like t.end / t:do is not a keyword
            if i > 0 and src[i - 1] in '.:' and not src.startswith('..', i - 2):
                i = m.end(); continue
            if w in OPEN:
                stack.append((w, line))
            elif w == 'end':
                if not stack or stack[-1][0] not in ('function', 'if', 'do'):
                    errors.append(f'{line}: unexpected end (open: {stack[-1] if stack else None})'); return errors
                stack.pop()
            elif w == 'until':
                if not stack or stack[-1][0] != 'repeat':
                    errors.append(f'{line}: unexpected until'); return errors
                stack.pop()
            i = m.end(); continue
        i += 1
    if stack: errors.append(f'unclosed at end of file: {stack[-5:]}')
    return errors

ok = True
for p in sys.argv[1:]:
    e = check(p)
    print(p, 'OK' if not e else e)
    ok = ok and not e
sys.exit(0 if ok else 1)
