# Wynn-Photon

Fabric mod for Minecraft 26.4 that patches the Photon v1.4 shader pack at launch, Euphoria Patcher style. The mod ships only
unified diffs (`patches/`), never Photon itself. See README.md for the user-facing description.

## Layout

- `patches/` holds one unified diff per changed Photon file, mirroring Photon's paths. It is committed.
- `work/` is the editable Photon: base + patches. It is gitignored.
- `.photon/` holds the downloaded Photon zip, its extracted copy (`base/`) and the `work.sha256` snapshot. It is
  gitignored.
- `bundle-format/` holds only `BundleFormat`: the layout of the jar's `wynn_photon/` folder and the marker file's
  name. It is compiled into both `buildSrc/` and the mod, so the build writes the bundle and the mod reads it with
  the same names. Keep it free of Gradle, Minecraft and library dependencies.
- `buildSrc/` holds the Gradle tasks `DownloadFileTask`, `ApplyPatchesTask`, `MakePatchesTask` and
  `GeneratePatchBundleTask`. Its `wynnphoton.gradle.patch` package is the unified-diff parser and applier for
  `patches/`; only the build uses it, and it must need nothing but the JDK, because the root build's `patchToolTest`
  task compiles it again to run its tests (`buildSrc/src/test`) with `gradlew build`. It uses java-diff-utils to
  generate diffs. `GeneratePatchBundleTask` applies `patches/` and has the ShaderPatcher library
  (`com.euphoriapatches:shaderpatcher`) turn the result into the one binary patch the jar ships,
  `wynn_photon/wynn-photon.patch`. The `wynn-photon.properties` marker is part of that patch.
- `src/main/java/com/wynnphoton/` is the mod. The installer runs from the `preLaunch` entrypoint and loads no
  Minecraft classes. Only `client/` (the `client` entrypoint and the install toasts) touches Minecraft; it gets
  results through `Notices`. Iris is reached by reflection (`IrisReloader`), so the mod runs without it.
  `PhotonInstaller` finds the base pack by SHA-256 of its `shaders/` files, has ShaderPatcher (nested in the jar)
  verify the whole pack and build the patched one, and updates `config/iris.properties`. The mod never applies
  unified diffs itself. `shaderpatcher_version` in `gradle.properties` sets the library version for both the mod
  and `buildSrc/`.
- `docs/CHANGELOG.md` has one entry per version. `docs/PROJECT_PLAN.md` holds the roadmap and brainstorm; research write-ups go in `docs/research/`.

## Making shader changes

1. `gradlew applyPatches` rebuilds `work/`. It refuses to overwrite edits that aren't in `patches/` yet; pass `-Pforce`
   only to discard them on purpose.
2. Edit files in `work/`, never `patches/` directly. Mark every edit with a `Wynn-Photon:` comment in the shader
   file.
3. `gradlew makePatches` regenerates `patches/` and checks the round trip.
4. `gradlew build` builds the jar and runs the tests, which patch the real downloaded Photon zip.
5. Add the change to `docs/CHANGELOG.md` under the upcoming version.

