package com.wynnphoton.spelldebug.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.wynnphoton.spelldebug.SpellDebug;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

/**
 * Spell debug add-on only: logs the textures of every item layer drawn near the camera ({@link SpellDebug#logTextures}),
 * whether or not spells are on in the shader pack.
 */
@Mixin(ItemStackRenderState.LayerRenderState.class)
abstract class TextureLogMixin {
	@Shadow
	@Final
	private List<BakedQuad> quads;

	@Inject(method = "submit", at = @At("HEAD"))
	private void wynnPhotonSpellDebug$logTextures(PoseStack poseStack, SubmitNodeCollector collector, int light,
			int overlay, int outlineColor, CallbackInfo ci) {
		SpellDebug.logTextures(quads, poseStack.last().pose());
	}
}
