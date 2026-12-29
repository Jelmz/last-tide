package com.nicerhitsplats;

import lombok.Value;

/**
 * One hit, as the game is showing it.
 */
@Value
class Splat
{
	int type;
	int amount;
	/**
	 * Game cycle at which the game stops drawing it.
	 */
	int endCycle;
	long startNanos;
	long durationNanos;
}
