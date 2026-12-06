# Spell lights plan

Make Wynncraft's spells glow and light up the world around them under Photon. The prototype, Mage's Meteor, works on
live Wynncraft (2026-11-22, branch `experimental/spell-lights`). How it works and what was learned is in
[research/wynn-spells.md](research/wynn-spells.md). This is the plan for the rest.

## Goal

- **First product: the four base spells of each class**, the ones every player has, in both the base class and its
  reskin. That's 20 spells, 40 looks:

  | Class (reskin) | Spell 1 | Spell 2 | Spell 3 | Spell 4 |
  | --- | --- | --- | --- | --- |
  | Mage (Dark Wizard) | Heal | Teleport | Meteor | Ice Snake |
  | Warrior (Knight) | Bash | Charge | Uppercut | War Scream |
  | Archer (Hunter) | Arrow Storm | Escape | Arrow Bomb | Arrow Shield |
  | Assassin (Ninja) | Spin Attack | Dash | Multihit | Smoke Bomb |
  | Shaman (Skyseer) | Totem | Haul | Aura | Uproot |

  Names are Wynntils' (`SpellType`, `ClassType`). Ships as one Wynn-Photon release once enough of them are done (see
  "Milestones").
- **Much later: every spell.** Ability-tree nodes and archetype spells (Shaman's masks, Archer's traps, ...), and every
  new reskin Wynncraft adds.
- **Skipping is fine.** Some spells have nothing that should glow or give light: a dash, a dodge, a smoke cloud.
  Those get recorded as "skip" with the reason, and nothing else.

## What we know

From the Meteor prototype and the 2026-11-21 server pack:

- **Every spell is modelled** (confirmed by the user from playing): items on display entities, which the mod can
  recognise by their textures and tag for the shader, the way it does Meteor. Particles may still be added on top,
  but they aren't the spell itself, so the model approach covers every spell.
- **Only a few spells have named models**, `models/item/wynn/spell/` (Meteor, Ice Snake, Totem, Trap, the angel and
  the Shaman masks), with stable texture names. Most spells, base classes included, are hashed rigs: Mage's own
  Meteor is one (20388-20391), the twin of Dark Wizard's, found in the pack survey.
- **The pack survey (2026-11-22)** sorted the recoloured rig pairs by class and put the Mage and Dark Wizard ones in
  the spell table as candidates; see "The survey from the server pack" in
  [research/wynn-spells.md](research/wynn-spells.md).
- **Reskins are rigs.** Dark Wizard's Meteor is four tiny `oak_boat` models (`custom_model_data` 20392-20395) that the
  server scales up and moves, one display entity per part. Their textures have hashed names (`item/w<n>`) that change
  every release, so the mod matches them by a hash of their pixels.
- **The animation is the server's.** Models don't move on their own. The server moves the display entities
  (interpolated transformations) and adds particles. Only textures animate on their own (`.mcmeta`).
- **We can't cast spells offline.** The dev client can show a spell's parts standing still, but not cast it. Every
  spell needs a live playtest.

## The survey (with playtesting)

For each spell: what it draws, how it moves, and whether it should glow or give light. The user plays, and the
analysis is done from the logs and the cached server pack.

**Tooling** (done, in the debug build: the `wynn-photon-spell-debug` file in the config folder; see "Survey tooling"
in [research/wynn-spells.md](research/wynn-spells.md)):

- **Texture log.** Every new texture drawn on item models near the camera, with its size, animation, distance, pixel
  hash and spell table entry, and again in each capture.
- **Cast markers.** Every cast Wynntils sees, with the spell, the class and base or reskin, from Wynntils'
  `SpellEvent.Cast` by reflection. Without Wynntils, captures start when a display entity appears near the player.
- **Animation capture.** After a cast, every display entity and armor stand near the player: when it appears (item,
  `custom_model_data`, transformation, interpolation and teleport times), changes and goes. Each capture is also
  written as a replayable datapack function, for the dev client and the screenshot tests.
- **Candidates.** The spell table's `?` lines, parts the pack survey found but nobody has seen cast, glow in the debug
  build only, or with the `wynn-photon-spell-candidates` file, which uses them without any logging or captures (for
  judging spells and frame rates as players will see them).
