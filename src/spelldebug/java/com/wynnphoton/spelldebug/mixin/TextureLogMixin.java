package com.wynnphoton.spelldebug.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.wynnphoton.spelldebug.SpellDebug;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.resources.model.geometry.ItemQuads;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Spell debug add-on only: logs the textures of every item layer drawn near the camera ({@link SpellDebug#logTextures}),
 * whether or not spells are on in the shader pack.
 */
@Mixin(ItemStackRenderState.LayerRenderState.class)
abstract class TextureLogMixin {
	@Shadow
	private ItemQuads quads;

	@Inject(method = "submit", at = @At("HEAD"))
	private void wynnPhotonSpellDebug$logTextures(PoseStack poseStack, SubmitNodeCollector collector, int light,
			int overlay, int outlineColor, CallbackInfo ci) {
		SpellDebug.logTextures(quads.all(), poseStack.last().pose());
	}
}
