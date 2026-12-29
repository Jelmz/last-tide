package com.nicerhitsplats;

import java.awt.AlphaComposite;
import java.awt.BasicStroke;
import java.awt.Color;
import java.awt.Composite;
import java.awt.Font;
import java.awt.GradientPaint;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.awt.Shape;
import java.awt.font.FontRenderContext;
import java.awt.geom.AffineTransform;
import java.awt.geom.Rectangle2D;
import java.awt.geom.RoundRectangle2D;
import java.util.LinkedHashMap;
import java.util.Map;
import javax.inject.Inject;
import net.runelite.api.HitsplatID;

/**
 * Draws a single number.
 */
class SplatPainter
{
	private static final Color OUTLINE = new Color(12, 12, 18, 225);
	private static final Color PILL_TOP = new Color(44, 46, 58, 235);
	private static final Color PILL_BOTTOM = new Color(20, 21, 28, 235);
	private static final FontRenderContext FONT_CONTEXT = new FontRenderContext(null, true, true);
	private static final int CACHE_SIZE = 256;

	private static final double POP_NANOS = 160e6;
	private static final double FADE_FROM = 0.65;
	private static final double MAX_HIT_SCALE = 1.35;

	private final NicerHitsplatsConfig config;

	private final Map<String, Shape> shapes = new LinkedHashMap<String, Shape>(16, 0.75f, true)
	{
		@Override
		protected boolean removeEldestEntry(Map.Entry<String, Shape> eldest)
		{
			return size() > CACHE_SIZE;
		}
	};
	private NicerHitsplatsConfig.Typeface shapeTypeface;
	private int shapeSize;

	@Inject
	SplatPainter(NicerHitsplatsConfig config)
	{
		this.config = config;
	}

	/**
	 * @param x middle of the actor on the canvas
	 * @param y middle of the actor on the canvas
	 * @param onLocalPlayer if the hit is on the player using the client
	 */
	void paint(Graphics2D graphics, Splat splat, int slot, int x, int y, boolean onLocalPlayer, long nanos)
	{
		HitKind kind = HitKind.of(splat.getType());
		boolean others = kind == HitKind.OTHERS || splat.getType() == HitsplatID.BLOCK_OTHER;
		if (others && !config.showOthers())
		{
			return;
		}

		String text = text(splat, kind);
		if (text == null)
		{
			return;
		}

		int size = config.fontSize();
		boolean floating = config.style() == NicerHitsplatsConfig.Style.FLOATING;
		double scale = kind == HitKind.MAX && config.emphasiseMax() ? MAX_HIT_SCALE : 1;
		double rise = 0;
		double alpha = 1;

		if (config.animate())
		{
			double age = Math.max(0, nanos - splat.getStartNanos());
			double progress = Math.min(1, age / splat.getDurationNanos());
			scale *= pop(age / POP_NANOS);
			alpha = progress < FADE_FROM ? 1 : (1 - progress) / (1 - FADE_FROM);
			if (floating)
			{
				rise = size * 1.4 * (1 - Math.pow(1 - progress, 2));
			}
		}

		// Spread the positions out as the text grows, so that hits landing together stay readable
		double spread = Math.max(1, size / 13.0);
		AffineTransform transform = graphics.getTransform();
		Composite composite = graphics.getComposite();
		Object strokeControl = graphics.getRenderingHint(RenderingHints.KEY_STROKE_CONTROL);

		graphics.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
		graphics.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, RenderingHints.VALUE_STROKE_PURE);
		graphics.translate(
			x + ActorSplats.OFFSET_X[slot] * spread,
			y + ActorSplats.OFFSET_Y[slot] * spread - rise);
		graphics.scale(scale, scale);
		graphics.setComposite(AlphaComposite.SrcOver.derive((float) Math.max(0, Math.min(1, alpha))));

