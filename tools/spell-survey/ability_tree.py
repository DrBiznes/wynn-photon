"""The ability-tree tracker: which nodes the spell captures have covered, and which are left (`survey.py tree`).

Reads every class's tree from Wynncraft's public API (cached for a day), and the spell debug logs, in which the debug
build names each capture after the spell and lists the ability tree's unlocked nodes as Wynntils knows them. A node is
covered when its spell was cast while it was unlocked. Writes one self-contained HTML page with a tab per class: the
tree laid out as in game, page by page, and a list of the nodes still to capture.

Marks: a file `node-marks.txt` (next to the logs, or given with --marks) overrides what the logs say, one node a line:

  <class> <node name> = <done | none | skip> [comment]

  done   captured, whatever the logs say
  none   checked: it changes nothing a spell light could use (numbers, sounds, particles)
  skip   leave it out for now
"""
import glob
import html
import json
import os
import re
import time
import urllib.request

CLASSES = ['warrior', 'archer', 'mage', 'assassin', 'shaman']
RESKINS = {'warrior': 'Knight', 'archer': 'Hunter', 'mage': 'Dark Wizard', 'assassin': 'Ninja', 'shaman': 'Skyseer'}
BY_NAME = {**{c.capitalize(): c for c in CLASSES}, **{r: c for c, r in RESKINS.items()}}
API = 'https://api.wynncraft.com/v3/ability/tree/'
CACHE_SECONDS = 24 * 3600


def _plain(text):
    text = html.unescape(re.sub(r'<[^>]+>', '', text.replace('</br>', '\n')))
    text = re.sub('[\ue000-\uf8ff]', '', text)  # Wynncraft's icon glyphs
    return re.sub(r' *\n *', '\n', re.sub(r'[ \t]+', ' ', text)).strip()


def _key(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())


def load_trees(cache, refresh=False):
    os.makedirs(cache, exist_ok=True)
    trees = {}
    for c in CLASSES:
        path = os.path.join(cache, c + '.json')
        if refresh or not os.path.exists(path) or time.time() - os.path.getmtime(path) > CACHE_SECONDS:
            request = urllib.request.Request(API + c, headers={'User-Agent': 'wynn-photon-spell-survey'})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    data = response.read()
                json.loads(data)
                with open(path, 'wb') as f:
                    f.write(data)
            except Exception as e:  # Offline: an old copy will do
                if not os.path.exists(path):
                    raise SystemExit(f'could not fetch the {c} tree ({e}) and there is no cached copy in {cache}')
                print(f'could not refresh the {c} tree ({e}); using the cached copy')
        trees[c] = json.load(open(path, encoding='utf-8'))
    return trees


def nodes_of(tree, cls):
    nodes = []
    for page in tree['pages'].values():
        for node_id, v in page.items():
            kind = v['icon']['value']['name'].replace('abilityTree.', '')
            nodes.append({'id': node_id, 'name': _plain(v['name']), 'page': int(v['page']),
                          'x': v['coordinates']['x'], 'y': v['coordinates']['y'],
                          'kind': kind, 'text': _plain(' '.join(v['description'])),
                          'archetype': ((v.get('requirements') or {}).get('ARCHETYPE') or {}).get('name'),
                          'requires': (v.get('requirements') or {}).get('NODE') or [], 'links': [l for l in v.get('links') or [] if l]})
    spells = [n['name'] for n in nodes if n['kind'] == 'node' + cls.capitalize()]
    for n in nodes:
        n['colour'], n['priority'] = _colour(n['kind'], cls)
        if n['name'] in spells:
            n['spell'], n['spellNode'] = n['name'], True
            continue
        n['spellNode'] = False
        counts = {s: (n['name'] + ' ' + n['text']).count(s) for s in spells + ['Main Attack']}
        best = max(counts, key=counts.get)
        n['spell'] = best if counts[best] else None
        n['statNode'] = n['kind'] == 'nodeWhite' or n['name'].startswith('Cheaper ')
    archetypes = {k: _plain(v['name']) for k, v in tree.get('archetypes', {}).items()}
    return nodes, spells, archetypes


