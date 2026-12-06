# Spell lights (experimental)

Released in 0.11.0 with the 20 base spells, off by default while experimental; the ability-tree variants
are still being captured on `experimental/spell-lights`. The sections below are the research log, oldest first.

Can Wynn-Photon make Wynncraft's spells glow and light up their surroundings? Yes, for spells drawn as models. This
branch (`experimental/spell-lights`) does it for Mage's Meteor as a test. Researched against the Wynncraft server pack
cached on 2026-11-21 (`PRODUCTION_aeac8911…`), the newest one, which includes the class-reskin update.

## How Wynncraft draws spells

- **Spell models are items on display entities.** The pack has 13 named spell models in
  `models/item/wynn/spell/`: `meteor_0`/`meteor_1`, `ice_snake_0`/`_1`, `trap_0`/`_1`, `angel_0`/`_1`, `totem_0`/`_1`
  and the three Shaman masks (`mask_coward`, `mask_fanatic`, `mask_lunatic`). Their textures are in
  `textures/wynn/spell/`.
- They hang off two items. `minecraft:potion` dispatches on `custom_model_data` `floats[0]`, 4030-4042 (meteor_0 is
  4039, meteor_1 4031). `minecraft:diamond_sword` dispatches on damage, and `stone_shovel` holds the totems. All the
  models use the `head` display transform (scale 3), so they are drawn as item displays in head mode, or on an armor
  stand's head.
- **The animation is the server's.** The models are static. Wynncraft moves them with the display entities'
  interpolated `transformation` (or teleports), and adds particles. The only motion in the files is animated
  textures: the meteor's flame (`meteor_*_a.png`) is 5 frames at 2 ticks.
- **Meteor** is 8 cubes of rock plus one flat element 30 px long, textured with the flame (`#1`), trailing behind it.
  `meteor_0` is grey rock with orange fire. `meteor_1` is dark teal rock with glowing purple cracks and a purple
  flame. Which class skin or archetype uses `meteor_1` isn't known yet.
- **Reskins.** The update added about 10,000 cases to `oak_boat` (71,709 now, 61,174 in the block survey), all
  hashed: `models/w<n>.json` with hashed textures, and the hash names reshuffle every release. Reskinned spell
  effects are probably among them, but they can't be told apart by name. A pack diff between releases doesn't help
  either, because of the reshuffle.
- **No spell texture is marked emissive.** None of `textures/wynn/spell/` uses alpha 254, so even with WynnIris the
  meteor isn't full-bright today. (The pack is also obfuscated: a scrambled zip, local file headers that don't match
  the directory, and PNGs with broken zlib checksums. Read it from the central directory and ignore the checksums.)

## Why the shader can't do this alone

- Iris tells the shader the rendered item's ID (`currentRenderedItemId`), but only from the item and its
  `item_model` component. Every spell is a `potion` or `diamond_sword`, the same as thousands of other models, and
  `item.properties` can't match `custom_model_data` (see "Item-model props" in `wynn-rp-blocks.md`).
- Photon's colored-light volume voxelizes terrain only (`is_voxelized` in `voxelization.glsl` checks the render stage;
  `shadow_entities` skips it).
- **With Photonics, the light volume isn't used at all**: Photon takes block light from Photonics' traced lights
  (`PHOTONICS_DIFFUSE` in `diffuse_lighting.glsl`). Photonics only knows blocks: its mixins all hook chunk meshing.
  So an entity light written into the volume would be invisible in the profile's own setup.

## What this branch does

1. **The mod tags the spell model** (`client/SpellTags.java`, `client/mixin/ItemLayerSpellMixin.java`). In 1.21.11
   an item model is drawn one layer at a time by `ItemStackRenderState.LayerRenderState.submit`. Iris (and WynnIris)
   set the item ID at its head, and Iris copies it into the item node when `submitItem` is called (`MixinItemSubmit`).
   The mixin runs just before that call: if one of the layer's quads uses a texture in the spell table
   (`src/main/resources/wynn_photon/spells.txt`: by name, or by a hash of its pixels), it sets that spell kind's ID
   (10128-10191) instead. Matching sprite names
   is exact and survives `custom_model_data` renumbering. Iris is reached by reflection, so the mod still runs
   without it. This is the same spot where WynnIris looks at a layer's sprites for its skybox signal.
2. **Glow** (`material.glsl`, masks 128-159). `get_material_mask` keeps a spell's item ID on any entity. Each spell
   kind has a cut on saturation and lightness that picks its fire out of its rock (`wynn_spell_glow_cut` in
   `wynn_spells.glsl`). For the named meteors the rock's saturation is at most 0.19, the fire's and cracks' at least
   0.31, so the cut is at 0.22-0.30.
3. **Light** (`include/misc/wynn_spells.glsl`). The entity vertex shaders add every spell vertex's position to
   `wynn_spell_img`, a 256×1 `r32i` image Iris clears every frame (`imageAtomicAdd`, in 1/16 blocks): up to 32 slots
   of 8 texels (16 by default), the slot picked by a hash of the spell kind and the vertex's 8-block world cell, so
   casts apart get their own light. Only spells within `WYNN_SPELL_RANGE` of the camera count. A fade pass once a
   frame takes each slot's average as a point light and merges slots of one kind less than 6 blocks apart (one spell
   across a cell edge) into a list of lights, which deferred shading draws with the player light's falloff, cut off
   where it gets faint. It works with and without
   Photonics, because it is added next to the player light in both paths. It casts no shadows.

`WYNN_SPELL_LIGHT_I` ("Spell Strength" on the "Spells (Experimental)" page) scales both; 0 turns them off.