		Color colour = colour(kind, onLocalPlayer);
		Shape shape = shape(text, size);
		if (floating)
		{
			paintNumber(graphics, shape, colour, size);
		}
		else
		{
			paintPill(graphics, shape, colour, size);
		}

		graphics.setRenderingHint(RenderingHints.KEY_STROKE_CONTROL, strokeControl);
		graphics.setComposite(composite);
		graphics.setTransform(transform);
	}

	private static void paintNumber(Graphics2D graphics, Shape shape, Color colour, int size)
	{
		Rectangle2D bounds = shape.getBounds2D();
		graphics.setColor(OUTLINE);
		graphics.setStroke(new BasicStroke(Math.max(2.5f, size / 5f), BasicStroke.CAP_ROUND, BasicStroke.JOIN_ROUND));
		graphics.draw(shape);
		graphics.setPaint(new GradientPaint(
			0, (float) bounds.getMinY(), mix(colour, Color.WHITE, 0.45),
			0, (float) bounds.getMaxY(), colour));
		graphics.fill(shape);
	}

	private static void paintPill(Graphics2D graphics, Shape shape, Color colour, int size)
	{
		double height = size * 1.25;
		double width = Math.max(height, shape.getBounds2D().getWidth() + size * 0.75);
		Shape pill = new RoundRectangle2D.Double(-width / 2, -height / 2, width, height, height, height);

		graphics.setPaint(new GradientPaint(
			0, (float) (-height / 2), PILL_TOP,
			0, (float) (height / 2), PILL_BOTTOM));
		graphics.fill(pill);
		graphics.setColor(colour);
		graphics.setStroke(new BasicStroke(Math.max(1.5f, size / 12f)));
		graphics.draw(pill);
		graphics.setColor(mix(colour, Color.WHITE, 0.35));
		graphics.fill(shape);
	}

	/**
	 * @return the outline of the text, centred on 0, 0
	 */
	private Shape shape(String text, int size)
	{
		NicerHitsplatsConfig.Typeface typeface = config.typeface();
		if (typeface != shapeTypeface || size != shapeSize)
		{
			shapes.clear();
			shapeTypeface = typeface;
			shapeSize = size;
		}

		return shapes.computeIfAbsent(text, t ->
		{
			Font font = typeface.font(size);
			Shape outline = font.createGlyphVector(FONT_CONTEXT, t).getOutline();
			Rectangle2D bounds = outline.getBounds2D();
			return AffineTransform
				.getTranslateInstance(-bounds.getCenterX(), -bounds.getCenterY())
				.createTransformedShape(outline);
		});
	}

	private String text(Splat splat, HitKind kind)
	{
		if (kind == HitKind.MISS)
		{
			switch (config.missText())
			{
				case HIDDEN:
					return null;
				case WORD:
					return "Miss";
				default:
					return "0";
			}
		}
		return kind == HitKind.HEAL ? "+" + splat.getAmount() : Integer.toString(splat.getAmount());
	}

	private Color colour(HitKind kind, boolean onLocalPlayer)
	{
		switch (kind)
		{
			case MISS:
				return config.missColour();
			case MAX:
				return config.maxColour();
			case OTHERS:
				return config.othersColour();
			case HEAL:
				return config.healColour();
			case MINE:
				return onLocalPlayer ? config.takenColour() : config.dealtColour();
			default:
				return kind.getColour();
		}
	}

	/**
	 * Grows from half size to slightly too big, then settles.
	 */
	private static double pop(double t)
	{
		if (t >= 1)
		{
			return 1;
		}
		return t < 0.6 ? 0.5 + 0.7 * (t / 0.6) : 1.2 - 0.2 * ((t - 0.6) / 0.4);
	}

	private static Color mix(Color a, Color b, double amount)
	{
		return new Color(
			(int) (a.getRed() + (b.getRed() - a.getRed()) * amount),
			(int) (a.getGreen() + (b.getGreen() - a.getGreen()) * amount),
			(int) (a.getBlue() + (b.getBlue() - a.getBlue()) * amount));
	}
}