# A node's colour in the tree, and the order to capture them in: red nodes and the archetype ultimates change spells
# the most, then yellow, purple and blue. White nodes are stats and costs: they never change a spell's models, so
# there is nothing of them to capture. The class's own colour is its four base spells.
COLOURS = {'nodeRed': ('red', 1), 'nodeYellow': ('yellow', 2), 'nodePurple': ('purple', 3), 'nodeBlue': ('blue', 4),
           'nodeWhite': ('white', 9)}


def _colour(kind, cls):
    if kind == 'node' + cls.capitalize():
        return 'spell', 0
    if kind.startswith('ultimate'):
        return 'ultimate', 1
    return COLOURS.get(kind, ('other', 5))


CAST = re.compile(r'cast (.+?)(?: \((?:names this capture|the same cast, reported again)\))?$')


def _parse_cast(text):
    """(spell, class, variant) from a cast line or label: "Meteor (-50 mana) (as Dark Wizard (reskin))" or the older
    "Meteor as Mage (base)"."""
    who = re.search(r'as ([A-Z][A-Za-z ]*?) \((base|reskin)\)', text)
    spell = re.split(r' \(| as ', text, 1)[0].strip()
    cls = BY_NAME.get(who.group(1)) if who else None
    variant = None
    if who and cls:
        variant = who.group(1)
    return spell, cls, variant


def read_logs(paths):
    """Every cast seen in the logs: (log, capture, spell, class, variant, unlocked node keys or None)."""
    files = []
    for p in paths:
        files += sorted(glob.glob(os.path.join(p, 'spells-*.log'))) if os.path.isdir(p) else [p]
    casts = []
    for f in files:
        open_caps = {}
        for line in open(f, encoding='utf-8', errors='replace'):
            m = re.match(r'\[c(\d+) \+\d+\] (cast |ability tree: |capture \d+ ended)', line)
            if not m:
                continue
            cap, rest = m.group(1), line.rstrip('\n').split('] ', 1)[1]
            entry = open_caps.setdefault(cap, {'casts': [], 'nodes': None})
            if rest.startswith('ability tree: '):
                body = rest[len('ability tree: '):]
                nm = re.match(r'\d+ nodes: (.*)', body)
                entry['nodes'] = {_key(n) for n in nm.group(1).split('; ')} if nm else None
            elif rest.startswith('cast '):
                cm = CAST.match(rest)
                if cm:
                    entry['casts'].append(_parse_cast(cm.group(1)))
            else:
                for spell, cls, variant in entry['casts']:
                    casts.append((os.path.basename(f), cap, spell, cls, variant, entry['nodes']))
                del open_caps[cap]
        for cap, entry in open_caps.items():  # Captures the log ended in
            for spell, cls, variant in entry['casts']:
                casts.append((os.path.basename(f), cap, spell, cls, variant, entry['nodes']))
    return files, casts


def read_marks(path):
    marks = {}
    if path and os.path.exists(path):
        for line in open(path, encoding='utf-8'):
            line = line.strip()
            m = re.match(r'(\w+) (.+?) = (done|none|skip)\b ?(.*)', line)
            if m and not line.startswith('#'):
                marks[m.group(1).lower(), _key(m.group(2))] = (m.group(3), m.group(4))
    return marks