## Tested

`gradlew lightTest -Pcases=testworld/spell_test.txt` photographs the two still meteors that `spells.mcfunction`
puts north of the light test area (`function wynn_photon_test:meteor_fall` drops one in a loop, animated with
interpolation like Wynncraft's). In the dev client both meteors glow, only on the flame and cracks, and light the
stone pad orange and purple, with Photonics on and off. At the first strength (3 torches) the scene was 3× brighter
at midnight (6× up close) and the light tinted the whole pad, which was too much. At 1.5 torches, the default now, it
is about 2.2-2.4× and pools around each meteor.

**On live Wynncraft (2026-11-22), Dark Wizard's Meteor glows and lights its surroundings, and looks great**, with
the profile's own setup (WynnIris 1.2.2, Photonics 0.3.4, Voxy). See "Found on live" below for how it was found. What
that settles and what is still open:

- **Draw order: fine.** Iris draws spell parts in the solid entity pass, before deferred shading, so the light of the
  same frame is there. (Had they been drawn in the translucent pass, after deferred shading, only the glow would have
  shown.)
- **A rig of moving parts works.** The light sits at the average of every tagged part's vertices, which on live is
  close enough to the fire.
- **WynnIris** compiled the edited entity programs and kept its own effects.
- **Open:** the named meteors (`meteor_0`, `meteor_1`) are only tested in the dev client; Wynncraft didn't draw
  them for Dark Wizard. Mage's own Meteor is a rig too (see "The survey from the server pack"). Several meteors of
  one kind used to share one light at their middle; since the light slots ("What this branch does") each cast gets its own.

## The survey from the server pack (2026-11-22)

Done offline, before any playtest, against the 2026-11-21 pack (`aeac8911…`), with the 2026-10-08 one (`03ff36a5…`,
before the reskin update) to compare. The scripts are in `tools/spell-survey/survey.py`.

**How.** Every `oak_boat` model (`custom_model_data`) is mapped to its textures and their pixel hashes, the same CRC-32
the mod's spell table uses. The hashes are checked against the live log: Dark Wizard's Meteor comes out `09101c92`.
Then two signals:

- **Twins.** A reskin's spell is the base class's rig with its texture recoloured: the same elements, the same UVs,
  another picture. Grouping textures whose models have identical geometry (texture slot names left out) finds such
  pairs. 85 groups have at least one texture that is new since October.
- **New art.** 575 textures are new since October (93 went). The `custom_model_data` numbers can't be compared
  between packs (only 64 of 71,709 kept their model), but the pixel hashes can.

**What it found.**

- **Mage's live Meteor is a rig too**, not the named `meteor_0` model: `custom_model_data` 20388-20391, texture
  `57f6d84a`, the same four parts as Dark Wizard's 20392-20395 with orange fire. It was already in the October pack.
  So base classes use rigs as well, and the named `wynn/spell/` models are probably leftovers. It is in the spell table
  now (kind 2), glowing on its fire and cracks only (saturation 0.45-0.60 and lightness 0.25-0.40; its rock is dark
  red-brown up to 0.4 saturated). Dark Wizard's softer cut would light its rock.
- **The Meteor has more parts**, right after its rig, each in an orange and a pink version: a fire trail (20396/20398),
  sparks (20400-20409, two textures on the same models), a ring (20411/20413), squares (20424-20449) and a beam
  (20450/20451).
- **Each reskin recolours its class's art one way**, which sorts most twin groups by class (a guess until the
  playtest names them):

  | Class (reskin) | Recolour | Twin groups (`custom_model_data` of the base version) |
  | --- | --- | --- |
  | Mage (Dark Wizard) | orange and cyan to pink and magenta | Meteor 20388-20451; icicles 33001 (5 parts, Ice Snake?); beams 32173, 18078, 31950; a cross 32175; a streak 23957; sparks 13615; glyph pages 33676-33715 |
  | Archer (Hunter) | green and yellow to indigo and purple | arrows 1576-1635 (six base colours, two new); a star 1578; arcs 1594 (34 parts); 1586; glyphs 13475; waves 22726 |
  | Warrior (Knight) | red and orange to grey | 4084 (12 parts); a frame 4108; a fire burst 4218; 4248; 35087 (18 parts); 35249 |
  | Assassin (Ninja) | green and yellow to cyan; indigo to pink | sparkle crosses 34215 (28 parts); slashes 34620 (78 parts); 34602, 34610, 34753 |
  | Shaman (Skyseer) | green to teal, cyan or gold | circles 33722; arcs 33728; 28892; 33759 |

- **Candidates.** The Mage and Dark Wizard groups are in `spells.txt` as candidates (`?` lines), with three new kinds:
  4 for Mage's cyan ice and light, 5 for Dark Wizard's magenta energy, 6 for Mage's orange energy. Only the debug build
  uses them, so a playtest shows them glowing and its log says which spell each belongs to.

What the pack can't say: which spell a group belongs to, which groups are spells at all (some may be weapons, mobs or
cosmetics recoloured the same way), and which parts the server shows together. The playtest's captures answer that.

