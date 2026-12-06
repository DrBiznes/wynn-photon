# Changelog

Every version so far patches Photon v1.4.

## 0.11.0

**Added**
- Spell lights (experimental, off by default): Wynncraft's spells glow and light up the ground and walls around them, with or without Photonics. Turn on "Spell Effects" on the "Spells (Experimental)" page. All five classes' base spells, reskins included, each in its own colour:
  - Mage and Dark Wizard: Meteor (its rock, beam, ring and sparks), Teleport, Ice Snake, Heal and the main attack beam. Orange and cyan for Mage, magenta for Dark Wizard.
  - Warrior and Knight: Bash, Uppercut and War Scream. Steel and orange for Warrior, white and silver for Knight.
  - Archer and Hunter: Arrow Storm, Arrow Bomb and Arrow Shield, and Hunter's Escape.
  - Assassin and Ninja: Multihit, the Smoke Bomb, and Ninja's Spin Attack.
  - Shaman and Skyseer: Totem (its ring lights the edge of the totem's area), Uproot, Aura (a ring of light that grows as its pellets fly out) and the main attack. Lime and green for Shaman, aqua and gold for Skyseer.

  Plain blade swipes, Charge, Dash, Haul and Archer's Escape are left alone. Spells are recognised by their pictures, so they keep working when Wynncraft renames its textures. Ability-tree variants of the spells aren't covered yet. Needs the Wynn-Photon mod, which tells the shader which models are spells.
- The "Spells (Experimental)" page under the Wynn-Photon page:
  - switch spell effects off, or only their lights (glow alone costs next to nothing);
  - set their strength;
  - switch off main attack lights and, under "Class Lights", each class's lights (they still glow);
  - limit how far away spells give light ("Spell Light Range", 48 blocks) and how many shine at once ("Max Spell Lights", 16).

  Lights fade out instead of vanishing with the spell. Spells further away fade out instead of blinking off.
- WynnVista: the shader hands WynnVista its own light, so WynnVista's world effects, such as the Mistwoods mist, turn gold at sunset with the rest of the scene instead of staying white. Needs WynnVista 2.3.0. Without WynnVista it does nothing.

**Changed**
- The Wynn-Photon settings are tidied into pages of their own, as Euphoria Patches does for Complementary. The main shader menu gets one row on top: Wynn-Photon's version and "Configure Wynn-Photon >". Photon's own pages are back exactly as Photon has them. The Wynn-Photon page links Lighting (Minimum Light, Player Light, Light Blocks), Sky (the cubic sun and moon, Vanilla Sun and Vanilla Moon, and a Meteors page), Blocks (candles, enchanting tables, magma, emeralds, chests), Mod Options (Photonics Sky Fill, WynnVista Effect Edges) and Spells (Experimental). No setting is renamed, so everyone keeps theirs; only some labels are shorter where the page already says what they are about.

**Performance**
- Spells cost nothing while they are off: the mod doesn't look for spell models, and the shader leaves out the spell lights' pass and images.
- Spell lights are made for crowds: 16 lights cover about 10 players casting at once, and each light only costs the pixels near it. Tested in a full end-game raid on the default settings with no lag.

**For developers**
- The spell table is a data file, `wynn_photon/spells.txt`: adding a spell needs no Java. Spells have their own item IDs, 10128-10191 (64 kinds, 34 used), one per look (glow rule and light colour, in `include/misc/wynn_spells.glsl`).
- The spell survey's capture and logging tools are a dev-only add-on, `wynn-photon-spelldebug` (`src/spelldebug`, `gradlew spellDebugJar`), installed next to Wynn-Photon for playtests; they are not in the mod. It logs every cast, captures the display entities that follow (named from the action bar's cast message, with the ability tree's unlocked nodes from Wynntils), writes each capture as a replayable datapack function, and turns on the spell table's candidates. A `wynn-photon-spell-candidates` file in the config folder turns on the candidates alone, to judge spells and frame rates as players will see them.
- `tools/spell-survey/survey.py`: `report`, `frames`, `variants` and the ability-tree tracker `tree`. See "Survey tooling" and "Capture tooling" in `docs/research/wynn-spells.md`.
- `testworld/spell_stress_test.txt` and the hidden option `WYNN_SPELL_STRESS_TEST` time the spell lights' worst case (see "The spell lights' cost" in `docs/DEVELOPMENT.md`).
- The light card for WynnVista: `program/wynn_light_card.fsh` (`composite91` in the overworld) writes what the pack's light makes of a white surface into `colortex21`, 32 x 16 (see `docs/DEVELOPMENT.md`). Nothing Photon draws reads it, and it has no option.
- `PatchedPackConsistencyTest` checks that every Wynn-Photon option is on a settings page and that the version badge matches `mod_version`.
- Spell lights are part of Wynn-Photon, not WynnIris (decided 2026-12-01); `CLAUDE.md` and the scope docs have the exception.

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
