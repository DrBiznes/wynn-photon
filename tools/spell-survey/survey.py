"""Spell survey tools: read Wynncraft's server pack offline and find spell models.

Wynncraft's spells are rigs of small oak_boat models (custom_model_data) with hashed texture names that change every
release. This maps every oak_boat model to its textures and their pixel hashes (the same CRC-32 the mod's spell table
and debug log use), finds rigs that are recoloured twins of each other (a base class's spell and its reskin), and draws
contact sheets and glow masks. See docs/research/wynn-spells.md, "The survey".

Needs Python 3 with Pillow and numpy. Every command takes the pack as an extracted folder (see "extract").

  survey.py extract <cached pack zip> <out folder>
      Extracts the obfuscated pack through its central directory (its local headers are zeroed). The game caches the
      pack in <instance>/downloads/<uuid>/<sha1>.
  survey.py map <pack folder> <out.json> [item]
      Maps every custom_model_data threshold of the item (oak_boat) to its model, element count, a geometry signature
      and its textures with their pixel hashes. Takes a few minutes.
  survey.py twins <map.json> <out.json> [<old map.json>]
      Groups textures whose models have the same geometry: the same rig, recoloured. With the map of an older pack,
      marks the textures that are new in this one (pixel hashes that weren't there).
  survey.py find <map.json> <hash or cmd> ...
      Prints the models that use a pixel hash, or the model at a custom_model_data.
  survey.py frames <map.json> <item ID> <cmd or hash> ... [--name <comment>] [--candidate] [--slot <n>]
      Follows each part's flipbook through the map (cmd, cmd + 65536, ...: the server adds 65536 every tick and each
      step is a model with the next frame's texture) and prints a spells.txt line for every frame's pixel hash, for
      the kind's item ID (10128 + kind). A hash stands for the lowest custom_model_data using it. --candidate prefixes
      "? ". Models with two texture slots (base class and reskin) print both unless --slot picks one.
  survey.py report <spells log> <map.json or -> [capture number ...]
      Reads a spell debug log (wynn-photon-spells/spells-<time>.log) and prints each capture: its label (the spell
      cast), the ability-tree nodes Wynntils knew, every part by first-frame custom_model_data with its frames' textures
      from the map (* = drawn in the capture), and a draft survey-table row.
  survey.py variants <map.json> <cmd or hash> ... [--spread <n>]
      The models within <n> (64) custom_model_data of a part, in runs, marking those with the same geometry: where a
      part's reskin and any variants sit in the pack.
  survey.py tree <out.html> <log or log folder> ... [--marks <node-marks.txt>] [--refresh]
      The ability-tree tracker: every class's tree from Wynncraft's API (cached a day next to out.html), checked
      against the logs, as one HTML page: which nodes have had their spell captured while unlocked, which are left.
      See ability_tree.py for the marks file.
  survey.py sheet <pack folder> <map.json> <from cmd> <to cmd> <out.png>
      A contact sheet of the textures of a custom_model_data range, one tile per run of models sharing a texture.
  survey.py mask <pack folder> <texture> <sat from> <sat to> <light from> <light to> <out.png>
      The texture beside the glow a spell kind's cut gives it (white glows), as in wynn_spells.glsl. <texture> is a
      texture path like item/w123 or wynn/spell/meteor_0_a.
"""
import collections
import colorsys
import hashlib
import io
import json
import os
import re
import struct
import sys
import zlib


def extract(src, out):
    data = open(src, 'rb').read()
    eocd = data.rfind(b'PK\x05\x06')
    cd_off = struct.unpack_from('<I', data, eocd + 16)[0]
    p, count = cd_off, 0
    while data[p:p + 4] == b'PK\x01\x02':
        method = struct.unpack_from('<H', data, p + 10)[0]
        csize = struct.unpack_from('<I', data, p + 20)[0]
        nlen, elen, clen = struct.unpack_from('<HHH', data, p + 28)
        off = struct.unpack_from('<I', data, p + 42)[0]
        name = data[p + 46:p + 46 + nlen].decode('utf-8', 'replace')
        p += 46 + nlen + elen + clen
        if name.endswith('/') or '..' in name.split('/'):
            continue
        raw = data[off + 30:off + 30 + csize]
        content = zlib.decompress(raw, -15) if method == 8 else raw
        dst = os.path.join(out, *name.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, 'wb') as f:
            f.write(content)
        count += 1
    print('extracted', count, 'files')


