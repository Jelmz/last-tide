package com.nicerhitsplats;

import java.awt.Color;
import lombok.Getter;
import lombok.RequiredArgsConstructor;
import net.runelite.api.HitsplatID;

/**
 * Groups the game's hitsplat types by how we colour them. Kinds without a colour take theirs from the config.
 */
@Getter
@RequiredArgsConstructor
enum HitKind
{
	MINE(null),
	MAX(null),
	OTHERS(null),
	MISS(null),
	HEAL(null),
	POISON(new Color(0x7BD944)),
	VENOM(new Color(0x35B58F)),
	DISEASE(new Color(0xC9A23A)),
	BLEED(new Color(0xD8315B)),
	BURN(new Color(0xFF6A2B)),
	CORRUPTION(new Color(0xA66BFF)),
	PRAYER(new Color(0x6FE3E1)),
	SANITY(new Color(0xD59BFF)),
	SHIELD(new Color(0x4FD6F2)),
	ARMOUR(new Color(0xF2A44F)),
	CHARGE(new Color(0xF5EE6B)),
	UNCHARGE(new Color(0xF2F2F2)),
	POISE(new Color(0xC7B299)),
	/**
	 * Types added to the game after this was written.
	 */
	UNKNOWN(new Color(0xF2F2F2));

	private final Color colour;

	static HitKind of(int type)
	{
		switch (type)
		{
			case HitsplatID.DAMAGE_ME:
				return MINE;
			case HitsplatID.DAMAGE_MAX_ME:
			case HitsplatID.DAMAGE_MAX_ME_CYAN:
			case HitsplatID.DAMAGE_MAX_ME_ORANGE:
			case HitsplatID.DAMAGE_MAX_ME_YELLOW:
			case HitsplatID.DAMAGE_MAX_ME_WHITE:
			case HitsplatID.DAMAGE_MAX_ME_POISE:
				return MAX;
			case HitsplatID.DAMAGE_OTHER:
			case HitsplatID.DAMAGE_OTHER_CYAN:
			case HitsplatID.DAMAGE_OTHER_ORANGE:
			case HitsplatID.DAMAGE_OTHER_YELLOW:
			case HitsplatID.DAMAGE_OTHER_WHITE:
			case HitsplatID.DAMAGE_OTHER_POISE:
				return OTHERS;
			case HitsplatID.BLOCK_ME:
			case HitsplatID.BLOCK_OTHER:
				return MISS;
			case HitsplatID.HEAL:
				return HEAL;
			case HitsplatID.POISON:
				return POISON;
			case HitsplatID.VENOM:
				return VENOM;
			case HitsplatID.DISEASE:
			case HitsplatID.DISEASE_BLOCKED:
				return DISEASE;
			case HitsplatID.BLEED:
				return BLEED;
			case HitsplatID.BURN:
				return BURN;
			case HitsplatID.CORRUPTION:
			case HitsplatID.DOOM:
				return CORRUPTION;
			case HitsplatID.PRAYER_DRAIN:
				return PRAYER;
			case HitsplatID.SANITY_DRAIN:
			case HitsplatID.SANITY_RESTORE:
				return SANITY;
			case HitsplatID.DAMAGE_ME_CYAN:
				return SHIELD;
			case HitsplatID.DAMAGE_ME_ORANGE:
				return ARMOUR;
			case HitsplatID.DAMAGE_ME_YELLOW:
			case HitsplatID.CYAN_UP:
				return CHARGE;
			case HitsplatID.DAMAGE_ME_WHITE:
			case HitsplatID.CYAN_DOWN:
				return UNCHARGE;
			case HitsplatID.DAMAGE_ME_POISE:
				return POISE;
			default:
				return UNKNOWN;
		}
	}
}
