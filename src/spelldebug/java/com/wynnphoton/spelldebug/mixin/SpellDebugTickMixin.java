package com.wynnphoton.spelldebug.mixin;

import com.wynnphoton.spelldebug.SpellDebug;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/** Spell debug add-on only: drives the spell captures ({@link SpellDebug}) once per client tick. */
@Mixin(Minecraft.class)
abstract class SpellDebugTickMixin {
	@Inject(method = "tick", at = @At("TAIL"))
	private void wynnPhotonSpellDebug$tick(CallbackInfo ci) {
		SpellDebug.tick((Minecraft) (Object) this);
	}
}