The `custom_model_data` numbers above are the 2026-11-21 pack's. In the 2026-11-23 pack (`0b5bc7e0…`), which live
still served on 2026-12-01, the Mage spells sit 6 lower (Mage's Meteor rig is 20382-20385); the pixel hashes are
unchanged.

## Playtest: Mage and Dark Wizard (2026-12-01)

The first live capture session, with the debug build, Wynntils naming the casts. `custom_model_data` is the 2026-11-23
pack's, which matched live; `tools/spell-survey/survey.py map` of that pack maps every captured model to its textures.
Every part is an `oak_boat` item display, `item_display: "gui"`, at full brightness (`brightness` 15/15).

| Spell | Mage | Dark Wizard | What the capture shows |
| --- | --- | --- | --- |
| Meteor | rock rig 20382-20385 (`57f6d84a`) | rock rig 20386-20389 (`09101c92`) | At the cast: the beam (20444 / 20445, `497c31e3` / `5e242fd0`) marking the target with a column of about 26 more beam parts, and the ring (Mage 20405 `8d5e2f24`, a flipbook of 11 frames; Dark Wizard 20407 `9bcf618e`, an animated texture). The rock appears about 1.5 s later, high up, and falls. On impact: sparks (20394-20403 for Mage, 20399-20403 for Dark Wizard: the same models, a 9-frame flipbook) and a flame (20404 and its frames, `88659147`…), the same texture for both classes. About 45 entities, 4.5 s. |
| Teleport | 5 models 32995-32999 (`e309127f`) | 33000-33004 (`27f8b6c3`) | 112 parts in a line along the jump, there for about a second, then gone at once. The pack survey had guessed these were Ice Snake's icicles. |
| Ice Snake | 9 models 18072-18080 (`d4507c03`) | 18081-18089 (`0939dd86`) | 80 ice shards, `billboard: "vertical"`, scaled 8.5×, in pairs that last about 12 ticks each, each pair a step further on. The pack survey had guessed these were a Teleport beam. |
| Heal | 19 models 13609-13627 | 13628-13646 | A rune circle 10 blocks wide on the caster (each part scaled 160×, spread ±5 blocks), then smaller rings rising, 3.5 s. A 7-frame flipbook: Mage `210c6694`, `7f92c6dc`, `b64292d7`, `b1595a0e`, `58a5c0dd`, `2b587123`, `b1cffab9`; Dark Wizard `2eec6036`, `ea63265d`, `5f3e5cac`, `01674440`, `cd1c764e`, `4fe4e633`, `7f9efd75`. |
| Main attack | 1 model 32167 (`51f5b598`) | 32168 (`03586bff`) | A beam: one part scaled up only along its length (`scale [0, 16, 0]` growing), gone in a blink. No Wynntils cast event, so it shows up in automatic captures and inside other casts' captures. |

**Flipbooks.** Heal, the Meteor's sparks and flame, and Mage's Meteor ring animate by model, not by texture: every
tick the server adds 65536 to the part's `custom_model_data` (13609, 79145, 144681, …), and each of those is a model of
its own with the next frame's texture. Only the first frame's hash was in the table at first, so Heal lit for one tick
and seemed to give no light. Every frame now has its line in `spells.txt`.

**Two textures per model.** Several shared models (Heal's, the Meteor's sparks) name a Mage and a Dark Wizard texture;
which one is drawn depends on the class (the parts carry `custom_model_data` colours, 327168 and 392704 for the Dark
Wizard Meteor). The texture log shows the one actually drawn.

**What it looks like** (the user, at night, with the debug build): every part above glows and lights the ground in its
class's colour, and looked right. Teleport's light flickered, because its line appears and vanishes in a blink; it and
the main attack got kinds of their own (7 for Mage, 8 for Dark Wizard) with a dim light (0.4) that fades out over
0.7 s. Every other light fades over 0.25 s.

**Skipped:** the Meteor's flame (20404 and its frames). Both classes draw the same picture, so it can't take one class's
colour; the rest of the Meteor lights the impact anyway.

**The tooling, fixed on the way.** The texture log measured a part's distance from its model's corner, which for
Heal's parts (scaled 160×) is about 80 blocks away, so Heal never appeared in it; it measures from the model's centre
now. And a capture started by something else (an NPC's display entities) swallows a cast made within it and ends 30
seconds after it started, so cast somewhere with nothing else within 12 blocks.

## Playtest: Warrior and Knight (2026-12-01)

The second capture session, the same way: debug build, Wynntils naming the casts, `custom_model_data` from the
2026-11-23 pack, which matched live. Every part is an `oak_boat` item display (`item_display: "gui"`, `billboard:
"fixed"`), and every one is a flipbook (+65536 per tick, a texture per frame) that is gone within half a second.

| Spell | Warrior | Knight | What the capture shows |
| --- | --- | --- | --- |
| Bash | rig of 4 models 4248-4251, 8 frames (`d7978eeb`, `1fcd5863`, `ff9f1cbb`, `da950466`, `74a2875f`, `733e3b65`, `b9ec64ee`, `748e409b`) | 4252-4255, 8 frames (`5434be29`, `44bf839f`, `76c03dc0`, `2aa70a7e`, `67585d07`, `b734eb53`, `e4095e66`, `87d22bb8`) | A crescent slash scaled 157× in front of the caster, then a second one 2 blocks further about 0.7 s later, each 9-10 ticks. Warrior's is pale steel blue, Knight's white. |
| Uppercut | rig of 4 models 34596-34599, 7 frames (`3310d117`, `cca22a44`, `7ec43693`, `4d751634`, `0bb2f1c1`, `f4af15b7`, `08fecad4`) | 34600-34603, 7 frames (`8c441faf`, `4e98d6a2`, `1d510fbc`, `fbb45588`, `07254c7c`, `2f319aa7`, `488138a6`) | A rising slash and a burst of streaks, scaled 61×, 8 ticks. Warrior's is grey with a hint of pink and green, Knight's white. |
| War Scream | a ring of 9 models 35081-35089, 9 frames (`f385832c`, `9c402298`, `ff105105`, `889bbb0f`, `a93489d5`, `3f98eae3`, `814b454c`, `270b36bd`, `47050696`) | 35090-35098, 9 frames (`5bc3fbfe`, `186d4659`, `043e0cbb`, `59b5b822`, `00e77a23`, `83d8124e`, `b1a970dc`, `608a9500`, `b0ac4a4b`) | A ring of arcs and glyphs about 25 blocks wide around the caster (each part scaled 384×, placed up to 13 blocks out), growing and breaking into rising glyphs, 9-10 ticks. Warrior's is orange and gold, Knight's silver. The arcs are translucent (alpha 63). |
| Charge | nothing | nothing | No models at all, in either class or with its upgrades: only particles and the dash. Skipped. |
| Main attack | 1 model 31384, 6 frames (`c6a40d45`, `77040aa0`, `d3a5b24b`, `950e9432`, `6483cc1e`, `2eb79ee6`) | not captured | A small sword swipe (32×32, scaled 16×) at the target, 4-5 ticks per swing. The model has only one texture. Skipped: the user's call, a swipe shouldn't light the ground. |

**Each reskin has its own models.** Unlike Mage's Heal and Meteor sparks, Knight doesn't draw another texture on
Warrior's models: it has models of its own (Warrior's + 4 for Bash and Uppercut, + 9 for War Scream). Every one of
these models still names both textures, Warrior's first and Knight's second, and the class picks one; the texture log
shows Warrior drawing the first and Knight the second. Either way each class has pictures of its own, so each can take
its own light.

**Not identified:** eight one-tick parts, 29906-29913 (`77ae5b6c`, one texture), at the player's feet, once in an
automatic capture while Warrior and once inside a Knight Uppercut capture. No cast lines up with them.

**The look.** Warrior's art is pale (Bash, Uppercut) or orange and gold (War Scream); Knight's recolour is white and
silver throughout, as the pack survey guessed ("red and orange to grey"). All of it is bright: every pixel above 0.35
lightness glows, and War Scream's orange needs a saturation cut so its dimmer edge pixels don't. Since every part
appears and vanishes within half a second, all of them get the Teleport treatment: a light that fades out over 0.7 s.

## Playtest: Archer and Hunter (2026-12-02)

The third capture session, the same way: debug build, `custom_model_data` from the 2026-11-23 pack, which matched live.
Every part is an `oak_boat` item display (`item_display: "gui"`) at full brightness.

| Spell | Archer | Hunter | What the capture shows |
| --- | --- | --- | --- |
| Arrow Storm | a ring of 17 models 1594-1610, 14 frames (`0330b9ce`, `c6cd484b`, `705578c0`, `c8a8f5d5`, `4d069cc0`, `07f5a02c`, `59cf5460`, `bfa8f26d`, `ceab895f`, `15560da7`, `38f21273`, `975e6c29`, `a298b406`, `ec21acdf`) | the same models, 14 frames (`9c0f28f9`, `cd8e34a5`, `84b76678`, `00f329a6`, `8b46486b`, `2564e7ef`, `57db317f`, `e8714850`, `c691248d`, `606a98ab`, `738b945f`, `844b4c23`, `1e89c20e`, `4327448a`) | Arcs and volleys of arrows in a ring around the caster (`billboard: "fixed"`, scaled 16×), 13-14 ticks. Archer's are green and lime, Hunter's indigo and purple. |
| Arrow Bomb | 1 model 1578, 9 frames (`8885d1b3`, `00cfa399`, `d0cae7b7`, `dfde6858`, `19d3b4ef`, `60ae2b0e`, `55b431ab`, `06318593`, `d17a2425`) | 1579, 9 frames (`385322f9`, `9786a030`, `18420405`, `a581aec1`, `7d615762`, `ff012c44`, `6199aa02`, `d196e869`, `ebb4e73e`) | A blast at the target, facing the camera (`billboard: "center"`, scaled 144×), 8 ticks. Archer's is orange and cream, Hunter's cyan: not the indigo the pack survey guessed. |
| Arrow Shield | 12 parts, 3 each of 4 models 1586-1589, one animated texture (`14cf7238`) | 1590-1593 (`f4366019`) | Small arrows circling the caster (each part rides another entity), there 3-4.5 s, until the shield is used up or runs out. Archer's are cream, Hunter's purple. |
| Escape | 3 models 9562-9564, 6 frames (`b86cb431`, `181e43e6`, `2c211aa5`, `66fd97fd`, `00292d0d`, `3487fe8d`) | 9565-9567, 6 frames (`fea56b42`, `5773243f`, `0645bf08`, `6ed8e667`, `db8e268f`, `0b4909a8`) | Swirls and a mark at the jump, scaled 16-24×, 5-6 ticks. Archer's are pale grey-blue, Hunter's a lavender diamond. |
| Main attack | nothing | nothing | No models: only the arrows and the damage numbers (`text_display`). |

**Wynntils doesn't name Hunter.** Every Hunter cast was logged as "Archer (base)", so Hunter's captures were told
apart by their textures. Nothing in the mod depends on that name.

**Models.** Arrow Storm's 17 models are shared, each naming Archer's texture first and Hunter's second, and the class
picks one, as with Mage's Heal. Arrow Bomb, Arrow Shield and Escape have models of their own for Hunter, as Knight
does. Every texture is a class's own, so each can take its own light.

**The look.** Arrow Storm and Arrow Shield follow the pack survey's recolour (green and yellow to indigo and purple),
but Arrow Bomb goes from orange to cyan, and Escape from pale grey to lavender. Hunter's Arrow Storm is dark (half its
pixels under 0.3 lightness), so its glow cut is on saturation with a low lightness. Every spell but Arrow Shield is
gone within a second, so all the lights fade out over 0.7 s.

