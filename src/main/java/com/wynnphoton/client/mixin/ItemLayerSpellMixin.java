package com.wynnphoton.client.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import com.wynnphoton.client.SpellTags;
import net.minecraft.client.renderer.SubmitNodeCollector;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.resources.model.geometry.ItemQuads;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

/**
 * Experimental: see {@link SpellTags}. Iris (and WynnIris) set the rendered item's ID at the head of {@code submit},
 * and Iris copies it into the item node when {@code submitItem} is called. Overriding it just before that call tags
 * only this layer; Iris resets the ID when {@code submit} returns.
 */
@Mixin(ItemStackRenderState.LayerRenderState.class)
abstract class ItemLayerSpellMixin {
	@Shadow
	private ItemQuads quads;

	@Inject(
			method = "submit",
			at = @At(
					value = "INVOKE",
					target = "Lnet/minecraft/client/renderer/SubmitNodeCollector;submitItem(Lcom/mojang/blaze3d/vertex/PoseStack;Lnet/minecraft/world/item/ItemDisplayContext;III[ILnet/minecraft/client/resources/model/geometry/ItemQuads;Lnet/minecraft/client/renderer/item/ItemStackRenderState$FoilType;)V"
			)
	)
	private void wynnPhoton$tagSpell(PoseStack poseStack, SubmitNodeCollector collector, int light, int overlay,
			int outlineColor, CallbackInfo ci) {
		if (!SpellTags.isActive()) {
			return; // Spells are off in the shader pack: no matching at all
		}
		int id = SpellTags.spellId(quads.all());
		if (id != 0) {
			SpellTags.setRenderedItem(id);
		}
	}
}