def load_png(path):
    """RGBA image. The pack's PNGs have broken zlib checksums: if Pillow refuses one, rebuild it."""
    from PIL import Image
    try:
        return Image.open(path).convert('RGBA')
    except Exception:
        data = open(path, 'rb').read()

        def chunk(t, d):
            return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)

        p, idat, png = 8, b'', b'\x89PNG\r\n\x1a\n'
        while p < len(data):
            ln, typ = struct.unpack_from('>I4s', data, p)
            body = data[p + 8:p + 8 + ln]
            if typ == b'IDAT':
                idat += body
            elif typ in (b'IHDR', b'PLTE', b'tRNS'):
                png += chunk(typ, body)
            p += 12 + ln
        raw = zlib.decompressobj(-15).decompress(idat[2:])
        png += chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
        return Image.open(io.BytesIO(png)).convert('RGBA')


def texture_file(pack, name):
    ns, path = name.split(':', 1) if ':' in name else ('minecraft', name)
    return os.path.join(pack, 'assets', ns, 'textures', *path.split('/')) + '.png'


def pixel_hash(image):
    """The mod's SpellTags.pixelHash: CRC-32 of every pixel, row by row, as big-endian ARGB (all frames)."""
    rgba = image.tobytes()
    argb = bytearray(len(rgba))
    argb[0::4], argb[1::4], argb[2::4], argb[3::4] = rgba[3::4], rgba[0::4], rgba[1::4], rgba[2::4]
    return '%08x' % (zlib.crc32(bytes(argb)) & 0xffffffff)


def map_item(pack, out, item='oak_boat'):
    mc = os.path.join(pack, 'assets', 'minecraft')
    tree = json.load(open(os.path.join(mc, 'items', item + '.json'), encoding='utf-8'))
    entries = []

    def walk(node):
        if isinstance(node, dict):
            if node.get('type') in ('minecraft:range_dispatch', 'range_dispatch') and 'entries' in node:
                for e in node['entries']:
                    m = e['model']
                    if m.get('type') in ('model', 'minecraft:model'):
                        entries.append((e['threshold'], m['model']))
                    else:
                        walk(m)
            else:
                for v in node.values():
                    walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(tree)
    textures, models = {}, {}

    def texture(name):
        if name not in textures:
            f = texture_file(pack, name)
            if not os.path.exists(f):
                textures[name] = None
            else:
                img = load_png(f)
                textures[name] = {'size': list(img.size), 'hash': pixel_hash(img),
                                  'animated': os.path.exists(f + '.mcmeta')}
        return textures[name]

    def model(name):
        if name not in models:
            ns, path = name.split(':', 1) if ':' in name else ('minecraft', name)
            f = os.path.join(pack, 'assets', ns, 'models', *path.split('/')) + '.json'
            m = json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}
            tex = dict(model(m['parent'])[0]) if 'parent' in m else {}
            tex.update(m.get('textures', {}))
            els = m.get('elements', [])
            # Texture slot names (#0, #1) differ between twins: leave them out of the signature
            geom = hashlib.md5(re.sub(r'"#[^"]*"', '"#T"', json.dumps(els, sort_keys=True)).encode()).hexdigest()[:10]
            models[name] = (tex, len(els), geom)
        return models[name]

    result = []
    for threshold, name in entries:
        tex, elements, geom = model(name)
        texs = {}
        for key, value in tex.items():
            if key != 'particle' and isinstance(value, str) and not value.startswith('#'):
                info = texture(value)
                if info:
                    texs[key] = {'name': value, **info}
        result.append({'cmd': threshold, 'model': name, 'elements': elements, 'geom': geom, 'textures': texs})
    json.dump(result, open(out, 'w', encoding='utf-8', newline='\n'))
    print(len(result), 'models,', len(textures), 'textures')


