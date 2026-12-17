"""/sens slash command. Plug into an existing bot with:

    from sens_cmd import register
    register(bot.tree)          # call before tree.sync()
"""
from __future__ import annotations

import discord
from discord import app_commands

from sens import GAMES, SensError, convert

GAME_CHOICES = [app_commands.Choice(name=g.name[:100], value=g.key) for g in GAMES.values()]


def register(tree: app_commands.CommandTree) -> None:
    @tree.command(name="sens", description="Convert mouse sensitivity between games (same cm/360)")
    @app_commands.describe(
        from_game="Game you play now",
        sensitivity="Your sensitivity in that game",
        to_game="Game to convert to",
        dpi="Mouse DPI (default 800)",
    )
    @app_commands.choices(from_game=GAME_CHOICES, to_game=GAME_CHOICES)
    async def sens(
        interaction: discord.Interaction,
        from_game: app_commands.Choice[str],
        sensitivity: app_commands.Range[float, 0.0001, 10000.0],
        to_game: app_commands.Choice[str],
        dpi: app_commands.Range[int, 100, 32000] = 800,
    ) -> None:
        try:
            r = convert(from_game.value, sensitivity, to_game.value, dpi=dpi)
        except SensError as exc:
            await interaction.response.send_message(str(exc), ephemeral=True)
            return

        lines = [
            f"**{r.from_game} {r.from_sens:g} -> {r.to_game} {r.to_sens:.4g}**",
            f"cm/360: {r.cm_per_360:.1f} cm ({r.in_per_360:.1f} in) at {r.dpi:g} DPI",
            f"eDPI: {r.from_edpi:g} -> {r.to_edpi:.0f}",
        ]
        lines += [f"Note: {w}" for w in r.warnings]
        lines.append("-# Hipfire / 360 distance only. Yaw values come from community converters.")
        await interaction.response.send_message("\n".join(lines))
