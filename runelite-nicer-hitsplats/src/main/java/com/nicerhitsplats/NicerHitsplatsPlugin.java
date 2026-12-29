package com.nicerhitsplats;

import com.google.inject.Provides;
import javax.inject.Inject;
import net.runelite.api.GameState;
import net.runelite.api.events.GameStateChanged;
import net.runelite.api.events.GameTick;
import net.runelite.api.events.HitsplatApplied;
import net.runelite.api.events.NpcDespawned;
import net.runelite.api.events.PlayerDespawned;
import net.runelite.client.callback.ClientThread;
import net.runelite.client.config.ConfigManager;
import net.runelite.client.eventbus.Subscribe;
import net.runelite.client.plugins.Plugin;
import net.runelite.client.plugins.PluginDescriptor;
import net.runelite.client.ui.overlay.OverlayManager;

@PluginDescriptor(
	name = "Nicer Hitsplats",
	description = "Replaces the damage numbers with clean, animated ones",
	tags = {"hitsplat", "damage", "numbers", "combat", "hit"}
)
public class NicerHitsplatsPlugin extends Plugin
{
	@Inject
	private ClientThread clientThread;

	@Inject
	private OverlayManager overlayManager;

	@Inject
	private HitsplatRenderer renderer;

	@Inject
	private HitsplatRenderer.Before before;

	@Inject
	private HitsplatRenderer.After after;

	@Override
	protected void startUp()
	{
		overlayManager.add(before);
		overlayManager.add(after);
	}

	@Override
	protected void shutDown()
	{
		overlayManager.remove(before);
		overlayManager.remove(after);
		clientThread.invoke(renderer::clear);
	}

	@Subscribe
	public void onHitsplatApplied(HitsplatApplied event)
	{
		renderer.add(event.getActor(), event.getHitsplat());
	}

	@Subscribe
	public void onNpcDespawned(NpcDespawned event)
	{
		renderer.remove(event.getNpc());
	}

	@Subscribe
	public void onPlayerDespawned(PlayerDespawned event)
	{
		renderer.remove(event.getPlayer());
	}

	@Subscribe
	public void onGameTick(GameTick event)
	{
		renderer.removeExpired();
	}

	@Subscribe
	public void onGameStateChanged(GameStateChanged event)
	{
		if (event.getGameState() == GameState.LOGIN_SCREEN || event.getGameState() == GameState.HOPPING)
		{
			renderer.clear();
		}
	}

	@Provides
	NicerHitsplatsConfig provideConfig(ConfigManager configManager)
	{
		return configManager.getConfig(NicerHitsplatsConfig.class);
	}
}
