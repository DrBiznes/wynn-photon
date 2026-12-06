package com.wynnphoton.client.mixin;

import com.wynnphoton.client.SpellDebug;
import com.wynnphoton.client.SpellTags;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Experimental: once per client tick, checks whether the shader pack in use has spells on ({@link SpellTags#tick}),
 * and, in the debug build only, drives the spell captures ({@link SpellDebug}).
 */
@Mixin(Minecraft.class)
abstract class MinecraftTickSpellMixin {
	@Inject(method = "tick", at = @At("TAIL"))
	private void wynnPhoton$spellDebugTick(CallbackInfo ci) {
		SpellTags.tick();
		SpellDebug.tick((Minecraft) (Object) this);
	}
}