def twins(map_file, out, old_file=None):
    entries = json.load(open(map_file, encoding='utf-8'))
    old = set()
    if old_file:
        for e in json.load(open(old_file, encoding='utf-8')):
            old.update(t['hash'] for t in e['textures'].values())
    by_texture, info = collections.defaultdict(list), {}
    for e in entries:
        if e['cmd'] >= 65536:  # Higher bits: tinted variants of the low models
            continue
        for t in e['textures'].values():
            by_texture[t['hash']].append(e)
            info[t['hash']] = t
    by_geometry = collections.defaultdict(list)
    for h, es in by_texture.items():
        by_geometry[tuple(sorted(e['geom'] for e in es))].append(h)
    groups = []
    for hashes in by_geometry.values():
        if len(hashes) < 2 or (old_file and all(h in old for h in hashes)):
            continue
        hashes.sort(key=lambda h: min(e['cmd'] for e in by_texture[h]))
        groups.append([{'hash': h, 'name': info[h]['name'], 'size': info[h]['size'], 'animated': info[h]['animated'],
                        'new': bool(old_file) and h not in old,
                        'cmds': sorted(e['cmd'] for e in by_texture[h])} for h in hashes])
    groups.sort(key=lambda g: g[0]['cmds'][0])
    json.dump(groups, open(out, 'w', encoding='utf-8', newline='\n'), indent=1)
    for i, g in enumerate(groups):
        print(f'G{i}: ' + ' | '.join(f"{'*' if t['new'] else ''}{t['hash']} {t['cmds'][0]}-{t['cmds'][-1]} "
                                     f"n{len(t['cmds'])}" for t in g))


def find(map_file, keys):
    entries = json.load(open(map_file, encoding='utf-8'))
    for key in keys:
        for e in entries:
            hashes = [t['hash'] for t in e['textures'].values()]
            if key in hashes or key == str(e['cmd']):
                print(e['cmd'], e['model'], e['elements'], 'elements',
                      ', '.join(f"{t['hash']} {t['name']} {t['size'][0]}x{t['size'][1]}"
                                f"{' animated' if t['animated'] else ''}" for t in e['textures'].values()))


FRAME = 65536  # The server adds this to a flipbook part's custom_model_data every tick


class ModelMap:
    """A map.json, looked up the way the game does: a custom_model_data value picks the model of the highest
    threshold at or below it."""

    def __init__(self, map_file):
        import bisect
        self._bisect = bisect.bisect_right
        self.entries = sorted(json.load(open(map_file, encoding='utf-8')), key=lambda e: e['cmd'])
        self.item = 'oak_boat'  # What "map" maps by default
        self.cmds = [e['cmd'] for e in self.entries]

    def at(self, value):
        i = self._bisect(self.cmds, value) - 1
        return self.entries[i] if i >= 0 else None

    def by_hash(self, h):
        return [e for e in self.entries if any(t['hash'] == h for t in e['textures'].values())]

    def flipbook(self, cmd, limit=64):
        """The models of a part's frames: cmd, cmd + 65536, ... while the pack has a model at exactly that value
        (beyond the last frame, the value falls into some other model's range)."""
        frames = []
        for f in range(limit):
            e = self.at(cmd + f * FRAME)
            if e is None or (f > 0 and e['cmd'] != cmd + f * FRAME):
                break
            frames.append(e)
        return frames


def resolve_cmd(models, key):
    """A custom_model_data number, or a pixel hash's lowest (first-frame) custom_model_data."""
    if re.fullmatch(r'[0-9a-f]{8}', key) and not key.isdigit():
        found = [e['cmd'] for e in models.by_hash(key) if e['cmd'] < FRAME]
        if not found:
            sys.exit(f'no model below {FRAME} uses {key}')
        return min(found)
    return int(key)


