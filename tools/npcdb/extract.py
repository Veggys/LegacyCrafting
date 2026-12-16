import gzip, re, json, sys
src = '/home/claude/cmangos/classic-db/Full_DB/ClassicDB_1_12_1_z2815.sql.gz'
want = {'creature_template', 'creature', 'npc_vendor', 'npc_vendor_template', 'item_template'}
cols, rows = {}, {t: [] for t in want}
cur = None
tok = re.compile(r"'((?:[^'\\]|\\.)*)'|(NULL)|(-?[\d.eE+-]+)")
def parse_values(s):
    out, i, n = [], 0, len(s)
    while i < n:
        if s[i] != '(':
            i += 1; continue
        i += 1; row = []
        while True:
            while s[i] in ' ,': i += 1
            if s[i] == ')': i += 1; break
            if s[i] == "'":
                j = i + 1; buf = []
                while True:
                    c = s[j]
                    if c == '\\': buf.append(s[j+1]); j += 2; continue
                    if c == "'":
                        if s[j+1:j+2] == "'": buf.append("'"); j += 2; continue
                        break
                    buf.append(c); j += 1
                row.append(''.join(buf)); i = j + 1
            else:
                j = i
                while s[j] not in ',)': j += 1
                v = s[i:j].strip(); row.append(None if v == 'NULL' else v); i = j
        out.append(row)
    return out
with gzip.open(src, 'rt', encoding='utf-8', errors='replace') as f:
    for line in f:
        m = re.match(r'CREATE TABLE `(\w+)`', line)
        if m:
            cur = m.group(1) if m.group(1) in want else None
            if cur: cols[cur] = []
            continue
        if cur and line.startswith('  `'):
            cols[cur].append(line.split('`')[1]); continue
        m = re.match(r'INSERT INTO `(\w+)` (?:\([^)]*\) )?VALUES', line)
        if m and m.group(1) in want:
            t = m.group(1)
            rows[t].extend(parse_values(line[m.end():]))
for t in want:
    print(t, len(cols.get(t, [])), 'cols', len(rows[t]), 'rows', file=sys.stderr)
def pick(t, names):
    c = cols[t]; idx = [c.index(n) for n in names]
    return [[r[i] for i in idx] for r in rows[t]]
out = {
 'templates': pick('creature_template', ['Entry', 'Name', 'SubName', 'Faction', 'NpcFlags', 'VendorTemplateId']),
 'spawns': pick('creature', ['id', 'map', 'position_x', 'position_y']),
 'vendor': pick('npc_vendor', ['entry', 'item', 'maxcount']),
 'vendor_tpl': pick('npc_vendor_template', ['entry', 'item', 'maxcount']),
 'items': pick('item_template', ['entry', 'name', 'BuyPrice', 'class', 'subclass']),
}
json.dump(out, open('cmangos_extract.json', 'w'))
