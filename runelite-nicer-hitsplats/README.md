# Nicer Hitsplats

A RuneLite plugin that replaces the damage numbers with clean, animated ones.

- **Floating** numbers that pop in, rise and fade, or **Pill** badges that stay put
- Colours for damage you deal, damage you take, max hits, misses, heals and other players
- Bigger max hits, a choice of font and size, and options to hide misses and other players' hits

## Try it

You need a Java JDK, version 11 to 23. In this folder, run `gradlew.bat run` on Windows or `./gradlew run` on Mac and
Linux. That starts RuneLite with the plugin loaded. If you use a Jagex account, first follow
[Using Jagex Accounts](https://github.com/runelite/runelite/wiki/Using-Jagex-Accounts).

The normal RuneLite launcher only loads plugins from the Plugin Hub.

## How it works

RuneLite has no way to turn hitsplats off without also losing health bars and overhead prayers. The plugin copies the
pixels where a hitsplat is about to be drawn, puts them back once the game has drawn it, then draws its own number.

The API doesn't say where each hitsplat is, so `ActorSplats` follows the game's own four-position layout. If edges of
the originals show, raise **Cleanup margin** in the settings. If bits of health bars go missing, lower it.