`gradlew installDevPack` copies `work/` into the user's shaderpacks folder, which is set in `local.properties`, for
testing in game.
`gradlew dev` starts a Loom dev client (Sodium, WynnIris, Photonics, Voxy, all in `run/`) straight into the test
world, with `work/` junction-linked as the selected shader pack, so edits show after pressing R. Never delete
`run/shaderpacks/photon_v1.4 + WynnPhoton-dev` recursively: it is a link to `work/`. Dev-only mods are
`modLocalRuntime` from Modrinth's Maven; pin a Modrinth version ID when a version number is shared across Minecraft
versions (Voxy, Mod Menu). Wynncraft's CDN refuses downloads outside the game, so the world copies the pack Minecraft
cached in an instance's `downloads/`.
`gradlew lightTest` photographs the test world's light test spots under the option sets in
`testworld/light_test.txt`, unattended, and writes `build/light-test/report.html` with mean luminances (see "The
lighting test" in `docs/DEVELOPMENT.md`). Its harness is the dev-only `lighttest` source set. `gradlew skyTest`
(`testworld/sky_test.txt`) photographs the sun and moon, aimed at them, across times, moon phases, weather and biomes;
`gradlew mapTest` (`testworld/map_test.txt`) photographs the Wynncraft map as Voxy LODs in the "Wynn-Photon Map"
world, which `installMapWorld` builds from a copy of the user's Wynncraft Voxy cache (see "The sky and map tests").
`gradlew installTestWorld` also installs the "Wynn-Photon Test" gallery world and selects the dev pack in Iris (see
`testworld/README.md`). Add an exhibit there for every new block change.

## Rules and gotchas

- Gradle runs on Java 25, because Loom 1.19 requires it (`gradle/gradle-daemon-jvm.properties`). The mod compiles
  with `release = 25`, as Minecraft 26.x requires.
- In a sandboxed shell, Gradle can fail with "Unable to establish loopback connection". Run it with
  `JAVA_TOOL_OPTIONS=-Djdk.net.unixdomain.tmpdir=C:/nonexistent-udsock`. Never put this in the project.
- Patch files must keep LF line endings and trailing whitespace (`.gitattributes`, `.editorconfig`). A blank context
  line is a single space.
- Only text files can be patched. The jar's ShaderPatcher patch could carry binary changes, such as textures, but
  `patches/` and `makePatches` are text-only, so they are not supported yet.
- ShaderPatcher compares the whole base pack, not just `shaders/`. A Photon copy with anything added, changed or
  removed is rejected (`Rejection.EDITED_OUTSIDE_SHADERS` when only files outside `shaders/` differ).
- Bump `mod_version` in `gradle.properties` for each release. The patched pack's folder name includes it.
- Block and item IDs: `10079` was Photon's pink light slot. It is now the Wynncraft candle sconce (lit redstone
  torch and repeater candelabra), and pink was merged into `10078`. `10077` (purple) is now Wynncraft molten rock, and
  purple was merged into `10078` too. `10075`/`10076` are emerald ore/block, and light blue and blue were merged
  into `10074`. `10073` (green, merged into `10072`) is the four-candle candelabra, and `10097` is murky water.
  `10067` (black, merged into `10066`) is the magma block, `10068` (brown, merged into `10070`) is the enchanting
  table, `10054` (the old enchanting table) is glowstone, `10098` is
  quartz, `10099` is the iron block, `10104` is unlit candle props and
  `10105` is chests. `10128`-`10191` are item IDs, not blocks: spell kinds (34 used so far), which the mod tags spell models with
  (`src/main/resources/wynn_photon/spells.txt`, `client/SpellTags.java`, `include/misc/wynn_spells.glsl`;
experimental, see `docs/research/wynn-spells.md`). A non-light Wynn ID that light should pass
  through must also be listed in `is_transparent_block` in `voxelization.glsl`, as `10104` is.
  Before taking another ID, check `block.properties`, `item.properties`,
  `light_colors.glsl` and `ph_lights.json`.
- Wynn-Photon changes terrain only: blocks, block lights, block materials and Voxy. WynnIris (an Iris fork) already
  handles Wynncraft's entity, item, text and sky effects: glints, translucency, alpha-254/251 emissive and shadeless
  pixels, skyboxes, fog. Don't edit Photon's entity, hand or text programs, don't reuse colortex11-13, and keep
  "photon" in the pack name. See "Scope" in `docs/research/wynn-rp-blocks.md`. One deliberate exception: the
  defaults of Photon's own sky options `VANILLA_SUN`, `VANILLA_MOON` and `GALAXY` are on, because Wynncraft's pack
  ships no sun or moon texture and so uses the vanilla ones. `VANILLA_SUN` and `VANILLA_MOON` are off again since 0.10.1,
  for the third exception below. A second exception, for
  WynnVista: `d2_clouds_upscaling.fsh` keeps a cloud distance for WynnVista's world effects in `colortex12.a`, and
  `colortex12` is RGBA16F for it. Nothing Photon reads is changed. WynnVista uses that channel whenever the buffer
  has one, so keep its meaning: blocks to the cloud, 0 for none and on terrain. Also for WynnVista, and outside
  Photon's own files altogether: the pass `program/wynn_scene_distance.fsh` (`composite90` in each dimension), which
  keeps the distance to the scene, anti-aliased over time, in `colortex20` (see "The scene distance for WynnVista"
  in `docs/DEVELOPMENT.md`), switched by `WYNN_VISTA_EDGES`. Nothing else may write `colortex20`. And the pass
  `program/wynn_light_card.fsh` (`composite91`, overworld only), which writes what the pack's light makes of a white
  surface, after exposure, tone mapping and grading, into `colortex21` (32 x 16) for WynnVista's mist (see "The light
  card for WynnVista" there). It repeats `c19_color_grading`'s grading functions: keep the two the same. Nothing else
  may write `colortex21`. A third exception: our own sun and moon
  (`draw_wynn_sun` and `draw_wynn_moon` in `include/sky/sky.glsl`), which `draw_sky` draws in place of Photon's round
  ones. They change the pictures only, not the light, and `VANILLA_SUN` and `VANILLA_MOON` replace them. The sun
  (`WYNN_SUN`) is Photon's sun with the vanilla sun's shape: a square, or with `WYNN_SUN_CUBE` a cube seen from one
  corner. The moon (`WYNN_MOON`) is the same cube made of rock, with phases from which faces are lit. The look follows
  the "Cubic Sun & Moon" resource pack, which is all rights reserved: nothing of it is copied, and both cubes are
  computed. The sun cube is seen exactly from one corner, so that corner, its white-hot part, is the sun's
  direction and Photon's sunlight lines up with it. Everything else on the sun has fixed luminances near the sky's,
  tuned from screenshots, because Photon's tone mapping burns anything much brighter to white and the faces and rims
  are lost; for the same reason the cube's corner sends out a fifth of the light of Photon's disk, or its bloom
  hides the cube. A first version in Wynncraft's pixel-art style (gold rays, texels covering the sky) clashed
  with Photon's look. A fourth exception: meteors
  (`include/sky/meteors.glsl`, `WYNN_METEORS`). They must cost nothing while none is falling, so the sky shader knows
  nothing of them: `gbuffers_skytextured` draws them, the program of the vanilla sun and moon, whose output `draw_sky`
  adds to the sky anyway, behind the clouds. While a meteor is in flight its vertex shader stretches the sun's quad
  (under the horizon at night) over the screen; otherwise it hides every quad that would draw nothing, so no pixel runs
  the meteor code. Don't call `draw_meteors` from the sky or reflection shaders again: even behind a test that is
  nearly always false it cost 3% of a frame of night sky (measure with `-Pframes`, see `docs/DEVELOPMENT.md`). WynnIris
  draws no skybox in Gavel. Meteors fall at random, so test them with
  `gradlew skyTest -Pcases=testworld/meteor_test.txt`: the hidden option `WYNN_METEOR_TEST` draws one of every kind
  side by side, frozen in flight. Which meteors fall depends only on the world day and the time of day, so that
  players in one world see the same ones: don't seed them with anything local (the real date, `frameTimeCounter`).
  Their clock, `wynn_meteor_clock` in `shaders.properties`, is `frameTimeCounter` plus a slowly eased offset to the
  world time, so it is shared but never stutters. Whether a time slot holds a meteor is rolled there too, once a frame
  (`wynn_meteor_rolls_*`); the slot periods and lane offsets in `shaders.properties` must match those in
  `meteors.glsl`.