- **Capture tooling** (2026-12-02, for the ability tree; see "Capture tooling" in
  [research/wynn-spells.md](research/wynn-spells.md)). Captures name themselves from the action bar's cast message
  and log the ability tree's unlocked nodes from Wynntils. `tools/spell-survey/survey.py` turns a log into draft
  survey rows (`report`), prints a flipbook's `spells.txt` lines (`frames`), lists the models around a part that may
  be its variants (`variants`), and builds the **ability-tree tracker** (`tree`): an HTML page with every class's tree
  from Wynncraft's API, each node coloured by whether a capture covers it, and a list of what's left.

**A playtest session** goes like this:

1. Install the spell debug add-on (`gradlew spellDebugJar`, `build/libs/wynn-photon-spelldebug-<version>.jar`) next to
   the Wynn-Photon jar of the same version, and keep Wynntils on (it adds the class and the ability tree). Open the ability tree once per character, and again
   after changing it, so Wynntils has the current nodes. Stand somewhere quiet at night, away from mobs and NPCs
   (their display entities start captures too).
2. For each class, cast its four spells, at least 5 seconds apart (a capture ends 3 seconds after the last change), as
   the base class and then the reskin. For the ability tree, cast each variant the same way with its node unlocked: red nodes and
   ultimates first, then yellow, purple and blue; skip white nodes, which change no models.
3. Send `wynn-photon-spells/` from the instance folder (the log and the replay datapack), with anything that looked
   odd. Then `survey.py report` drafts the table rows, and `survey.py tree` updates the tracker page.
4. To judge the result, or the frame rate, remove the add-on and create an empty file named `wynn-photon-spell-candidates`
   in the instance's `config` folder: the add-on's logging costs frames of its own, a lot of them in busy places.

**The analysis** for each spell, in [research/wynn-spells.md](research/wynn-spells.md):

- what it is made of: which textures (names and pixel hashes), models, items and `custom_model_data`, and how many
  parts;
- how it moves: still, a rig, a projectile, how long it stays;
- what should glow and what colour its light should be, or why it is skipped.

The result is the survey table. Mage and Dark Wizard, then Warrior and Knight, were surveyed live on 2026-12-01, and
Archer and Hunter, Assassin and Ninja, then Shaman and Skyseer, on 2026-12-02 (see the "Playtest: ..." sections in
[research/wynn-spells.md](research/wynn-spells.md)); `custom_model_data` is from the 2026-11-23
pack, which matched live. All of these glow and light in the debug build and looked right in play; their `spells.txt` lines are still candidates (`?`) until they are promoted for a release.