def frames(map_file, item_id, keys, comment=None, candidate=False, slot=None):
    """Prints a spells.txt line for every frame of each part's flipbook."""
    models = ModelMap(map_file)
    seen = set()
    for key in keys:
        cmd = resolve_cmd(models, key)
        book = models.flipbook(cmd)
        if not book:
            print(f'# no model at {cmd}')
            continue
        slots = sorted({s for e in book for s in e['textures']})
        print(f'# {comment or "part"} [{cmd}]: {len(book)} frame{"s" if len(book) != 1 else ""} '
              f'({book[0]["cmd"]}, {book[-1]["cmd"]}), texture slots {", ".join(slots)}')
        for s in slots if slot is None else [slot]:
            if len(slots) > 1:
                print(f'# slot {s} (models with several textures draw one per class: base first, reskin second)')
            for n, e in enumerate(book, 1):
                t = e['textures'].get(s)
                if t is None or t['hash'] in seen:
                    continue
                seen.add(t['hash'])
                name = comment or 'part'
                frame = f', frame {n}' if len(book) > 1 else ''
                print(f"{'? ' if candidate else ''}{item_id} pixels {t['hash']}  {name}{frame} ({t['name']}) "
                      f"[{e['cmd']}]")


def variants(map_file, keys, spread=64):
    """Lists the models near a part that share its geometry or its texture size: a guess at the same effect's twins
    (the reskin, and ability-tree variants) within <spread> custom_model_data of it."""
    models = ModelMap(map_file)
    low = [e for e in models.entries if e['cmd'] < FRAME]
    for key in keys:
        cmd = resolve_cmd(models, key)
        base = models.at(cmd)
        print(f"== {cmd}: {base['model']}, {base['elements']} elements, geometry {base['geom']}, "
              + ', '.join(f"{t['hash']} {t['size'][0]}x{t['size'][1]}" for t in base['textures'].values()))
        runs = []
        for e in low:
            if abs(e['cmd'] - cmd) > spread:
                continue
            same = e['geom'] == base['geom']
            key2 = tuple(t['hash'] for t in e['textures'].values())
            if runs and runs[-1][0] == key2 and runs[-1][2] == e['cmd'] - 1:
                runs[-1][2] = e['cmd']
                runs[-1][3] += 1
                runs[-1][5] += same
            else:
                runs.append([key2, e['cmd'], e['cmd'], 1, e, int(same)])
        for key2, a, b, n, e, same in runs:
            frames_ = len(models.flipbook(a))
            mark = '>' if a <= cmd <= b else ' '
            span = f'{a}' if a == b else f'{a}-{b}'
            note = f'{same} same geometry' if same else ''
            print(f"{mark} {span:11} {n:2} model{'s' if n != 1 else ' '}, {frames_:2} frame{'s' if frames_ != 1 else ' '} "
                  f"{note:17} "
                  + ', '.join(f"{t['hash']} {t['size'][0]}x{t['size'][1]}{' anim' if t['animated'] else ''}"
                              for t in e['textures'].values()))


def _strip_balanced(text, key):
    """The text without `key[...]` (bracket-balanced), so a rider's data doesn't pass for the entity's own."""
    i = text.find(key)
    while i >= 0:
        depth, j = 0, i + len(key) - 1
        while j < len(text):
            depth += {'[': 1, ']': -1}.get(text[j], 0)
            j += 1
            if depth == 0:
                break
        text = text[:i] + text[j:]
        i = text.find(key)
    return text


LOG_LINE = re.compile(r'\[c(\d+) \+(\d+)\] (.*)')


def _model_of(rest):
    """(item, custom_model_data) of a log line's entity, or (None, None). Prefers the " item=... cmd=..." the debug
    build puts up front; older logs only have the data, which may be cut short, and a rider's comes first."""
    m = re.search(r' (?:item=(\S+) )?cmd=(\d+)', rest[:200])
    if m:
        return m.group(1) or 'oak_boat', int(m.group(2))
    data = _strip_balanced(rest, 'Passengers:[')
    m = re.search(r'custom_model_data":\{[^}]*?floats:\[(-?[\d.]+)f', data)
    if not m:
        return None, None
    item = re.search(r'count:\d+,id:"(?:minecraft:)?([^"]+)"', data[m.end():])
    return (item.group(1) if item else 'oak_boat'), int(float(m.group(1)))


