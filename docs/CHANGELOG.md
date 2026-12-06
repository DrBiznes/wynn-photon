# Changelog

Every version so far patches Photon v1.4.

## 0.11.0

**Added**
- Spell lights (experimental): Mage's Meteor glows, only on its fire and cracks, and lights up the ground around it, orange for Mage and magenta for Dark Wizard, with or without Photonics. Spells are recognised by their pictures, so they keep working when Wynncraft renames its textures. The Wynn-Photon mod tells the shader which models are spells, so it needs the mod. "Spell Strength" on the Spells (Experimental) page sets the strength; 0 turns it off. See `docs/research/wynn-spells.md`.
- Several spells at once each get their own light: two meteors no longer share one light between them.
- Spell lights fade out instead of vanishing with the spell.
- A "Spells (Experimental)" page under the Wynn-Photon page: switch spell effects or only their lights off, set their strength, switch main attack lights and each class's lights off (they still glow, under "Class Lights"), and limit how far away spells give light (Spell Light Range, 48 blocks) and how many lights shine at once (Max Spell Lights, 16). Spells further away fade out instead of blinking off.
- Spells are off by default while they are experimental: turn on "Spell Effects" on the Spells page. While it is off they cost nothing: the mod stops looking for spell models, and the shader leaves out the spell lights' pass and images.

- Debug build only, for now: Mage's and Dark Wizard's Teleport, Ice Snake, Heal and main attack glow and light up the ground (cyan for Mage, magenta for Dark Wizard), and so do the Meteor's beam, ring and sparks. Teleport and the main attack have a dimmer light that fades out slowly, so they don't flicker.
- Debug build only, for now: Warrior's and Knight's Bash, Uppercut and War Scream glow and light up the ground: a pale steel light for Warrior's slashes and a white one for Knight's, orange for Warrior's War Scream and silver for Knight's. They vanish within half a second, so their lights fade out slowly. Charge draws nothing to light, and the main attack, a sword swipe, is left alone.
- Debug build only, for now: Archer's and Hunter's Arrow Storm, Arrow Bomb and Arrow Shield glow and light up the ground: green for Archer's Arrow Storm and indigo for Hunter's Arrow Storm and Arrow Shield, cream for Archer's Arrow Shield, an orange blast for Archer's Arrow Bomb and a cyan one for Hunter's. Hunter's Escape has a dim lavender light. Archer's Escape and the main attack, which draws no models, are left alone.
- Debug build only, for now: Ninja's Spin Attack glows crimson and its light blinks on and fades fast. Assassin's and Ninja's Multihit glow (pale pink, crimson) with a dim light, and so do the Smoke Bombs' bands (sage green, gold) while they fly; these two are still being tried out. Assassin's Spin Attack, Dash and both main attacks, plain blade swipes or nothing at all, are left alone.
- Debug build only, for now: Shaman's and Skyseer's Totem glows, its area ring and rising arcs lime for Shaman and aqua for Skyseer, and the ring lights the ground along itself, lime or aqua, a clear edge of the Totem's area, while the middle stays dark. Uproot's burst at the target lights up green or cyan. Aura's pellets glow and light a ring that grows with them as they fly out, green for Shaman and warm gold for Skyseer, and the main attack has a dim lime or teal light. The totem's wooden body, its landing burst, Haul and Uproot's path are left alone.

**Fixed**
- Debug build only: Assassin's and Ninja's Spin Attack no longer glow Mage orange and Dark Wizard magenta. The pack survey had guessed their texture was a Mage beam.

**Changed**
- The Wynn-Photon settings are tidied into pages of their own, as Euphoria Patches does for Complementary. The main shader menu gets one row on top: Wynn-Photon's version and "Configure Wynn-Photon >". Photon's own pages are back exactly as Photon has them. The Wynn-Photon page links Lighting (Minimum Light, Player Light, Light Blocks), Sky (the cubic sun and moon, Vanilla Sun and Vanilla Moon, and a Meteors page), Blocks (candles, enchanting tables, magma, emeralds, chests), Mod Options (Photonics Sky Fill, WynnVista Effect Edges) and Spells (Experimental). No setting is renamed, so everyone keeps theirs; only some labels are shorter where the page already says what they are about.
- Spell lights cost less: the lights are merged once a frame instead of for every pixel, and a light no longer reaches every pixel on screen, only those near it.
- Debug build only: Mage's main attack beam has a kind of its own, apart from Teleport, so it can be switched off with the other main attacks.