**Skipped**, the user's call: Archer's Escape, and the main attack, which has no models anyway.

## Playtest: Assassin and Ninja (2026-12-02)

The fourth capture session, the same way: debug build, `custom_model_data` from the 2026-11-23 pack, which matched
live. Every part is an `oak_boat` item display (`item_display: "gui"`).

| Spell | Assassin | Ninja | What the capture shows |
| --- | --- | --- | --- |
| Spin Attack | 1 model 31944, 8 frames (`53d341cf`, `d5a53ef3`, `e4142097`, `5f300a39`, `00741312`, `ba9d3e2e`, `7ff2a146`, `483d44e8`) | 31945, 8 frames (`25a5aec7`, `07fd67fc`, `6390eeb4`, `2d0d51d9`, `4a3b6ec4`, `bd3a4cc0`, `cd75c8e4`, `45d289a2`) | A big circular slash around the caster (256×256 texture), 8 ticks. Assassin's is cream, Ninja's crimson and dark red. |
| Multihit | 1 model 21109, 6 frames (`608102aa`, `505ba1a4`, `6bd0fc18`, `9d6b5eec`, `ab19d5fa`, `161b0762`) | 21110, 6 frames (`b96ac22d`, `9a932dcf`, `45e533ba`, `d86b2956`, `2c4513a5`, `721a29c2`) | Claw slashes at the target, 6 ticks a hit, a few hits a cast. Assassin's are pale pink, Ninja's crimson. |
| Smoke Bomb | 3 models 30949-30951 (`7ed386a5`) | 30955-30957 (`c79ab311`) | A bomb thrown at the target, there a few seconds (one 32×32 texture each). Assassin's is grey stone with sage green bands, Ninja's black with gold bands. The smoke is particles. |
| Dash | nothing | nothing | No models. |
| Main attack | 1 model 7983, 8 frames (`7e00a1fd`, `f873eb19`, `8a5bfb6b`, `dd7c7019`, `af6312ef`, `03e9ee8f`, `c49c8781`, `7f743cd9`) | 7984, 8 frames (`2942f962`, `1cd6c73a`, `0f2f5115`, `205074c7`, `1fe60bc8`, `42ec8f94`, `dd2ae3d0`, `b83cf7c4`) | Small slashes (32×32, `billboard: "center"`) at the target, 8 ticks. Assassin's are pale blue, Ninja's grey. Found in automatic captures. |