def report(log_file, map_file, wanted=()):
    """Reads a spell debug log and prints, per capture, its parts (by first-frame custom_model_data), their frames'
    pixel hashes from the map, the textures actually drawn, and a draft survey-table row."""
    models = ModelMap(map_file) if map_file and map_file != '-' else None
    caps = collections.OrderedDict()
    for line in open(log_file, encoding='utf-8', errors='replace'):
        m = LOG_LINE.match(line.rstrip('\n'))
        if not m:
            continue
        c, t, rest = m.group(1), int(m.group(2)), m.group(3)
        if wanted and c not in wanted:
            continue
        d = caps.setdefault(c, {'label': '', 'ticks': None, 'nodes': None, 'casts': [], 'ents': {},
                                'frames': collections.defaultdict(set), 'tex': collections.OrderedDict()})
        mm = re.match(r'capture \d+ started: (.*), player at', rest)
        if mm:
            d['label'] = mm.group(1)
        mm = re.match(r'capture \d+ ended after (\d+) ticks: (.*), (\d+) entities, (\d+) textures', rest)
        if mm:
            d['ticks'], d['label'] = int(mm.group(1)), mm.group(2)
        mm = re.match(r'cast (.*)', rest)
        if mm:
            d['casts'].append((t, mm.group(1)))
        mm = re.match(r'ability tree: (.*)', rest)
        if mm:
            d['nodes'] = mm.group(1)
        mm = re.match(r'new #(\d+) (\S+) at (\S+) (\S+) (\S+)', rest)
        if mm:
            item, cmd = _model_of(rest)
            data = _strip_balanced(rest, 'Passengers:[')
            scale = re.search(r'scale:\[([^\]]*)\]', data)
            bb = re.search(r'billboard:"(\w+)"', data)
            d['ents'][mm.group(1)] = {'type': mm.group(2), 't0': t, 't1': None, 'item': item, 'cmd': cmd,
                                      'scale': scale.group(1).replace('f', '') if scale else '',
                                      'billboard': bb.group(1) if bb else ''}
            if cmd is not None:
                d['frames'][item, cmd % FRAME].add(cmd // FRAME)
        mm = re.match(r'change #(\d+)', rest)
        if mm and ('custom_model_data' in rest or ' cmd=' in rest[:200]):
            item, cmd = _model_of(rest)
            if cmd is None:
                pass
            elif mm.group(1) in d['ents'] and d['ents'][mm.group(1)]['cmd'] is not None:
                e = d['ents'][mm.group(1)]
                d['frames'][e['item'], e['cmd'] % FRAME].add((cmd - e['cmd'] % FRAME) // FRAME)
            else:
                d['frames'][item, cmd % FRAME].add(cmd // FRAME)
        mm = re.match(r'gone #(\d+)', rest)
        if mm and mm.group(1) in d['ents']:
            d['ents'][mm.group(1)]['t1'] = t
        mm = re.match(r'texture (\S+) (\S+)( animated)? quads=\d+ .*pixels=(\w+) spell=(.*)', rest)
        if mm:
            d['tex'].setdefault(mm.group(4), (t, mm.group(1), mm.group(2), bool(mm.group(3)), mm.group(5)))

    for c, d in caps.items():
        ticks = d['ticks']
        print(f"== c{c}: {d['label'] or '(unnamed)'}, "
              f"{'%d ticks (%.1f s)' % (ticks, ticks / 20) if ticks is not None else 'not ended in this log'}")
        if d['nodes']:
            print(f"   ability tree: {d['nodes']}")
        for t, cast in d['casts']:
            print(f'   +{t} cast {cast}')
        drawn = set(d['tex'])
        parts = collections.defaultdict(list)
        for e in d['ents'].values():
            if e['cmd'] is not None:
                parts[e['item'], e['cmd'] % FRAME].append(e)

        def first_hashes(item, base):
            e = models.at(base) if models and item == models.item else None
            return tuple(sorted(t['hash'] for t in e['textures'].values())) if e else None

        # Rigs: consecutive models of one item drawn with the same texture and the same frame steps
        rigs = []
        for item, base in sorted(parts, key=lambda k: (k[0] or '', k[1])):
            key = (item, first_hashes(item, base), tuple(sorted(d['frames'][item, base])))
            if rigs and rigs[-1]['key'] == key and rigs[-1]['bases'][-1] == base - 1 and key[1] is not None:
                rigs[-1]['bases'].append(base)
            else:
                rigs.append({'key': key, 'bases': [base]})
        cells = []
        for rig in rigs:
            item, _, steps = rig['key']
            bases = rig['bases']
            es = [e for b in bases for e in parts[item, b]]
            life = [(e['t1'] if e['t1'] is not None else (ticks or e['t0'])) - e['t0'] for e in es]
            span = f'{bases[0]}' if len(bases) == 1 else f'{bases[0]}-{bases[-1]} ({len(bases)} models)'
            print(f"   {item} {span}: {len(es)} part{'s' if len(es) != 1 else ''}, frame steps {_ranges(list(steps))}, "
                  f"appear +{min(e['t0'] for e in es)}..+{max(e['t0'] for e in es)}, live {min(life)}-{max(life)} "
                  f"ticks, scale [{es[0]['scale']}], billboard {es[0]['billboard'] or '-'}")
            hashes = []
            if models and item == models.item:
                for f in steps:
                    texs = {}
                    for b in bases:
                        e = models.at(b + f * FRAME)
                        if e is not None and e['cmd'] == b + f * FRAME:
                            for x in e['textures'].values():
                                texs.setdefault(x['hash'], x)
                    if not texs:
                        print(f"      frame {f + 1} [{bases[0] + f * FRAME}]: no model of its own in the map")
                        continue
                    use = [h for h in texs if h in drawn] or list(texs)
                    hashes += [h for h in use if h not in hashes]
                    print(f"      frame {f + 1} [{bases[0] + f * FRAME}]: "
                          + ', '.join(f"{h}{'*' if h in drawn else ''} {x['name']} {x['size'][0]}x{x['size'][1]}"
                                      for h, x in texs.items()))
                book = len(models.flipbook(bases[0]))
                if book > len(steps):
                    print(f"      the pack has {book} frames (survey.py frames ... {bases[0]})")
            shown = ', '.join(f'`{h}`' for h in hashes[:8]) + (', ...' if len(hashes) > 8 else '')
            what = f'rig of {len(bases)} models {bases[0]}-{bases[-1]}' if len(bases) > 1 else f'1 model {bases[0]}'
            cells.append(f"{len(es)}x {what}" + (f', {len(steps)} frames' if len(steps) > 1 else '')
                         + (f' ({shown})' if shown else '') + ('' if item == 'oak_boat' else f' [{item}]'))
        if d['tex']:
            print('   textures drawn (* above):')
            for h, (t, name, size, anim, spell) in d['tex'].items():
                print(f"      +{t} {h} {name} {size}{' animated' if anim else ''} spell={spell}")
        spell = re.sub(r' \(.*', '', d['label']) if d['label'] and not d['label'].startswith('auto') else '?'
        dur = f"{ticks / 20:.1f} s" if ticks is not None else '?'
        print(f"   | {spell} | {'; '.join(cells) or 'no models'} | {len(d['ents'])} entities, {dur} |")
        print()


def _ranges(values):
    out, start = [], None
    for i, v in enumerate(values):
        if start is None:
            start = v
        if i + 1 == len(values) or values[i + 1] != v + 1:
            out.append(str(start) if start == v else f'{start}-{v}')
            start = None
    return ', '.join(out) or '-'


def first_frame(pack, name):
    f = texture_file(pack, name)
    img = load_png(f)
    w, h = img.size
    if os.path.exists(f + '.mcmeta') and h > w:
        img = img.crop((0, 0, w, w))
    box = img.getbbox()
    return img.crop(box) if box else img


def sheet(pack, map_file, lo, hi, out, tile=120, cols=10):
    from PIL import Image, ImageDraw
    runs = []
    for e in json.load(open(map_file, encoding='utf-8')):
        if not lo <= e['cmd'] <= hi:
            continue
        key = tuple(sorted(t['name'] for t in e['textures'].values()))
        if runs and runs[-1][0] == key and runs[-1][2] == e['cmd'] - 1:
            runs[-1][2] = e['cmd']
        else:
            runs.append([key, e['cmd'], e['cmd']])
    rows = (len(runs) + cols - 1) // cols
    img = Image.new('RGB', (cols * tile, rows * (tile + 14)), (30, 30, 30))
    draw = ImageDraw.Draw(img)
    for i, (key, a, b) in enumerate(runs):
        x, y = (i % cols) * tile, (i // cols) * (tile + 14)
        for j, name in enumerate(key[:2]):
            t = first_frame(pack, name)
            size = tile // len(key[:2]) - 2
            scale = size / max(t.size)
            t = t.resize((max(1, int(t.size[0] * scale)), max(1, int(t.size[1] * scale))), Image.NEAREST)
            bg = Image.new('RGB', t.size, (60, 60, 60))
            bg.paste(t, (0, 0), t)
            img.paste(bg, (x + 1 + j * (tile // 2), y + 1))
        draw.text((x + 2, y + tile), f'{a}-{b}', fill=(255, 255, 0))
    img.save(out)
    print(len(runs), 'runs')


def mask(pack, name, s0, s1, l0, l1, out):
    import numpy as np
    from PIL import Image
    t = first_frame(pack, name)
    a = np.asarray(t) / 255.0
    mx, mn = a[..., :3].max(-1), a[..., :3].min(-1)
    light = (mx + mn) / 2
    sat = np.where(mx == mn, 0, (mx - mn) / (1 - np.abs(2 * light - 1) + 1e-9))

    def step(e0, e1, x):
        return np.clip((x - e0) / (e1 - e0), 0, 1) if e1 > e0 else (x >= e0).astype(float)

    glow = step(s0, s1, sat) * step(l0, l1, light)
    opaque = a[..., 3:4] > 0.5
    right = Image.fromarray((np.stack([glow] * 3, -1) * 255 * opaque + (~opaque) * 60).astype('uint8'))
    left = Image.new('RGB', t.size, (60, 60, 60))
    left.paste(t, (0, 0), t)
    w, h = t.size
    both = Image.new('RGB', (2 * w + 2, h), (255, 0, 0))
    both.paste(left, (0, 0))
    both.paste(right, (w + 2, 0))
    scale = max(1, 384 // max(w, h))
    both.resize((both.size[0] * scale, h * scale), Image.NEAREST).save(out)


def _options(args, known):
    """Splits --options (those in known; True means it takes a value) from positional arguments."""
    opts, pos, i = {}, [], 0
    while i < len(args):
        if args[i] in known:
            opts[args[i]] = args[i + 1] if known[args[i]] else True
            i += 2 if known[args[i]] else 1
        else:
            pos.append(args[i])
            i += 1
    return opts, pos


def main(args):
    if not args:
        print(__doc__)
        return
    command, rest = args[0], args[1:]
    if command == 'extract':
        extract(*rest)
    elif command == 'map':
        map_item(*rest)
    elif command == 'twins':
        twins(*rest)
    elif command == 'find':
        find(rest[0], rest[1:])
    elif command == 'frames':
        opts, pos = _options(rest, {'--name': True, '--candidate': False, '--slot': True})
        frames(pos[0], pos[1], pos[2:], opts.get('--name'), '--candidate' in opts, opts.get('--slot'))
    elif command == 'report':
        report(rest[0], rest[1], set(rest[2:]))
    elif command == 'variants':
        opts, pos = _options(rest, {'--spread': True})
        variants(pos[0], pos[1:], int(opts.get('--spread', 64)))
    elif command == 'tree':
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -P leaves the script's folder out
        import ability_tree
        opts, pos = _options(rest, {'--marks': True, '--refresh': False})
        ability_tree.build(pos[0], pos[1:], opts.get('--marks'), refresh='--refresh' in opts)
    elif command == 'sheet':
        sheet(rest[0], rest[1], int(rest[2]), int(rest[3]), rest[4])
    elif command == 'mask':
        mask(rest[0], rest[1], *map(float, rest[2:6]), rest[6])
    else:
        print(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