def build(out, logs, marks_path=None, cache=None, refresh=False):
    cache = cache or os.path.join(os.path.dirname(os.path.abspath(out)), 'ability-trees')
    trees = load_trees(cache, refresh)
    files, casts = read_logs(logs)
    if marks_path is None:
        for p in logs:
            candidate = os.path.join(p if os.path.isdir(p) else os.path.dirname(p), 'node-marks.txt')
            if os.path.exists(candidate):
                marks_path = candidate
                break
    marks = read_marks(marks_path)
    classes = []
    for c in CLASSES:
        nodes, spells, archetypes = nodes_of(trees[c], c)
        spell_class = {s: c for s in spells}
        mine = []
        for log, cap, spell, cls, variant, unlocked in casts:
            cls = cls or spell_class.get(spell)
            if cls == c:
                mine.append((log, cap, spell, variant, unlocked))
        for n in nodes:
            key = _key(n['name'])
            hits, seen = [], []
            for log, cap, spell, variant, unlocked in mine:
                if n['spellNode'] and spell == n['name']:
                    hits.append((log, cap, variant))
                elif unlocked is not None and key in unlocked:
                    (hits if n['spell'] and spell == n['spell'] else seen).append((log, cap, variant))
            n['captures'] = list(dict.fromkeys(f'{log} c{cap}' + (f' ({v})' if v else '') for log, cap, v in hits))
            n['variants'] = sorted({v for _, _, v in hits if v})
            n['seenWith'] = list(dict.fromkeys(f'{log} c{cap}' for log, cap, _ in seen))[:20]
            mark = marks.get((c, key))
            if mark:
                n['state'], n['note'] = mark
            elif hits:
                n['state'] = 'captured'
            elif n.get('statNode'):
                n['state'] = 'stat'
            elif seen:
                n['state'] = 'unlocked' if n['spell'] else 'check'
            else:
                n['state'] = 'todo'
        classes.append({'id': c, 'name': c.capitalize(), 'reskin': RESKINS[c], 'spells': spells,
                        'archetypes': archetypes, 'nodes': nodes, 'casts': len(mine),
                        'withTree': sum(1 for m in mine if m[4] is not None)})
    data = {'generated': time.strftime('%Y-%m-%d %H:%M'), 'logs': [os.path.basename(f) for f in files],
            'marks': os.path.basename(marks_path) if marks_path and os.path.exists(marks_path) else None,
            'classes': classes}
    page = PAGE.replace('/*DATA*/null', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(page)
    for cl in classes:
        states = {}
        for n in cl['nodes']:
            states[n['state']] = states.get(n['state'], 0) + 1
        print(f"{cl['name']:9} {cl['casts']:4} casts ({cl['withTree']} with the tree): "
              + ', '.join(f'{k} {v}' for k, v in sorted(states.items())))
    print('wrote', out)


PAGE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Spell Capture Tracker</title>
<style>
:root {
  --bg: #f6f5f2; --panel: #ffffff; --text: #1d1d1b; --muted: #6b6a66; --line: #dddbd5;
  --todo: #ffffff; --todo-line: #b9b6ae; --captured: #2f8f5b; --unlocked: #d99a1e; --stat: #e9e7e2;
  --none: #9a978f; --skip: #c9c6bf; --done: #2f8f5b; --accent: #3a63c9;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    --bg: #161615; --panel: #1f1f1d; --text: #ecebe7; --muted: #9c9a94; --line: #34332f;
    --todo: #262624; --todo-line: #5d5b55; --captured: #3fae72; --unlocked: #e0a73a; --stat: #2b2a28;
    --none: #6f6d67; --skip: #4a4945; --done: #3fae72; --accent: #7b9cf0;
  }
}
:root[data-theme="dark"] {
  --bg: #161615; --panel: #1f1f1d; --text: #ecebe7; --muted: #9c9a94; --line: #34332f;
  --todo: #262624; --todo-line: #5d5b55; --captured: #3fae72; --unlocked: #e0a73a; --stat: #2b2a28;
  --none: #6f6d67; --skip: #4a4945; --done: #3fae72; --accent: #7b9cf0;
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--text); font: 14px/1.45 system-ui, sans-serif; }
main { max-width: 1180px; margin: 0 auto; padding: 20px 16px 48px; }
h1 { font-size: 20px; margin: 0 0 4px; }
.sub { color: var(--muted); font-size: 12px; margin-bottom: 16px; }
.tabs { display: flex; gap: 6px; flex-wrap: wrap; margin-bottom: 14px; }
.tabs button { border: 1px solid var(--line); background: var(--panel); color: var(--text); padding: 6px 12px;
  border-radius: 6px; cursor: pointer; font: inherit; }
.tabs button[aria-selected="true"] { border-color: var(--accent); box-shadow: inset 0 -2px 0 var(--accent); }
.summary { display: flex; gap: 14px; flex-wrap: wrap; margin-bottom: 12px; font-size: 13px; }
.summary span b { font-variant-numeric: tabular-nums; }
.legend { display: flex; gap: 12px; flex-wrap: wrap; font-size: 12px; color: var(--muted); margin-bottom: 14px; }
.legend i { display: inline-block; width: 11px; height: 11px; border-radius: 3px; vertical-align: -1px;
  margin-right: 4px; border: 1px solid var(--todo-line); }