**Models.** Ninja has models of its own (Assassin's + 1, or + 6 for the Smoke Bomb). The Spin Attack, Multihit and
main attack models each name Assassin's texture first and Ninja's second, and the class picks one, as with Knight.

**A wrong guess.** The pack survey had filed the Spin Attack textures (31950 in the 2026-11-21 pack) under Mage and Dark
Wizard as a "beam", so Spin Attack glowed Mage orange and Dark Wizard magenta in the debug build, on its first frame
only. Those lines are gone.

**The look**, the user's calls: the base spells are mostly plain blade swipes, and a swipe shouldn't light the ground,
so Assassin's Spin Attack, Dash and both main attacks are left alone. Ninja's Spin Attack keeps the look the wrong guess
gave it by chance: only its first frame is in the table, so the crimson light blinks on and fades in 0.25 s, which
suits its mix of dark and light. Lighting all eight frames was tried and looked worse. Multihit (a dim light, 0.4,
fading over 0.7 s) and the Smoke Bombs' bands (a small light, 0.4) are still being tried out.

## Playtest: Shaman and Skyseer (2026-12-02)

The fifth and last capture session of the base spells, the same way: debug build, `custom_model_data` from the
2026-11-23 pack, which matched live. Every part is an `oak_boat` item display (`item_display: "gui"`).

| Spell | Shaman | Skyseer | What the capture shows |
| --- | --- | --- | --- |
| Totem | ring 33716-33717 (`7b8aec28`), arcs 33722-33736 even (`e994a036`, animated), body 33751 | ring 33720-33721 (`c6b86681`), arcs 33723-33737 odd (`194377cc`), body 33752 | The carved wooden totem (22 elements, scaled 14×) lands about 1.2 s after the cast, with a green burst (9 models 33755-33763 scaled 112×, a 13-frame flipbook, the same for both classes). A thin ring 25 blocks wide lies on the ground around it (scaled 312×) and a dozen arcs rise around it (`billboard: "vertical"`), for about 8.5 s; the totem stays about 10 s. Shaman's ring and arcs are lime and green, Skyseer's aqua. |
| Aura | 3 models 1835-1837, 15 pellets a cast (`6652f6e1`) | 1844-1846 (`5cee76a5`) | Pellets of three streaks stretched 10× along their length, each riding a carrier entity, sent out from the totem together: all 15 are always as far from it, from 1.7 to 16 blocks at 0.57 blocks a tick, gone after about 1.3-1.6 s. Shaman's are green, Skyseer's tan, rust and teal. Each model names four textures; 1838 (lavender) and 1841 (red) weren't drawn. |
| Uproot | a burst of 39 models 34614-34652, 5 frames (`8b58907a`, `4d6972ee`, `4d51f1d9`, `727ab3f7`, `67407d62`) | 34653-34691, 5 frames (`b5785d82`, `0a9a1001`, `fad34404`, `5d0298a2`, `3a0ea6fa`) | All 39 parts appear in one tick at the target (`billboard: "center"`, scaled 80×), 5 ticks. The path there is particles. Shaman's are lime-green sprouts, Skyseer's teal glyphs. |
| Haul | nothing | nothing | No models. |
| Main attack | 4 models 28886-28889 (`abb2a7fe`) | 28890-28893 (`32d01007`) | A thin line a hit (16×16, scaled 24×), about 1 s. Shaman's goes from purple to lime, Skyseer's from teal to gold. Found between the casts. |

**Models.** Skyseer has models of its own for every part but the Totem's landing burst (Shaman's + 1 for the ring and
arcs, + 9 for Aura, + 4 for the main attack, + 39 for Uproot). The Uproot and main attack models each name Shaman's
texture first and Skyseer's second, and the class picks one, as with Knight. The named `wynn/spell/shaman_totem_*` and
`skyseer_totem_*` textures weren't drawn: the totem is a hashed rig like every other spell.