| Spell | Class | Art | Motion | Glow | Light | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Meteor | Mage / Dark Wizard | rock rig of 4 parts (20382-20385 / 20386-20389), `57f6d84a` / `09101c92` | falls about 1.5 s after the cast | fire and cracks | orange / magenta, 1.5 | rock confirmed; the rest candidates |
| Meteor's beam, ring, squares | Mage / Dark Wizard | beam 20444 / 20445 (`497c31e3` / `5e242fd0`), ring 20405 / 20407 (`8d5e2f24`, Mage a flipbook of 11 / `9bcf618e` animated), a column of about 26 squares (beam models) | the beam marks the target, then the rock lands | energy | orange / magenta, 1.0 | candidates, seen live |
| Meteor's sparks | both | shared models 20394-20403, a 9-frame flipbook (`93b5cd94`… / `14426715`…) | burst on impact | energy | orange / magenta | candidates, all frames |
| Meteor's flame (20404, `88659147` and 6 more frames) | both, the same texture | | burst on impact | | | skip for now: one texture for both classes, can't pick a colour |
| Teleport | Mage / Dark Wizard | 112 short-lived parts of 5 models (32995-32999 / 33000-33004), `e309127f` / `27f8b6c3` | a line along the jump, gone in a blink | energy | cyan / magenta, 0.4, fading over 0.7 s | candidates, own kinds 7 and 8 |
| Ice Snake | Mage / Dark Wizard | 80 shards of 9 models (18072-18080 / 18081-18089), `d4507c03` / `0939dd86` | pairs facing the camera, each 0.6 s, stepping forward | ice | cyan / magenta, 1.0 | candidates |
| Heal | Mage / Dark Wizard | a rune circle 10 blocks wide and rising rings, 19 models scaled 160× (13609-13627 / 13628-13646), a 7-frame flipbook (`210c6694`… / `2eec6036`…) | on the caster, 3.5 s | energy | cyan / magenta, 1.0 | candidates, all frames |
| Main attack | Mage / Dark Wizard | a beam, 1 model stretched along the shot (32167 / 32168), `51f5b598` / `03586bff` | a blink | energy | cyan / magenta, 0.4, fading over 0.7 s | candidates, kinds 7 and 8 |
| Bash | Warrior / Knight | crescent slashes, a rig of 4 models (4248-4251 / 4252-4255), an 8-frame flipbook (`d7978eeb`… / `5434be29`…) | two slashes 0.7 s apart, 0.5 s each | the bright slash | pale steel / white, 0.6, fading over 0.7 s | candidates, kinds 9 and 10, all frames |
| Uppercut | Warrior / Knight | a rising slash and streaks, a rig of 4 models (34596-34599 / 34600-34603), a 7-frame flipbook (`3310d117`… / `8c441faf`…) | 8 ticks | the bright slash | pale steel / white, 0.6, fading over 0.7 s | candidates, kinds 9 and 10, all frames |
| War Scream | Warrior / Knight | a ring of arcs and glyphs 25 blocks wide, 9 models scaled 384× (35081-35089 / 35090-35098), a 9-frame flipbook (`f385832c`… / `5bc3fbfe`…) | on the caster, 0.5 s, sometimes twice | arcs and glyphs | orange / silver, 1.0, fading over 0.7 s | candidates, kinds 11 and 12, all frames |
| Charge | Warrior / Knight | no models, particles only | | | | skip |
| Main attack | Warrior / Knight | a sword swipe, 1 model (31384), a 6-frame flipbook, one texture (`c6a40d45`…); Knight's not captured | 4-5 ticks at the target | | | skip: a swipe shouldn't light the ground |
| Arrow Storm | Archer / Hunter | a ring of 17 shared models (1594-1610), a 14-frame flipbook (`0330b9ce`… / `9c0f28f9`…) | around the caster, 0.7 s | arcs and arrows | green / indigo, 0.6, fading over 0.7 s | candidates, kinds 13 and 14, all frames |
| Arrow Bomb | Archer / Hunter | a blast facing the camera, 1 model (1578 / 1579) scaled 144×, a 9-frame flipbook (`8885d1b3`… / `385322f9`…) | at the target, 8 ticks | all of it | orange / cyan, 1.0, fading over 0.7 s | candidates, kinds 16 and 17, all frames |
| Arrow Shield | Archer / Hunter | 12 small arrows, 3 each of 4 models (1586-1589 / 1590-1593), an animated texture (`14cf7238` / `f4366019`) | circling the caster, 3-4.5 s | the light arrows | cream / indigo, 0.5, fading over 0.7 s | candidates, kinds 15 and 14 |
| Escape | Archer / Hunter | 3 models (9562-9564 / 9565-9567), a 6-frame flipbook (`b86cb431`… / `fea56b42`…) | at the jump, 6 ticks | Hunter's lavender | Hunter: lavender, 0.4, fading over 0.7 s | Hunter: candidate, kind 18. Archer: skip (the user's call) |
| Main attack | Archer / Hunter | no models, only arrows and damage numbers | | | | skip |
| Spin Attack | Assassin / Ninja | a slash, 1 model (31944 / 31945) scaled up, an 8-frame flipbook, cream (`53d341cf`…) / crimson (`25a5aec7`…) | around the caster, 8 ticks | Ninja's crimson | Ninja: crimson, 1.0, only its first frame, so it blinks on and fades over 0.25 s | Ninja: candidate, kind 19. Assassin: skip (the user's call) |
| Multihit | Assassin / Ninja | claw slashes, 1 model (21109 / 21110), a 6-frame flipbook (`608102aa`… / `b96ac22d`…) | at the target, 6 ticks a hit | the light slashes | pink / crimson, 0.4, fading over 0.7 s | being tried out, kinds 20 and 21, all frames |
| Smoke Bomb | Assassin / Ninja | a bomb of 3 models (30949-30951 / 30955-30957), one texture each (`7ed386a5` / `c79ab311`) | thrown at the target, a few seconds | its bands | sage green / gold, 0.4 | being tried out, kinds 22 and 23 |
| Dash | Assassin / Ninja | no models | | | | skip |
| Main attack | Assassin / Ninja | small slashes, 1 model (7983 / 7984), an 8-frame flipbook (`7e00a1fd`… / `2942f962`…) | 8 ticks at the target | | | skip: a swipe shouldn't light the ground |
| Totem | Shaman / Skyseer | a ring on the ground 25 blocks wide (33716-33717 / 33720-33721, `7b8aec28` / `c6b86681`) and arcs rising around the totem (33722-33736 even / 33723-33737 odd, one animated texture each, `e994a036` / `194377cc`) | on the totem, 8.5 s | ring and arcs | the ring: lime / aqua, 1.0, a ring light, a band along the circle and none in the middle; the arcs glow only; Aura and Uproot light the middle (the user's call) | candidates, ring kinds 29 and 30, arcs glow-only kind 24 (both classes) |
| Totem's body and landing burst | both | the carved wooden totem (33751 / 33752); a green burst, 9 models (33755-33763), a 13-frame flipbook shared by both classes (`0e972b81`…) | 10 s; the burst 0.65 s | | | skip: wood; the burst is one texture for both classes |
| Uproot | Shaman / Skyseer | a burst of 39 parts at the target (34614-34652 / 34653-34691), a 5-frame flipbook, lime sprouts (`8b58907a`…) / teal glyphs (`b5785d82`…) | 5 ticks at the end of the cast; the path there is particles | all of it | green / cyan, 1.0, fading over 0.7 s (Skyseer's shares Hunter's Arrow Bomb kind) | candidates, kinds 31 and 17, all frames |
| Aura | Shaman / Skyseer | 15 pellets a cast, 3 stretched models each (1835-1837 / 1844-1846), `6652f6e1` / `5cee76a5` | flying out from the totem together, 1.7 to 16 blocks in 1.3 s | all of it | green / warm gold, 1.0, a ring light growing with the pellets, fading over 0.7 s | candidates, kinds 25 and 26 |
| Haul | Shaman / Skyseer | no models, particles only | | | | skip |
| Main attack | Shaman / Skyseer | a thin line a hit, 4 models (28886-28889 / 28890-28893), `abb2a7fe` / `32d01007` | about 1 s a hit | the light part of the line | lime / teal, 0.4, fading over 0.7 s | candidates, kinds 27 and 28 |

## Implementation

What a spell needs once it is surveyed:

- **Model spells:** an entry in the spell table (texture name or pixel hash → spell kind), a glow rule (which pixels
  glow, like the Meteor's saturation and lightness cut) and a light (colour, strength). The dev test world gets an
  exhibit of its parts, and `testworld/spell_test.txt` a shot of it.

Changes to the prototype before more spells go in:

- **Move the spell table to a data file** (done): `src/main/resources/wynn_photon/spells.txt`, texture names and pixel
  hashes → spell kind. The shader keeps one table of kinds (glow cut, glow strength, light colour and strength) in
  `include/misc/wynn_spells.glsl`.
- **Reserve an ID range for spells** (done): 10128-10159, 32 spell kinds, widened to 10128-10191, 64 kinds, on
  2026-12-02, when the base spells had taken all 32. The gbuffer stores the material mask in 8 bits, so masks up to
  255 survive; nothing else in Photon reads masks above 127 on entities. `wynn_spell_ids` is the range,
  `wynn_spell_kinds` the kinds defined so far (34); the per-kind arrays have `wynn_spell_kinds` entries.
- **Several casts at once** (done): 16 light slots (8 to 32, `WYNN_SPELL_MAX_LIGHTS`), picked by spell kind and 8-block world cell; same-kind slots less
  than 6 blocks apart merge back into one light, so a spell across a cell edge isn't lit twice. Slots are exclusive
  (2026-12-02): a light claims its hashed slot with a key for its kind and cell, or the next free one, so two lights
  never add up in one slot (Aura and the Totem ring, centred on the same spot, used to).
- **Lights that come and go** (done, 2026-12-01). Spells appear and vanish in a frame. Each light slot is kept in a
  small history image (`wynn_spell_hist_img`, written by `program/wynn_spell_fade.csh` before deferred shading) and
  fades out over its kind's fade time: 0.25 s, or 0.7 s for Teleport and the main attack, whose lines vanish at once.
- **Ring lights** (done, 2026-12-02). A part that is a circle drawn on a flat square, the Totem's ring, lights a
  band along the circle instead of a point at its middle: the slot also sums its vertices' squared distances, which
  give the circle's radius. Aura's pellets, flying out together, are a ring light that grows with them (see "Playtest: Shaman and Skyseer" in [research/wynn-spells.md](research/wynn-spells.md)).
- **Flipbook parts.** Some parts animate by model, not texture: every tick the server adds 65536 to their
  `custom_model_data`, which picks a model with the next frame's texture (Heal, the Meteor's sparks, Mage's Meteor
  ring). Every frame's pixel hash needs its own line in the spell table, or the light lasts one tick.

### Settings and cost (decided 2026-12-02)

Decided before the ability tree multiplies the spells. The target is 10 players casting at once (grinding parties,
world events, raids), on the default settings.

The options, on their own page, "Spells (Experimental)", linked from the Wynn-Photon page. All are compile-time
options, so whatever is off costs nothing:

| Option | Default | What it does |
| --- | --- | --- |
| `WYNN_SPELLS` | on | Everything: off, no spell glows or lights |
| `WYNN_SPELL_LIGHTS` | on | The lights; off, spells only glow, which costs next to nothing, and the fade pass doesn't run |
| `WYNN_SPELL_LIGHT_I` | 1.00 | Strength of glow and light; 0 turns both off |
| `WYNN_SPELL_MAIN_ATTACKS` | on | Main attack lights (Mage's beam, Shaman's line); off, they still glow |
| `WYNN_SPELL_MAGE` … `_SHAMAN` | on | Each class's lights, reskin included; off, its spells still glow |
| `WYNN_SPELL_RANGE` | 48 | Blocks from the camera within which spells give light; they fade out over the last 8 |
| `WYNN_SPELL_MAX_LIGHTS` | 16 | Light slots: 8, 16, 24 or 32 |

Per-class and main attack switches turn off lights only, not glow: the glow is cheap and is what makes a spell read as
magic; the light is what can be too much while grinding. A kind belongs to one class (`wynn_spell_class`), so a kind
two classes share (17: Hunter's Arrow Bomb and Skyseer's Uproot) follows one switch; give shared looks their own kinds
when that matters. A main attack needs a kind of its own for its switch, which is why Mage's beam (32, 33) was split
from Teleport (7, 8).

Where the cost is, and what bounds it:

- **Entity vertices**: every vertex of a lit spell model claims a slot and does five atomic adds. Spells outside
  `WYNN_SPELL_RANGE` skip all of it, so a crowd beyond it costs nothing, and the slots go to the spells near the
  camera. Not done: counting one vertex per face (4x fewer atomics) breaks ring lights, which need every corner.
- **The fade pass**, once a frame: fades the slots, drops ring corners' stale slots and merges same-kind slots into
  one list of lights (`wynn_spell_light_img`). Deferred shading used to redo the merging for every pixel, up to 16 x
  16 x 2 distance tests each.
- **Deferred shading**: every pixel loops over the list. A light reaches 16 of its scaled distances
  (`wynn_spell_reach`: 16 blocks for a strength-1 light, about 20 for the Meteor's 1.5), and is cut smoothly to
  nothing there, so a pixel out of reach pays one distance test for it.
- **Full slots**: with every slot taken, a new light is left out; the range keeps the slots for spells near the
  camera. Not done: preferring the nearest spells when the slots are full.

The worst case is measured with `testworld/spell_stress_test.txt` (see "The spell lights' cost" in
[DEVELOPMENT.md](DEVELOPMENT.md)).

On live (2026-12-02): a whole end-game raid on the default settings ran with no lag, but many spells there had no
light, because end-game players cast ability-tree variants that aren't in the spell table yet (see "Live test: a
raid" in [research/wynn-spells.md](research/wynn-spells.md)). Test a raid again once the end-game spells are in: that
is the real check of the 10-player target.

### Particles

Every spell is a model, so particles are only extras. Iris draws them in `gbuffers_textured`, with no item ID, so
they can't be tagged. Photon already makes some particles glow by colour; leave them at that unless a spell looks
wrong without its particles lit.

## Where the feature lives: WynnIris or Wynn-Photon

The prototype is split in two. The **mod** finds spell models and tags them for Iris. The **pack** turns the tag into
glow and light. Either half could live in WynnIris.

| | Build it into Wynn-Photon | Upstream to WynnIris |
| --- | --- | --- |
| Tagging spells | Our mixin, plus a reflection call into Iris's `CapturedRenderingState`, which can break when Iris or WynnIris changes | WynnIris already looks at item sprites at the same spot (for skyboxes); tagging would be a natural addition there |
| Glow | Our patch of Photon's material code | WynnIris lifts emissive pixels today, but without bloom or light. Real emission needs the pack |
| Light | Our patch of Photon's lighting, with and without Photonics | WynnIris would have to inject lighting into any shader pack. Hard, and pack by pack |
| Who benefits | Only Wynn-Photon players | Every pack on WynnIris could use the tags |
| Speed | We control it and release when ready | Depends on the WynnIris maintainer's time and interest |
| Project rules | Must change: "terrain only", "leave entity programs alone" (see below) | Unchanged for the tagging; the pack side still edits entity programs |

**Decided (2026-12-01): Wynn-Photon.** Spell lights are part of the Wynn-Photon mod and pack, both halves. No
request or pull request goes upstream to WynnIris. The table above is kept as the reasoning.

### Rule changes (done, 2026-12-01)

Made in `CLAUDE.md`, `docs/PROJECT_PLAN.md` ("Principles") and `research/wynn-rp-blocks.md` ("Scope", rule 7). The
README and the mod's description change at the first release that ships spell lights:

- **"Terrain only"** gets an exception: spell models (glow and light), like the sky exceptions.
- **"Leave Photon's entity programs alone"** gets an exception for the small spell additions in
  `gbuffers_all_solid.vsh`, `gbuffers_all_translucent.vsh` and `include/vertex/utility.glsl`, with a rule to test
  them with WynnIris running on live.
- **The mod becomes a runtime mod.** Today it only installs the pack at launch, plus toasts. It would also run a
  client mixin every frame and reach into Iris internals by reflection. Its description and README change too.
- **Every spell light works with and without Photonics**, like block lights. The point lights do already.

## Milestones

0. **Prototype (done).** Meteor, base and Dark Wizard. Works on live.
1. **Tooling (done, 2026-11-22).** Cast markers and animation capture in the debug build. Spell table in a data file,
   reserved ID range, several casts at once. The pack survey and Mage candidates.
2. **Survey the 20 base spells**, base class and reskin, in one or two playtest sessions. Fill the survey table.
   Decide per spell: glow, light, or skip. Mage and Dark Wizard done (2026-12-01), with the main attack; Warrior and
   Knight done (2026-12-01); Archer, Assassin and Shaman done (2026-12-02). **Done**: all 20 base spells and the main
   attacks are surveyed, each with its decision. All 32 kinds (0-31) were taken; the range is now 64 (see "Reserve an
   ID range").
3. **Decide where it lives** (done, 2026-12-01): Wynn-Photon, nothing upstream. The rules are changed.
4. **Implement the model spells** class by class, each checked in the dev client and then on live. Several casts at
   once and fading go in here.
5. **First product release:** the base four spells of each class that make sense, with the "Spells (Experimental)"
   page (see "Settings and cost"). **Released in 0.11.0**: every part seen cast in the base-spell playtests is in
   the spell table for everyone; the pack-survey parts never seen cast stay candidates. Spells are off by default
   while they are experimental, and the capture tools are a dev-only add-on, not in the mod.
6. **Later: every spell.** Ability-tree nodes, archetypes, and new reskins as Wynncraft adds them. The capture
   tooling and the tracker page (`survey.py tree`) are ready for it (2026-12-02); the tracker shows which nodes are
   still to capture. Class by class, by node colour: red nodes and the archetype ultimates first, then yellow,
   purple and blue. White nodes are stats and costs and never change a spell's models, so they are not captured.
   The pixel hashes need checking after each server pack update.

## Open questions

- Which twin groups are which spells, and which parts the server shows together? (Milestone 2.)
- Answered: Wynntils' `SpellEvent.Cast` can be listened to by reflection. The material mask holds IDs up to 255.
- Answered: spell lights stay in Wynn-Photon; nothing is offered to WynnIris.
- How often does Wynncraft change spell art? Each change breaks a pixel hash, which the debug log shows.