**For developers**
- The spell table is a data file, `wynn_photon/spells.txt`: adding a spell needs no Java. Spells have their own item IDs, 10128-10191 (64 kinds, 34 used), one per look (glow rule and light colour, in `include/misc/wynn_spells.glsl`).
- The spell debug build (a `wynn-photon-spell-debug` file in the config folder) logs every cast Wynntils sees, captures the display entities that follow, and writes each capture as a replayable datapack function, in `wynn-photon-spells/` in the game folder. It also uses the table's candidates, parts found in the server pack but not yet seen cast. Its texture log now finds parts scaled up many times, like Heal's circle.
- Spell lights are part of Wynn-Photon, not WynnIris (decided 2026-12-01); `CLAUDE.md` and the scope docs have the exception.
- Spell capture tooling for the ability tree (debug build): captures name themselves from the action bar's cast message and log the ability tree's unlocked nodes from Wynntils. `tools/spell-survey/survey.py` gained `report` (a capture log into draft survey rows), `frames` (a flipbook's `spells.txt` lines), `variants` (the models around a part) and `tree`, the ability-tree tracker: an HTML page of every class's tree, from Wynncraft's API, coloured by which nodes the captures cover, with each node's colour in the tree and the nodes left sorted by it: red and the archetype ultimates first, then yellow, purple and blue. White nodes, stats and costs, change no models and aren't captured. See "Capture tooling" in `docs/research/wynn-spells.md`.
- The spell debug build no longer lags in busy places: captures leave out the display entities that were there before the cast, such as a town's animated props, write their per-entity lines to the spell log only, and flush it once a second.
- Tested on live (2026-12-02): a whole end-game raid with no lag on the default settings. Many raid spells had no light yet: they are ability-tree variants, not in the spell table so far.
- The spell survey's capture and logging tools moved out of the mod into a dev-only add-on, `wynn-photon-spelldebug` (`gradlew spellDebugJar`), installed next to Wynn-Photon for playtests in place of the `wynn-photon-spell-debug` config file. The mod itself only recognises spells.
- A `wynn-photon-spell-candidates` file in the config folder makes the spell table's candidates glow and light without the debug build's logging and captures, to judge spells and frame rates as players will see them.
- `testworld/spell_stress_test.txt` and the hidden option `WYNN_SPELL_STRESS_TEST` time the spell lights' worst case, every slot lit around the camera (see "The spell lights' cost" in `docs/DEVELOPMENT.md`).

## 0.10.3

**Added**
- Held liquid emerald emits green light (torch brightness). Works with and without Photonics. Set by "Emerald Glow Strength".

**Changed**
- Meteors are rarer.
- Enchanting table light: brighter (just under torch level) and paler blue.

**Fixed**
- Meteors now fade in and out instead of disappearing abruptly.
- Meteors no longer disappear mid-flight when the server clock lags.

## 0.10.2

**Added**
- Meteors in the night sky: shooting stars, bright meteors, rare fireballs and the odd night-long meteor shower. Everyone in a world sees the same ones. "Meteors", "Meteor Rate", "Meteor Showers" and "Fireballs" on the Wynn-Photon page set them.

**Changed**
- Clouds default to 8× scale instead of 9×.

**Fixed**
- WynnVista: world effects no longer shimmer along block edges. Needs WynnVista 2.2.5. "WynnVista Effect Edges" on the Wynn-Photon page turns it off.

## 0.10.1

**Added**
- Cubic Sun: the sun is now a glowing cube seen from one corner, lit like Photon's sun: white-hot in the middle, where the sunlight comes from, with three faces that cool towards its outline, each in its own tone. "Cubic Sun" on the Wynn-Photon page turns it into a flat square, like the vanilla sun's, with a white-hot centre and a faint warm rim. "Wynn-Photon Sun" turns both off, for Photon's round sun, and "Sun Size" resizes it. Sunlight and shadows are unchanged.
- Cubic Moon: the moon is now a cube of rock. Its phases are which of its three faces are lit: all of them at full moon, none at new moon. "Cubic Moon" and "Moon Size" on the Wynn-Photon page turn it off and resize it. Moonlight is unchanged.
- A small easter egg on the cubic moon, for those who look closely. "Moon Base" on the Wynn-Photon page turns it off.

**Changed**
- Vanilla Sun and Vanilla Moon are off by default again, so the cubic sun and moon show. Turn them on, on the Sky page, to get the vanilla ones back.

## 0.10.0

**Added**
- WynnVista support: clouds now sit properly in front of WynnVista's world effects, like the Mount Wynn smoke plume, without flickering or specks. Needs WynnVista 2.2.4 or later.

**Changed**
- Enchanting tables now glow blue instead of purple, to match their texture.
- Vanilla Sun, Vanilla Moon and Galaxy are now on by default, which suits Wynncraft's look. You can turn them off on the Sky page.
- The pack is now built with [ShaderPatcher](https://github.com/EuphoriaPatches/ShaderPatcher), the library behind Euphoria Patcher, so installs are more reliable.
- Wynn-Photon now needs an unmodified copy of Photon. The zip from Modrinth works as is.

**Fixed**
- A Photon zip added right after a failed install is now always picked up.

## 0.9.0

**Added**
- Player Light: the player lights their surroundings as if always holding a torch, like the light radius in Diablo. "Player Light" on the Wynn-Photon page (0-8×, default 0, off) sets it: 1× is as bright as a torch, and higher values are brighter and reach further. A torch or lantern you really hold counts towards it, so it doesn't double up. It works with Colored Lights and with Photonics, and casts no shadows.

## 0.8.0

Initial public release.

**Added**
- Clear install errors. When the Wynn-Photon pack can't be built, the log and a new `shaderpacks/_0WYNN_PHOTON_ERRORS.txt` say what was found, what is needed and how to fix it, with the download link. They tell apart a missing Photon, a broken or half-downloaded zip, Photon unzipped into an extra folder, a newer or older Photon, an edited Photon, and a folder already using the pack's name. The file is deleted once the pack is built.
- No restart needed: after a failed install, Wynn-Photon watches the shaderpacks folder while the game runs. Drop in the Photon zip and the pack is built as soon as the download finishes. If Iris was using Photon or an older Wynn-Photon pack, it switches to the new pack and reloads; otherwise the pack shows up in the shader pack menu.
- Toasts in the top-right corner when the Wynn-Photon pack is installed or updated, or when it can't be built. `showNotifications` in `config/wynn_photon.properties` turns them off.

**Changed**
- Your shader settings carry over to a new Wynn-Photon version even when an option is renamed or removed. They also carry over from your last Wynn-Photon pack when Iris was using a different pack.
- The shaderpacks folder is created if it doesn't exist yet.
- Wynn-Photon's own code is now under the MIT licence. Photon's parts of the patches stay under Photon's licence.

## 0.7.0

Dark places keep their detail, and more Wynncraft blocks shade as what Wynncraft draws.

**Added**
- Minimum Light: every surface gets a small light that fades away where other light is brighter, so dense cities at night and cave roofs far from any light no longer go nearly black. Daylight and lit rooms don't change. "Minimum Light" on the Wynn-Photon page (0-4×, default 0.5×) sets it; 0 turns it off.
- Photonics Sky Fill: with Photonics, shade, forests and overhangs were much darker than without it, because Photonics' traced light is weak there. Photon's own sky light now fills in where the traced light falls short. "Photonics Sky Fill" (0-2×, default 1×) sets it; 0 turns it off.
- Enchanting tables cast a faint purple light, and their blue inlay glows softly. "Enchanting Table Glow Strength" (0-3×, default 1×) sets it; 0 turns it off.

**Changed**
- The cave check (cave fog, extra vignette, a darker horizon and clouds) now goes by how much sky you can see, not by height. Before, roof and tree shade near the sea counted partly as a cave, and high caves such as the Sky Islands and Canyon of the Lost never did.
- Light blocks reach further: the vanilla light's falloff now defaults to Linear, so the light from Wynncraft's invisible light blocks is softer at the source and reaches roofs and far walls.
- Pistons and TNT shade as wooden crates, purpur as dark wooden planks, and water and powder-snow cauldrons as the same wooden tub as the cauldron.
- Iron doors shade as Wynncraft's cream painted doors instead of chrome.
- Emerald blocks glow about a third as much as before, to match the faint light they cast.

**Fixed**
- "Sky Light Strength" now works without Photonics. Photon only read it with Photonics on.
- Lava cauldrons: only the lava glows now, not the whole wooden tub.

## 0.6.0

Wynncraft's sea level, and light from Wynncraft's invisible light blocks with Photonics.

**Added**
- "Light Block Strength" on the Wynn-Photon page (0-3×, default 1×) scales the light from invisible light blocks, with and without Photonics.

**Changed**
- Sea level is Y 33, Wynncraft's sea level, instead of Photon's 63. Fog, haze, block-light fog, clouds and cloud shadows along the coast now sit where they should.
- On open ground the light from invisible light blocks fades out by day, so Wynncraft's paths no longer have bright pools of light on them at noon. Caves keep it all day, and everything keeps it at night.

**Fixed**
- With Photonics, caves and rooms lit only by Wynncraft's invisible light blocks were black. Photonics can't see those blocks, so their vanilla light is now mixed back in where Photonics' light is weak.

## 0.5.0

A Wynn-Photon settings page, and faintly glowing chests.

**Added**
- A Wynn-Photon page in the shader menu, next to Post-Processing: Emerald Glow and Chest Glow (each with a strength, 0.25-3×), Candle Light Strength (0-2×) for sconces and candelabras, and Magma Glow Strength (0-2×) for magma and molten rock. Each strength scales both the glow and the light the block casts, with and without Photonics.
- Chests and trapped chests glow faintly, a little brighter on the latch and trim, so they're easier to spot in dark caves. With Photonics they also cast a faint light.

## 0.4.0

Fixes from comparing Wynncraft's block textures with Photon's materials.

**Changed**
- Magma is redder and a little dimmer, and only its cracks glow, to match Wynncraft's near-black magma.
- Quartz shades as polished white building stone instead of a mirror.
- The iron block is a little less reflective. Gold and the other metals are unchanged.
- Glowstone casts a pale yellow light instead of the lantern's orange, held in hand too.
- The beacon casts a pale teal light instead of blue.
- Unlit sconces and candelabras shade as an iron holder with wax candles.
- Sticky pistons and cauldrons shade as wood (Wynncraft's crate and tub), and daylight detectors as wooden book stacks.
- Clouds default to 9× scale instead of 10×.

**Fixed**
- Redstone dust no longer glows or casts red light. Wynncraft builders use it as blood stains.

## 0.3.0

Brighter candelabras, glowing emeralds and more Wynncraft material fixes.

**Changed**
- The four-candle candelabra casts a brighter, lantern-strength light.
- Emerald blocks glow faintly green and cast a faint green light. Emerald ore glows only in its green specks.
- Murky water has a smooth, glossy surface.
- Nether bricks, which Wynncraft uses as dark street bricks, are no longer glossy.
- Obsidian keeps only a faint, rough sheen.
- Iron trapdoors are no longer reflective.

**Fixed**
- Two-block-tall crops no longer split apart at the middle when they sway.

**Removed**
- The enchanting table's purple light. Wynncraft draws it as a stone table with nothing that glows. (0.7.0 brings back a fainter one.)

## 0.2.0

Candelabras, spike traps, vine blocks and molten rock look like what Wynncraft draws.

**Changed**
- Lit candelabras light like candles, with a warm orange light where only the flame and wax glow.
- Wynncraft's vine blocks each get their own material: the iron chain is metal, the rope is soft, dead leaves are leaves, and cattails, dead plants and hanging crops sway like small plants.
- Molten rock glows in its embers and casts a dim ember light.
- Dark cobblestone slabs shade as stone instead of wood.

**Fixed**
- Spike traps no longer glow red. They shade as metal.
- Spawners and wooden activator and detector rails lose their wrong lights.
- Voxy: distant terrain shades the same as nearby terrain. Most of it shaded differently at a distance before.

## 0.1.0

First version.

**Added**
- Wynn-Photon builds `photon_v1.4 + WynnPhoton_<version>` at launch from an unmodified Photon v1.4 in your shaderpacks folder, as a zip or a folder under any name. If Iris was using Photon or an older Wynn-Photon pack, it switches to the new pack and copies your shader settings. Older Wynn-Photon packs are deleted, and folders Wynn-Photon didn't create are never touched.
- Two settings in `config/wynn_photon.properties`: `selectPatchedPack` and `deleteOldVersions`.
- Redstone torches light like Wynncraft's candle sconces: a warm orange light where only the flame and wax glow, standing, on walls and held in hand.

**Changed**
- Colored lights are on by default, so the sconce light shows without changing settings.