**Pets.** The user's summoned pets (passengers of the player, 3995-4001, 18592-18599 and 38137-38147) animate every
tick, which kept every capture open for its full 30 seconds and swallowed the first cast. Dismiss pets before a
playtest.

**The look.** Every part is thin, bright line art, so one cut on lightness (0.30-0.45) makes all of it glow but its
darkest ends. The Totem's ring lights a band along itself and its arcs only glow (below). Aura has a kind per class
(green, warm gold), a ring light growing with its pellets (below); Uproot has a green kind for Shaman and shares
Hunter's Arrow Bomb cyan kind for Skyseer; the main attack has a dim one (0.4), like
Teleport's. All fade out over 0.7 s.

**The Totem flickered** at first. Its ring and arcs spread over 25 blocks, so they light the ground as about ten small
lights, one for each 8-block cell they fall in, and these popped on and off as the arcs came and went. The user liked
that the light follows the small effects, but not the flicker, and one Totem took most of the 16 light slots, so Aura
and Uproot cast near it landed in its slots and mixed with it. Tried, in order, each dropped:

1. Fading in (0.5 s) and out (1.0 s), and gliding (0.2 s) instead of jumping, with the small lights kept: smoother,
   but still too many lights.
2. The whole Totem as one light, gathered in 32-block cells: it drifted. The arcs outweigh the ring in the average,
   come and go, and are vertical billboards set off their anchor, so their corners swing round by several blocks as
   the camera turns.
3. The ring alone as one light in the middle: steady, but the middle shouldn't be lit.
4. No light at all, the ring and arcs glowing only: the ring should light the ground too.

**Kept: a ring light along the ring.** The ring spins: every tick the server turns it (`right_rotation` about y) and
shifts it to match, so its middle stays put while the corners of its square sweep round. That spin is also why its
small lights hopped between slots in the first version. Its middle never moves, and the spread of its corners gives
the circle's size: for a square of half-side a, every corner is 2a² squared from the middle, and the circle (radius
127.4 px of 128) has radius a. So for ring kinds (29 Shaman, 30 Skyseer) the vertex shaders also add each vertex's
squared distance from its cell's corner (`wynn_spell_img` texel 5), the fade pass turns that into the mean squared
distance from the middle, and deferred shading lights by the distance to the circle: a band of light along the
ring, none in the middle. Ring kinds use 40-block cells. The corners sweep a circle about 36 blocks across, so a cell
edge crosses nearly every ring and its corners keep moving from one slot to another. The first ring light merged the
slots the corners had just left too, which were fading with stale positions, so the band drifted and seemed to fade
and come back over the Totem's 10-30 s. Now a ring's stale slots are dropped while a live one is near: the live
slots always add up to the whole ring (merged twice, with their spreads), and it fades only once all of it is gone.
Two Totems of one kind less than 40 blocks apart share a light.

