package com.nicerhitsplats;

import java.awt.Color;
import java.awt.Font;
import lombok.RequiredArgsConstructor;
import net.runelite.client.config.Config;
import net.runelite.client.config.ConfigGroup;
import net.runelite.client.config.ConfigItem;
import net.runelite.client.config.ConfigSection;
import net.runelite.client.config.Range;
import net.runelite.client.ui.FontManager;

@ConfigGroup(NicerHitsplatsConfig.GROUP)
public interface NicerHitsplatsConfig extends Config
{
	String GROUP = "nicer-hitsplats";

	@RequiredArgsConstructor
	enum Style
	{
		FLOATING("Floating"),
		PILL("Pill");

		private final String label;

		@Override
		public String toString()
		{
			return label;
		}
	}

	@RequiredArgsConstructor
	enum Typeface
	{
		MODERN("Modern"),
		RUNESCAPE("RuneScape");

		private final String label;

		Font font(int size)
		{
			return this == MODERN
				? new Font(Font.SANS_SERIF, Font.BOLD, size)
				: FontManager.getRunescapeBoldFont().deriveFont((float) size);
		}

		@Override
		public String toString()
		{
			return label;
		}
	}

	@RequiredArgsConstructor
	enum MissText
	{
		ZERO("0"),
		WORD("Miss"),
		HIDDEN("Hidden");

		private final String label;

		@Override
		public String toString()
		{
			return label;
		}
	}

	@ConfigItem(
		keyName = "style",
		name = "Style",
		description = "Floating numbers rise off the target. Pills stay put on a dark badge.",
		position = 0
	)
	default Style style()
	{
		return Style.FLOATING;
	}

	@ConfigItem(
		keyName = "typeface",
		name = "Font",
		description = "The font used for the numbers",
		position = 1
	)
	default Typeface typeface()
	{
		return Typeface.MODERN;
	}

	@Range(min = 10, max = 48)
	@ConfigItem(
		keyName = "fontSize",
		name = "Size",
		description = "The size of the numbers",
		position = 2
	)
	default int fontSize()
	{
		return 20;
	}

	@ConfigItem(
		keyName = "animate",
		name = "Animate",
		description = "Pop in, rise and fade. When off, numbers simply appear and disappear.",
		position = 3
	)
	default boolean animate()
	{
		return true;
	}

	@ConfigItem(
		keyName = "emphasiseMax",
		name = "Bigger max hits",
		description = "Draw your max hits larger. Needs max hit hitsplats turned on in the game settings.",
		position = 4
	)
	default boolean emphasiseMax()
	{
		return true;
	}

	@ConfigItem(
		keyName = "missText",
		name = "Misses",
		description = "What to show when a hit does no damage",
		position = 5
	)
	default MissText missText()
	{
		return MissText.ZERO;
	}

	@ConfigItem(
		keyName = "showOthers",
		name = "Show other players' hits",
		description = "Show hits you are not involved in. When off they are hidden completely.",
		position = 6
	)
	default boolean showOthers()
	{
		return true;
	}

	@Range(max = 20)
	@ConfigItem(
		keyName = "eraseMargin",
		name = "Cleanup margin",
		description = "Raise this if you see edges of the original hitsplats. Lower it if parts of health bars go missing.",
		position = 7
	)
	default int eraseMargin()
	{
		return 2;
	}

	@ConfigSection(
		name = "Colours",
		description = "Number colours",
		position = 10
	)
	String COLOURS = "colours";

	@ConfigItem(
		keyName = "dealtColour",
		name = "Damage you deal",
		description = "Colour of damage you deal",
		section = COLOURS,
		position = 0
	)
	default Color dealtColour()
	{
		return new Color(0xFFD95C);
	}

	@ConfigItem(
		keyName = "maxColour",
		name = "Max hit",
		description = "Colour of your max hits",
		section = COLOURS,
		position = 1
	)
	default Color maxColour()
	{
		return new Color(0xFF8A24);
	}

	@ConfigItem(
		keyName = "takenColour",
		name = "Damage you take",
		description = "Colour of damage dealt to you",
		section = COLOURS,
		position = 2
	)
	default Color takenColour()
	{
		return new Color(0xFF5252);
	}

	@ConfigItem(
		keyName = "othersColour",
		name = "Other players",
		description = "Colour of hits you are not involved in",
		section = COLOURS,
		position = 3
	)
	default Color othersColour()
	{
		return new Color(0xB4BDCA);
	}

	@ConfigItem(
		keyName = "missColour",
		name = "Miss",
		description = "Colour of hits that do no damage",
		section = COLOURS,
		position = 4
	)
	default Color missColour()
	{
		return new Color(0x82B8F0);
	}

	@ConfigItem(
		keyName = "healColour",
		name = "Heal",
		description = "Colour of healing",
		section = COLOURS,
		position = 5
	)
	default Color healColour()
	{
		return new Color(0x62E695);
	}
}
