package com.wynnphoton.spelldebug.mixin;

import com.wynnphoton.spelldebug.SpellDebug;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.protocol.game.ClientboundSetActionBarTextPacket;
import net.minecraft.network.protocol.game.ClientboundSystemChatPacket;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Spell debug add-on only: hands the action bar to the spell captures ({@link SpellDebug}), which name a capture
 * after the "&lt;spell&gt; Cast!" Wynncraft shows there. Read from the packets, as the server sent them: further on,
 * Wynntils takes the cast message out of the action bar to show it in an overlay of its own. Both ways an action bar
 * arrives are hooked (an overlay system message, which Wynncraft uses, and the action bar packet), each after the
 * thread check, so it runs once, on the client thread.
 */
@Mixin(ClientPacketListener.class)
abstract class ActionBarPacketSpellMixin {
	private static final String ON_THREAD = "Lnet/minecraft/network/protocol/PacketUtils;ensureRunningOnSameThread"
			+ "(Lnet/minecraft/network/protocol/Packet;Lnet/minecraft/network/PacketListener;"
			+ "Lnet/minecraft/network/PacketProcessor;)V";

	@Inject(method = "handleSystemChat", at = @At(value = "INVOKE", target = ON_THREAD, shift = At.Shift.AFTER))
	private void wynnPhoton$spellDebugSystemChat(ClientboundSystemChatPacket packet, CallbackInfo ci) {
		if (packet.overlay()) {
			SpellDebug.onActionBar(packet.content());
		}
	}

	@Inject(method = "setActionBarText", at = @At(value = "INVOKE", target = ON_THREAD, shift = At.Shift.AFTER))
	private void wynnPhoton$spellDebugActionBar(ClientboundSetActionBarTextPacket packet, CallbackInfo ci) {
		SpellDebug.onActionBar(packet.text());
	}
}