**Aura is a ring light too** (the user's idea): its 15 pellets fly out together, always the same distance from the
totem, so instead of lighting each pellet (many slots, spread over the cells they cross) it lights a band along the
circle they make, growing with them. For these parts the radius is the square root of the spread itself, not of half
of it as for the square ring. Shaman's Uproot, which shared Aura's green kind, has kind 31 of its own for that, the
last of the range.

**Exclusive slots.** A light's slot used to be a hash of its kind and world cell, modulo 16, so two lights could
land in one slot and add up into a light between them. Aura and the Totem ring, centred on the same spot, made that
likelier. Now each vertex claims its hashed slot with a key for its kind and cell (`imageAtomicCompSwap` on texel 4,
the kind moved to texel 6), or takes the next free one; with all 16 taken, the light is left out. The arcs glow only
(kind 24, both classes), which takes no slot, and Aura (from the totem) and Uproot (usually shot at it) light the
middle when they're cast (the user's call: the lit ring is the area's clear edge, which helps in play). The
machinery for 1 and 2 (per-kind fade-in, gliding) is gone again.

**Skipped:** the totem's wooden body, the landing burst (one texture for both classes), and Haul, which has no models.
The user first had Uproot down as particles only, then saw its burst at the end: only the burst is lit, the path isn't.

## Survey tooling (debug build)

With a file named `wynn-photon-spell-debug` in the config folder, the mod (`client/SpellDebug.java`):

- logs every spell cast, read from the action bar, and with Wynntils the class, whether it is the reskin and the
  ability-tree nodes (see "Capture tooling" below; without Wynntils, captures still start and are named);
- **captures** what follows: every display entity and armor stand within 24 blocks that appeared at most 1 second
  before the capture started, when it appears (its full data: item and `custom_model_data`, transformation,
  interpolation and teleport times), changes and goes, and the textures drawn on item models meanwhile, with their
  pixel hashes and spell table entries. A capture starts on a cast, or when a display entity appears within 12
  blocks, and ends 3 seconds after the last change, or after 30 seconds;
- writes each capture as a datapack function, `wynn_spell_capture:c<n>/start`, which replays it tick by tick where it
  is run, for the dev client and the screenshot tests;
- uses the spell table's candidates.

Everything goes to `wynn-photon-spells/` in the game folder (`spells-<time>.log` and `datapack/`). The per-entity
lines (`new`, `change`, `move`, `gone`) go to that log only; casts, capture starts and ends and textures go to the game
log too. The log is flushed once a second and at the end of each capture.

**Lag in busy places (fixed 2026-12-02).** The first live test of the ability-tree tooling, a Warrior cast in a town,
lagged the game badly: the capture tracked every display entity within 24 blocks, the town's animated props and NPC
rigs included, and wrote 2,000 to 4,400 lines a second to the game log and its console, and to the spell log flushed
line by line, all on the render thread (59 MB in two minutes). Captures now leave out entities that were there before
the cast, keep the per-entity lines out of the game log and flush once a second. Spell parts spawn with the cast, so
nothing of them is lost. The debug build is still for playtests, not for judging frame rates.

**Candidates without the debug build.** A file named `wynn-photon-spell-candidates` in the config folder (and no
`wynn-photon-spell-debug`) makes the candidates glow and light without any logging or captures
(`SpellTags.CANDIDATES`), to judge spells and their cost as players will see them. Rename the debug file aside (for
example to `wynn-photon-spell-debug.off`) rather than deleting it, to switch back.

## Capture tooling (2026-12-02)

Built for the ability-tree playtests, where every spell has variants. Everything here is debug only (the
`wynn-photon-spell-debug` file); a build without the file does nothing new.

**Captures name themselves.** When a spell goes off, Wynncraft shows "&lt;spell&gt; Cast! -&lt;n&gt; ✺" on the action
bar. The debug build reads it (`client/mixin/ActionBarPacketSpellMixin` hands every action bar packet to
`SpellDebug`), so a capture is named after the spell and its cost without a word in chat. With Wynntils, its own cast event (which reads the
same message) adds the class, and the two reports of one cast are merged. The old rule stands: a cast names a capture
only if it comes within 20 ticks of the capture's start, so the label belongs to the cast that opened it; a later cast
inside a running capture is logged but renames nothing. The same spell cast again while its message is still up is not
seen (Wynntils has the same limit), so space casts a couple of seconds apart.

**The ability tree goes into each capture.** Wynntils keeps every character's unlocked ability-tree nodes, read from
the tree's screen whenever it is opened and saved between sessions (`Models.AbilityTree.getUnlockedAbilities()`). The
debug build fetches that list by reflection when a cast names a capture and logs it as `ability tree: <n> nodes: ...`
(also a comment in the replay function). Open the tree once per character, and again after every change, or the list
is stale. Nothing of Wynntils is needed or bundled; without it, captures are still named from the action bar.

**Log lines carry the model up front.** `new` and `change` lines now begin with `item=<item> cmd=<n>` (and `colors=`
when the part is tinted), because the full data is cut at 1500 characters and a rider's data comes before its
vehicle's.

**`survey.py report <log> <map.json>`** turns a capture log into the survey's raw material: per capture its label, the
casts and ability-tree nodes, then every part grouped into rigs (consecutive models with one texture), with how many
parts, when they appear and how long they live, their scale and billboard, and for each flipbook step seen the model's
textures and pixel hashes from the map (`*` marks the ones the texture log saw drawn, which picks base or reskin). It
ends each capture with a draft table row: `| <spell> | 8x rig of 4 models 4248-4251, 8 frames (hashes) | 12 entities,
0.5 s |`. Give capture numbers after the map to see only those; pass `-` for the map to skip it. It reads older logs
too, by finding `custom_model_data` in the data (`colors` may come first).

**`survey.py frames <map.json> <item ID> <cmd or hash> --name "<comment>" [--candidate] [--slot 0]`** prints the
`spells.txt` lines for a flipbook: it follows the part through the pack's models at cmd, cmd + 65536, … for as long as a
model sits at exactly that value, and prints one `pixels` line per frame. Models with two texture slots (base class
first, reskin second) print both unless `--slot` picks one. Checked against the playtests: Bash 8 frames, Uppercut 7,
War Scream 9, the Warrior main attack 6, all as captured. Heal (8), the Meteor sparks (10) and Mage's Meteor ring
(12) each have one frame more in the pack than the captures saw; the extra frames are real pictures that the parts die
before reaching, so listing them costs nothing.

**`survey.py variants <map.json> <cmd or hash> [--spread 64]`** lists the models around a part in runs, with their
frame counts, textures and how many share the part's geometry. Whether ability-tree variants can be found offline in the
2026-11-23 pack: partly. Every spell surveyed so far keeps all its parts in one contiguous block (Meteor 20382-20412,
Totem and Uproot 33720-33763, Bash 4248-4255, Heal 13609-13646), so the unexplained runs right next to a spell are the
best candidates for its variants: a 7-frame flipbook with base and reskin textures at 20418-20422 beside the Meteor, a
9-frame one at 4218-4219 beside Bash, a 16-frame one at 13648-13649 beside Heal, a 10-frame one at 33753-33754 beside
the Totem. Two texture slots (base, reskin) mark class content. But the pack's names are hashes (`w<cmd>` models,
`item/w<n>` textures), so nothing in it says which node draws what, or whether a run is a variant at all; a capture with
the node in the tree is still what identifies it. `variants` narrows where to look and what to watch for.