- Spell lights (`docs/SPELL_LIGHTS_PLAN.md`; the 20 base spells released in 0.11.0, experimental and off by
  default, ability-tree variants still in progress) are part of Wynn-Photon, decided 2026-12-01: they stay in
  this mod and pack, and nothing is offered upstream to WynnIris. They are the one exception to "terrain only" that
  reaches past the sky: spell models glow and give light, and the mod is a runtime mod for them (a client mixin every
  frame, Iris reached by reflection). Photon's entity programs may carry the small spell additions in
  `gbuffers_all_solid.vsh`, `gbuffers_all_translucent.vsh` and `include/vertex/utility.glsl`, and nothing else of
  them changes; test every such edit with WynnIris running on live. The lights fade out through
  `program/wynn_spell_fade.csh` (`deferred4_b` in each dimension) into `wynn_spell_hist_img`. Every spell light works
  with and without Photonics. Playtests use the spell debug add-on, a dev-only mod of its own
  (`src/spelldebug`, built with `gradlew spellDebugJar`, installed next to the Wynn-Photon jar; captures and logs,
  see "Capture tooling" in `docs/research/wynn-spells.md`, and `tools/spell-survey/survey.py`, whose `tree` command
  builds the ability-tree tracker page); judge looks and frame rates with `config/wynn-photon-spell-candidates`
  instead, which uses the `?` candidates without logging.
  The capture and logging tools never go in the mod jar: keep them in `src/spelldebug`, and keep `src/main` to the
  detection a player needs.
- Every light change updates both the colored-light volume (`block.properties` + `light_colors.glsl`) and Photonics
  (`ph_lights.json`). Photonics' built-in defaults list `repeater`, `comparator`, `redstone_torch` and
  `enchanting_table` by name. To remove one of those lights, also add the block to the `"disabled"` override in
  `ph_lights.json`.
- `docs/research/wynn-rp-blocks.md` holds the survey and the ranked build list.
- Wynn-Photon's own shader options live in the Wynn-Photon section of `settings.glsl` and on the pages under
  `screen.wynn_photon` in `shaders.properties` (Lighting, Sky with Meteors, Blocks, Mod Options, Spells), named in
  `lang/en_US.lang`; strengths (`_I`) go in `sliders` too. Like Euphoria Patches for Complementary, Wynn-Photon adds
  only one row to Photon's main screen (its version badge and its page link) and changes none of Photon's pages; put
  a new option on the Wynn-Photon page that matches Photon's page for it. `PatchedPackConsistencyTest` fails if a
  `WYNN_` option is on no page, or if the badge (`value.WYNN_PHOTON_INFO.0`) doesn't match `mod_version`. Renaming or
  removing an option (ours or Photon's) needs a rule in `src/main/resources/wynn_photon/settings_conversions.txt`
  so players keep their settings. A strength that
  scales a light also needs a `case` in `photonics/modifiers/light_modifier.glsl`, keyed by block ID.

## Local setup

The user plays in the Modrinth profile "World of Wynncraft Voxy", which uses WynnIris, an Iris fork. Its
`shaderpacks/photon_v1.4_personal` is the hand-edited pack the first patches were taken from.
