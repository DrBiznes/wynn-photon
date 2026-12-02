package com.wynnphoton.client.mixin;

import com.wynnphoton.client.SpellDebug;
import net.minecraft.client.gui.Gui;
import net.minecraft.network.chat.Component;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Experimental, debug only: hands the action bar to the spell captures ({@link SpellDebug}), which name a capture
 * after the "&lt;spell&gt; Cast!" Wynncraft shows there. Both ways an action bar arrives (the action bar packet and
 * an overlay system message) end here.
 */
@Mixin(Gui.class)
abstract class GuiActionBarSpellMixin {
	@Inject(method = "setOverlayMessage", at = @At("HEAD"))
	private void wynnPhoton$spellDebugActionBar(Component message, boolean animate, CallbackInfo ci) {
		SpellDebug.onActionBar(message);
	}
}