**`survey.py tree <out.html> <log folder>`** is the ability-tree tracker: one HTML page with a tab per class (base and
reskin together, as the tree is shared). It takes every class's complete tree from Wynncraft's public API
(`api.wynncraft.com/v3/ability/tree/<class>`, no key, cached for a day in `ability-trees/` next to the page; Wynntils
downloads the same data) and checks it against every log in the folder. A node counts as **captured** when its spell
was cast while it was unlocked: the node's spell is the class spell its description names most often (or "Main
Attack"), and the four spell nodes count whenever their spell is cast, so the logs from before the tree was logged
still cover the base spells. A node that was unlocked in some capture but whose spell wasn't cast is **unlocked, not
cast**; white nodes and "Cheaper ..." nodes start as **stat**: they change numbers (damage, mana cost, range), never
a spell's models, so there is nothing of them to capture. **Capture order is by node colour**, the colour the node
has in game (the API's icon): red nodes and the three archetype ultimates first, as they change spells the most, then
yellow, then purple, then blue. The page draws each node's colour as a bar along the bottom of its cell, counts what's
left by colour, and sorts the list of nodes left by it. The page draws the nine pages
as in game, 9×6 slots each, coloured by state, with the spell nodes outlined; click a node for its description and
the captures (log and capture number, for `report`) that cover it. Below is the list of what's left. Since a node's
spell is a guess from its text, and some nodes change nothing visible, a `node-marks.txt` in the log folder overrides
the logs, one node a line: `mage Shooting Star = none` (checked, no visuals), `= done` or `= skip`, with an optional
comment after. Run with `--refresh` to fetch the trees again after an update.

**A playtest, then:** open the ability tree with Wynntils, cast each variant a few seconds apart somewhere with no other
display entities within 12 blocks, then run `report` on the log, `variants` on any part that isn't in `spells.txt` yet,
and `frames` to paste the chosen part's lines with its kind's ID. Regenerate the tracker to see what's left.

**Not verified in game yet** (built 2026-12-02, no playtest since): the action bar read (the pattern is Wynntils'
`SpellCastSegmentMatcher`) and the merge of the two reports of one cast. The first version read the action bar in
`Gui.setOverlayMessage` and saw no cast in the first live test (2026-12-02): Wynntils takes the cast message out of
the action bar before it gets there, to show it in an overlay of its own. It now reads the packets, before Wynntils.
The Wynntils cast and the ability-tree hook did work in that test: 12 casts logged their nodes, and all 36 node names
matched the API's. `report` was tested on the 2026-12-02 Shaman logs, `frames` and `variants` on the 2026-11-23 map.

## Live test: a raid (2026-12-02)

The first live test of the settings page and the cheaper lights, with the candidates file and no debug logging (see
"Candidates without the debug build"), on the default settings: the base spells looked good, and a whole end-game raid
with a full party ran with no lag. But many spells in the raid had no light: end-game players have filled-out ability
trees, so most of what they cast are ability-tree variants, whose parts aren't in the spell table yet. Only the base
spells' parts are. So the raid says little yet about the cost of many lights at once; test a raid again once the
end-game spells (red nodes and archetype ultimates first) are in.

## Limits and open questions

- **Scope** (decided 2026-12-01). This edits Photon's entity vertex shaders (`gbuffers_all_solid.vsh`,
  `gbuffers_all_translucent.vsh`), which `wynn-rp-blocks.md` otherwise leaves to WynnIris. Spell lights are
  Wynn-Photon's own exception to that rule (its rule 7): the edits are small and away from WynnIris's anchors, and are
  tested with WynnIris on live. Nothing is offered upstream to WynnIris.
- **Other spells** need only their texture names or pixel hashes in `SpellTags` and a light color. Every spell is
  modelled (confirmed in play), so all of them can work the way Meteor does. Particles a spell adds on top are drawn
  by the particle programs and can't be tagged.
- **Reskinned spells** have hashed texture names that change every release. They are matched by a hash of their
  pixels instead (below), but each one has to be found first, by casting it with the debug log on.
- **The plan for the other spells** is in [SPELL_LIGHTS_PLAN.md](../SPELL_LIGHTS_PLAN.md).

## Found on live: Dark Wizard's Meteor

The first live test, as Dark Wizard (the Mage reskin), showed no light: Wynncraft never drew `wynn/spell/meteor_*`.
A debug log (a file named `wynn-photon-spell-debug` in the config folder makes the mod log every new texture drawn on
item models near the camera) found the reskin's texture: `item/w-672617585612035381`, a 128×512 animated sheet of
dark purple rock and magenta fire. It is used by four tiny `oak_boat` models, `custom_model_data` 20392-20395, each a
fraction of a block: **reskinned spells are rigs of small parts that the server scales and moves**, one display entity
per part.

Hashed names change every release, so the mod matches this texture by a CRC-32 of its pixels (`SpellTags.pixelHash`,
`0x09101c92`), which survives renaming as long as the art stays the same. The debug log prints each texture's hash.
It got its own ID, 10108 (now 10131, spell kind 3), with a magenta light. Its rock is dark but up to 0.9 saturated, so the glow also needs a
lightness of at least 0.12-0.25; every fire pixel is at least 0.3 light. In the test world two of its parts, scaled up,
glow and light the pad magenta.

`meteor_1` (purple) exists in the pack but wasn't drawn for Dark Wizard on live.