.pages { display: grid; grid-template-columns: repeat(auto-fill, minmax(250px, 1fr)); gap: 10px; }
.page { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 8px; }
.page h3 { margin: 0 0 6px; font-size: 12px; color: var(--muted); font-weight: 600; }
.grid { display: grid; grid-template-columns: repeat(9, 1fr); gap: 3px; }
.cell { aspect-ratio: 1; border-radius: 4px; border: 1px solid transparent; position: relative; cursor: pointer;
  font-size: 9px; display: flex; align-items: center; justify-content: center; overflow: hidden; }
.cell.empty { cursor: default; }
.cell.todo { background: var(--todo); border-color: var(--todo-line); }
.cell.captured, .cell.done { background: var(--captured); }
.cell.unlocked { background: var(--unlocked); }
.cell.check { background: var(--unlocked); background-image: repeating-linear-gradient(45deg, transparent 0 3px, var(--panel) 3px 5px); }
.cell.stat { background: var(--stat); border-color: var(--line); }
.cell.none { background: var(--none); }
.cell.skip { background: var(--skip); }
.cell.spellnode { outline: 2px solid var(--accent); outline-offset: -2px; }
.cell.sel { box-shadow: 0 0 0 2px var(--text); }
.cell .tier { position: absolute; left: 0; right: 0; bottom: 0; height: 4px; }
.tier-red { background: #d64541; } .tier-ultimate { background: repeating-linear-gradient(90deg, #d64541 0 4px, #f0b429 4px 8px); }
.tier-yellow { background: #e6b422; } .tier-purple { background: #9b59b6; } .tier-blue { background: #3b82d6; }
.tier-white { background: #bdb9b0; } .tier-spell { background: var(--accent); } .tier-other { background: var(--muted); }
.swatch { display: inline-block; width: 10px; height: 10px; border-radius: 2px; vertical-align: -1px; margin-right: 5px; }
.cell .dot { width: 5px; height: 5px; border-radius: 50%; position: absolute; top: 2px; right: 2px; }
.detail { background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: 12px 14px;
  margin: 14px 0; min-height: 64px; }
.detail h2 { font-size: 16px; margin: 0 0 4px; }
.detail .meta { color: var(--muted); font-size: 12px; margin-bottom: 6px; }
.detail pre { white-space: pre-wrap; font: 12px/1.45 ui-monospace, Consolas, monospace; margin: 6px 0;
  color: var(--muted); }
.detail code { font-size: 12px; }
table { width: 100%; border-collapse: collapse; background: var(--panel); border: 1px solid var(--line);
  border-radius: 8px; overflow: hidden; font-size: 13px; }
th, td { text-align: left; padding: 6px 10px; border-bottom: 1px solid var(--line); vertical-align: top; }
th { font-size: 12px; color: var(--muted); font-weight: 600; }
tr.row { cursor: pointer; }
tr.row:hover td { background: color-mix(in srgb, var(--accent) 8%, transparent); }
.pill { display: inline-block; padding: 1px 7px; border-radius: 10px; font-size: 11px; color: #fff; }
.pill.todo { background: var(--todo-line); } .pill.unlocked, .pill.check { background: var(--unlocked); }
.pill.captured, .pill.done { background: var(--captured); } .pill.stat { background: var(--none); }
.pill.none { background: var(--none); } .pill.skip { background: var(--skip); color: var(--text); }
.filters { display: flex; gap: 12px; flex-wrap: wrap; margin: 18px 0 8px; font-size: 13px; align-items: center; }
.filters h2 { font-size: 15px; margin: 0 8px 0 0; }
.wrap { overflow-x: auto; }
</style>
</head>
<body>
<main>
  <h1>Spell capture tracker</h1>
  <div class="sub" id="sub"></div>
  <div class="tabs" role="tablist" id="tabs"></div>
  <div class="summary" id="summary"></div>
  <div class="legend">
    <span><i style="background:var(--captured);border-color:transparent"></i>captured (its spell cast while unlocked)</span>
    <span><i style="background:var(--unlocked);border-color:transparent"></i>unlocked in a capture, its spell not cast</span>
    <span><i style="background:var(--unlocked);background-image:repeating-linear-gradient(45deg,transparent 0 3px,var(--panel) 3px 5px);border-color:transparent"></i>unlocked in a capture, names no spell: check and mark</span>
    <span><i style="background:var(--todo)"></i>to do</span>
    <span><i style="background:var(--stat)"></i>white or cost node: no model changes, nothing to capture</span>
    <span><i style="background:var(--none);border-color:transparent"></i>marked none</span>
    <span><i style="background:var(--skip);border-color:transparent"></i>marked skip</span>
    <span><i style="background:transparent;outline:2px solid var(--accent);outline-offset:-2px;border:0"></i>spell node</span>
  </div>
  <div class="legend">
    <span>Node colour, the bar along a node's bottom, is the capture order:</span>
    <span><i class="tier-red" style="border:0"></i>red</span>
    <span><i class="tier-ultimate" style="border:0"></i>archetype ultimate</span>
    <span><i class="tier-yellow" style="border:0"></i>yellow</span>
    <span><i class="tier-purple" style="border:0"></i>purple</span>
    <span><i class="tier-blue" style="border:0"></i>blue</span>
    <span><i class="tier-white" style="border:0"></i>white: stats and costs, never change a spell's models, nothing to capture</span>
  </div>
  <div class="pages" id="pages"></div>
  <div class="detail" id="detail"><span class="sub">Click a node for its description and captures.</span></div>
  <div class="filters">
    <h2>Nodes left</h2>
    <label><input type="checkbox" id="showStat"> include stat and cost nodes</label>
    <label><input type="checkbox" id="showDone"> include captured and marked</label>
  </div>
  <div class="wrap"><table><thead><tr><th>Node</th><th>Colour</th><th>Spell</th><th>Page</th><th>State</th><th>Captures</th></tr></thead>
  <tbody id="rows"></tbody></table></div>
</main>
<script>
const DATA = /*DATA*/null;
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const stateName = {captured:'captured', done:'done', unlocked:'unlocked, spell not cast', check:'unlocked, names no spell: check', todo:'to do', stat:'white or cost: no model changes', none:'none', skip:'skip'};
const colourName = {red:'red', ultimate:'ultimate', yellow:'yellow', purple:'purple', blue:'blue', white:'white', spell:'base spell', other:'other'};
const swatch = n => `<span class="swatch tier-${n.colour}"></span>${colourName[n.colour]}`;
let current = 0, selected = null;
function load(key, fallback) { try { const v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); } catch (e) { return fallback; } }
function save(key, v) { try { localStorage.setItem(key, JSON.stringify(v)); } catch (e) {} }
current = Math.min(load('tab', 0), DATA.classes.length - 1);
document.getElementById('showStat').checked = load('showStat', false);
document.getElementById('showDone').checked = load('showDone', false);
document.getElementById('sub').textContent = `Generated ${DATA.generated} from ${DATA.logs.length} log${DATA.logs.length === 1 ? '' : 's'}` +
  (DATA.marks ? `, marks from ${DATA.marks}` : ', no node-marks.txt') + '. Trees from the Wynncraft API.';
function render() {
  const cl = DATA.classes[current];
  document.getElementById('tabs').innerHTML = DATA.classes.map((c, i) => {
    const left = c.nodes.filter(n => ['todo', 'unlocked', 'check'].includes(n.state)).length;
    return `<button role="tab" aria-selected="${i === current}" data-i="${i}">${c.name} / ${c.reskin} <span style="color:var(--muted)">${left}</span></button>`;
  }).join('');
  const count = s => cl.nodes.filter(n => s.includes(n.state)).length;
  document.getElementById('summary').innerHTML =
    `<span><b>${count(['captured','done'])}</b> captured</span><span><b>${count(['unlocked'])}</b> unlocked, not cast</span><span><b>${count(['check'])}</b> to check</span>` +
    `<span><b>${count(['todo'])}</b> to do</span><span><b>${count(['stat','none','skip'])}</b> stat, none or skipped</span>` +
    `<span>left: ${['red','ultimate','yellow','purple','blue'].map(c => `<b>${cl.nodes.filter(n => n.colour === c && ['todo','unlocked','check'].includes(n.state)).length}</b> ${c}`).join(', ')}</span>` +
    `<span style="color:var(--muted)">${cl.casts} casts in the logs, ${cl.withTree} with the ability tree · spells: ${cl.spells.join(', ')}</span>`;
  const byPage = {};
  cl.nodes.forEach((n, i) => { (byPage[n.page] = byPage[n.page] || {})[n.x + ',' + n.y] = i; });
  let pages = '';
  for (let p = 1; p <= 9; p++) {
    let cells = '';
    for (let y = 1; y <= 6; y++) for (let x = 1; x <= 9; x++) {
      const i = (byPage[p] || {})[x + ',' + y];
      if (i === undefined) { cells += '<div class="cell empty"></div>'; continue; }
      const n = cl.nodes[i];
      cells += `<div class="cell ${n.state}${n.spellNode ? ' spellnode' : ''}${selected === i ? ' sel' : ''}" data-n="${i}" title="${esc(n.name)}, ${colourName[n.colour]} (${stateName[n.state]})"><span class="tier tier-${n.colour}"></span></div>`;
    }
    pages += `<div class="page"><h3>Page ${p}</h3><div class="grid">${cells}</div></div>`;
  }
  document.getElementById('pages').innerHTML = pages;
  const showStat = document.getElementById('showStat').checked, showDone = document.getElementById('showDone').checked;
  const order = {check: 0, unlocked: 0.5, todo: 1, stat: 2, skip: 3, none: 4, captured: 5, done: 6};
  const rows = cl.nodes.map((n, i) => [n, i])
    .filter(([n]) => (showStat || !['stat','none','skip'].includes(n.state)) && (showDone || !['captured','done'].includes(n.state)))
    .sort((a, b) => (order[a[0].state] >= 2) - (order[b[0].state] >= 2) || a[0].priority - b[0].priority
      || order[a[0].state] - order[b[0].state] || (!a[0].spell - !b[0].spell) || (a[0].spell || '').localeCompare(b[0].spell || '') || a[0].page - b[0].page);
  document.getElementById('rows').innerHTML = rows.map(([n, i]) =>
    `<tr class="row" data-n="${i}"><td>${esc(n.name)}${n.archetype ? ` <span style="color:var(--muted)">· ${esc(cl.archetypes[n.archetype] || n.archetype)}</span>` : ''}</td>` +
    `<td>${swatch(n)}</td><td>${esc(n.spell || '-')}</td><td>${n.page}</td><td><span class="pill ${n.state}">${stateName[n.state]}</span></td>` +
    `<td>${n.variants.length ? esc(n.variants.join(', ')) : n.captures.length ? n.captures.length : ''}</td></tr>`).join('') ||
    '<tr><td colspan="6" style="color:var(--muted)">Nothing left with these filters.</td></tr>';
  showDetail();
}
function showDetail() {
  const el = document.getElementById('detail'), cl = DATA.classes[current];
  if (selected === null || !cl.nodes[selected]) { el.innerHTML = '<span class="sub">Click a node for its description and captures.</span>'; return; }
  const n = cl.nodes[selected];
  const caps = n.captures.length ? n.captures.map(esc).join('<br>') : 'none yet';
  el.innerHTML = `<h2>${esc(n.name)}</h2><div class="meta">${cl.name} · ${swatch(n)} node · page ${n.page} · ${esc(n.spell ? 'modifies ' + n.spell : 'no spell named')}` +
    `${n.archetype ? ' · ' + esc(cl.archetypes[n.archetype] || n.archetype) : ''} · <span class="pill ${n.state}">${stateName[n.state]}</span>${n.note ? ' · ' + esc(n.note) : ''}</div>` +
    `<pre>${esc(n.text)}</pre><div class="meta">Captures: ${caps}</div>` +
    (n.seenWith.length ? `<div class="meta">Unlocked during (other spells): ${n.seenWith.map(esc).join(', ')}</div>` : '') +
    `<div class="meta">Mark it in node-marks.txt: <code>${cl.id} ${esc(n.name)} = none</code></div>`;
}
document.addEventListener('click', e => {
  const tab = e.target.closest('[data-i]');
  if (tab) { current = +tab.dataset.i; selected = null; save('tab', current); render(); return; }
  const node = e.target.closest('[data-n]');
  if (node) { selected = +node.dataset.n; render(); document.getElementById('detail').scrollIntoView({block: 'nearest'}); }
});
['showStat', 'showDone'].forEach(id => document.getElementById(id).addEventListener('change', e => { save(id, e.target.checked); render(); }));
render();
</script>
</body>
</html>
'''
