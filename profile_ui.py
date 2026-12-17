"""Discord Components V2 profile card and click-through edit forms."""
from __future__ import annotations

import json
import math
from collections.abc import Awaitable, Callable

import discord

from profile_data import BenchmarkRow
from sens import GAMES, find_game

ProfileData = dict
SaveProfileCallback = Callable[
    [discord.Interaction, str, dict[str, str]], Awaitable[tuple[ProfileData | None, str | None]]
]
LoadProfileCallback = Callable[[int], Awaitable[ProfileData]]
LoadBenchmarksCallback = Callable[[int], Awaitable[list[BenchmarkRow]]]
SaveBenchmarkCallback = Callable[
    [discord.Interaction, str, float], Awaitable[tuple[list[BenchmarkRow] | None, str | None]]
]

_GEAR_FIELDS = (
    ("mouse", "Mysz", 100),
    ("mousepad", "Podkładka", 100),
    ("skates", "Ślizgacze", 100),
    ("keyboard", "Klawiatura", 100),
    ("monitor", "Monitor", 100),
)
_DETAIL_FIELDS = (
    ("audio", "Audio", 100),
    ("grip", "Chwyt / rozmiar dłoni", 80),
    ("bio", "Opis", 300),
)
_AIM_FIELDS = (
    ("dpi", "DPI", 8),
    ("polling_rate", "Polling rate (Hz)", 8),
    ("sens", "Czułość w grze", 32),
    ("cm_per_360", "Ręczne cm/360 (opcjonalnie)", 16),
)


def escape_profile_text(value: object) -> str:
    escaped = discord.utils.escape_mentions(str(value))
    for character in ("\\", "`", "*", "_", "{", "}", "[", "]", "(", ")", "#", "+", "-", ".", "!", "|", ">", "~"):
        escaped = escaped.replace(character, f"\\{character}")
    return escaped


def _escape_display_name(display_name: str) -> str:
    return escape_profile_text(display_name)


def _game_key(profile: ProfileData) -> str | None:
    game_name = str(profile.get("main_game") or "").strip()
    if not game_name:
        return None
    try:
        return find_game(game_name).key
    except ValueError:
        return None


_PROFILE_GEAR_FIELDS = (
        ("mouse", "Mysz"),
        ("mousepad", "Podkładka"),
        ("skates", "Ślizgacze"),
        ("keyboard", "Klawiatura"),
        ("monitor", "Monitor"),
        ("audio", "Audio"),
        ("grip", "Chwyt"),
    )


def _saved_ranks(profile: ProfileData) -> dict[str, str]:
    raw_ranks = profile.get("ranks")
    if raw_ranks is None:
        try:
            raw_ranks = json.loads(profile.get("ranks_json") or "{}")
        except (TypeError, json.JSONDecodeError):
            raw_ranks = {}
    if not isinstance(raw_ranks, dict):
        return {}
    return {
        str(game): str(rank)
        for game, rank in raw_ranks.items()
        if str(game).casefold() not in {"valorant", "valo", "val"}
    }


def _aim_summary(profile: ProfileData) -> str:
    values = []
    if profile.get("main_game"):
        values.append(escape_profile_text(profile["main_game"]))
    if profile.get("dpi"):
        values.append(f"{profile['dpi']} DPI")
    if profile.get("polling_rate"):
        values.append(f"{profile['polling_rate']} Hz")
    if profile.get("sens"):
        values.append(f"sens {escape_profile_text(profile['sens'])}")
    if profile.get("cm_per_360"):
        values.append(f"{float(profile['cm_per_360']):.1f} cm/360")
    return " · ".join(values) if values else "Nie zapisano ustawień celowania."


def _benchmark_lines(benchmarks: list[BenchmarkRow], limit: int = 5) -> list[str]:
    return [
        f"**{escape_profile_text(scenario)}** — {score:g} pkt · <t:{int(recorded_at)}:R>"
        for scenario, score, recorded_at in benchmarks[:limit]
    ]


def _profile_page_content(
    profile: ProfileData,
    valorant_rank: str | None,
    active_tab: str,
    benchmarks: list[BenchmarkRow],
    can_edit: bool = False,
) -> str:
    bio = escape_profile_text(profile.get("bio") or "Profil gracza")
    gear_lines = [
        f"**{label}**  {escape_profile_text(profile[key])}"
        for key, label in _PROFILE_GEAR_FIELDS
        if profile.get(key)
    ]
    ranks = _saved_ranks(profile)
    rank_lines = [
        f"**{escape_profile_text(game)}**  {escape_profile_text(rank)}"
        for game, rank in ranks.items()
    ]
    benchmark_lines = _benchmark_lines(benchmarks)

    if active_tab == "gear":
        return "## Sprzęt\n\n" + ("\n".join(gear_lines) if gear_lines else "Nie zapisano jeszcze sprzętu.")
    if active_tab == "aim":
        return "## Ustawienia celowania\n\n" + _aim_summary(profile)
    if active_tab == "ranks":
        rank_text = "\n".join(rank_lines) if rank_lines else "Nie zapisano dodatkowych rang."
        if valorant_rank:
            rank_text = f"**VALORANT**  {escape_profile_text(valorant_rank)}\n{rank_text}"
        empty_pb = "Dodaj pierwsze PB przyciskiem **Dodaj PB**." if can_edit else "Brak zapisanych wyników."
        pb_text = "\n".join(benchmark_lines) if benchmark_lines else empty_pb
        return f"## Rangi\n\n{rank_text}\n\n## Najlepsze wyniki\n\n{pb_text}"

    gear_preview = "\n".join(gear_lines[:3]) if gear_lines else "Nie zapisano sprzętu."
    latest_pb = benchmark_lines[0] if benchmark_lines else "Brak zapisanych wyników."
    return (
        f"## {bio}\n\n"
        f"### Aktywny sprzęt\n{gear_preview}\n\n"
        f"### Celowanie\n{_aim_summary(profile)}\n\n"
        f"### Rangi i ostatnie PB\n{len(ranks)} zapisanych rang · {latest_pb}"
    )


class ProfileEditModal(discord.ui.Modal):
    def __init__(
        self,
        *,
        mode: str,
        profile: ProfileData,
        owner_id: int,
        source_message: discord.Message | None,
        save_profile: SaveProfileCallback,
        load_profile: LoadProfileCallback,
        benchmarks: list[BenchmarkRow] | None = None,
        load_benchmarks: LoadBenchmarksCallback | None = None,
        save_benchmark: SaveBenchmarkCallback | None = None,
        active_tab: str = "overview",
    ) -> None:
        titles = {"gear": "Edytuj sprzęt", "details": "Edytuj profil", "aim": "Edytuj celowanie"}
        super().__init__(title=titles[mode], timeout=300)
        self.mode = mode
        self.owner_id = owner_id
        self.source_message = source_message
        self.save_profile = save_profile
        self.load_profile = load_profile
        self.benchmarks = benchmarks or []
        self.load_benchmarks = load_benchmarks
        self.save_benchmark = save_benchmark
        self.active_tab = active_tab
        self.inputs: dict[str, discord.ui.TextInput] = {}
        self.game_select: discord.ui.Select | None = None

        fields = _GEAR_FIELDS if mode == "gear" else _DETAIL_FIELDS if mode == "details" else _AIM_FIELDS
        for key, label, max_length in fields:
            value = "" if mode == "aim" and key == "cm_per_360" else str(profile.get(key) or "")
            text_input = discord.ui.TextInput(
                default=value[:max_length],
                required=False,
                max_length=max_length,
                placeholder="Zostaw puste, aby wyczyścić pole",
            )
            self.inputs[key] = text_input
            self.add_item(discord.ui.Label(text=label, component=text_input))

        if mode == "aim":
            current_game = _game_key(profile)
            self.game_select = discord.ui.Select(
                placeholder="Wybierz główną grę",
                options=[
                    discord.SelectOption(
                        label=game.name[:100],
                        value=game.key,
                        default=game.key == current_game,
                    )
                    for game in GAMES.values()
                ],
                min_values=0,
                max_values=1,
                required=False,
            )
            self.add_item(discord.ui.Label(text="Główna gra", component=self.game_select))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Tylko właściciel profilu może edytować tę kartę.", ephemeral=True)
            return False
        return True

    async def on_submit(self, interaction: discord.Interaction) -> None:
        values = {key: item.value.strip() for key, item in self.inputs.items()}
        if self.game_select is not None:
            values["main_game"] = self.game_select.values[0] if self.game_select.values else ""

        updated_profile, error = await self.save_profile(interaction, self.mode, values)
        if error:
            await interaction.response.send_message(error, ephemeral=True)
            return
        if updated_profile is None:
            await interaction.response.send_message("Nie udało się zapisać profilu.", ephemeral=True)
            return

        if self.source_message is not None and isinstance(interaction.user, discord.Member):
            refreshed_view = ProfilePanelView(
                member=interaction.user,
                viewer_id=interaction.user.id,
                profile=updated_profile,
                valorant_rank=valorant_rank_from_member(interaction.user),
                save_profile=self.save_profile,
                load_profile=self.load_profile,
                benchmarks=(
                    await self.load_benchmarks(interaction.user.id)
                    if self.load_benchmarks is not None
                    else self.benchmarks
                ),
                load_benchmarks=self.load_benchmarks,
                save_benchmark=self.save_benchmark,
                active_tab=self.active_tab,
            )
            try:
                await self.source_message.edit(view=refreshed_view)
            except discord.HTTPException:
                pass
        await interaction.response.send_message("Profil został zaktualizowany.", ephemeral=True)


class ProfileBenchmarkModal(discord.ui.Modal):
    def __init__(self, *, panel: ProfilePanelView, source_message: discord.Message | None) -> None:
        super().__init__(title="Dodaj lub zaktualizuj PB", timeout=300)
        self.panel = panel
        self.source_message = source_message
        self.scenario = discord.ui.TextInput(
            label="Scenariusz / benchmark",
            max_length=80,
            placeholder="np. VT 1w4ts Novice S5",
        )
        self.score = discord.ui.TextInput(
            label="Wynik PB",
            max_length=24,
            placeholder="np. 1245",
        )
        self.add_item(discord.ui.Label(text="Nazwa scenariusza", component=self.scenario))
        self.add_item(discord.ui.Label(text="Wynik", component=self.score))

    async def on_submit(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.panel.viewer_id or self.panel.save_benchmark is None:
            await interaction.response.send_message("Nie możesz edytować tego profilu.", ephemeral=True)
            return
        try:
            score = float(self.score.value.strip().replace(",", "."))
            if not math.isfinite(score) or score <= 0:
                raise ValueError
        except ValueError:
            await interaction.response.send_message("Wynik musi być dodatnią liczbą.", ephemeral=True)
            return

        benchmarks, error = await self.panel.save_benchmark(
            interaction,
            self.scenario.value.strip(),
            score,
        )
        if error or benchmarks is None:
            await interaction.response.send_message(error or "Nie udało się zapisać PB.", ephemeral=True)
            return

        refreshed_view = ProfilePanelView(
            member=self.panel.member,
            viewer_id=self.panel.viewer_id,
            profile=await self.panel.load_profile(interaction.user.id),
            valorant_rank=valorant_rank_from_member(self.panel.member),
            save_profile=self.panel.save_profile,
            load_profile=self.panel.load_profile,
            benchmarks=benchmarks,
            load_benchmarks=self.panel.load_benchmarks,
            save_benchmark=self.panel.save_benchmark,
            active_tab="ranks",
        )
        if self.source_message is not None:
            try:
                await self.source_message.edit(view=refreshed_view)
            except discord.HTTPException:
                pass
        await interaction.response.send_message(
            "PB zapisany na profilu.",
            ephemeral=True,
            allowed_mentions=discord.AllowedMentions.none(),
        )


def valorant_rank_from_member(member: discord.abc.User) -> str | None:
    roles = getattr(member, "roles", ())
    return valorant_rank_from_roles(roles)


def valorant_rank_from_roles(roles: list[object] | tuple[object, ...]) -> str | None:
    from valorant_roles import valorant_rank_from_roles as parse_roles

    return parse_roles(roles)


class _ProfileActionButton(discord.ui.Button):
    def __init__(self, panel: ProfilePanelView, action: str) -> None:
        labels = {
            "gear": ("Sprzęt", "🖱️"),
            "aim": ("Cel", "🎯"),
            "details": ("Profil", "✏️"),
            "pb": ("Dodaj PB", "📈"),
            "refresh": ("Odśwież", "🔄"),
        }
        label, emoji = labels[action]
        super().__init__(label=label, emoji=emoji, style=discord.ButtonStyle.secondary, custom_id=f"profile:edit:{action}")
        self.panel = panel
        self.action = action

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.panel.viewer_id:
            await interaction.response.send_message("Te przyciski profilu należą do innego gracza.", ephemeral=True)
            return
        if self.action == "refresh":
            profile = await self.panel.load_profile(interaction.user.id)
            benchmarks = (
                await self.panel.load_benchmarks(interaction.user.id)
                if self.panel.load_benchmarks is not None
                else self.panel.benchmarks
            )
            updated_view = ProfilePanelView(
                member=self.panel.member,
                viewer_id=self.panel.viewer_id,
                profile=profile,
                valorant_rank=valorant_rank_from_member(self.panel.member),
                save_profile=self.panel.save_profile,
                load_profile=self.panel.load_profile,
                benchmarks=benchmarks,
                load_benchmarks=self.panel.load_benchmarks,
                save_benchmark=self.panel.save_benchmark,
                active_tab=self.panel.active_tab,
            )
            await interaction.response.edit_message(view=updated_view)
            return

        if self.action == "pb":
            await interaction.response.send_modal(
                ProfileBenchmarkModal(panel=self.panel, source_message=interaction.message)
            )
            return

        await interaction.response.send_modal(
            ProfileEditModal(
                mode=self.action,
                profile=self.panel.profile,
                owner_id=self.panel.viewer_id,
                source_message=interaction.message,
                save_profile=self.panel.save_profile,
                load_profile=self.panel.load_profile,
                benchmarks=self.panel.benchmarks,
                load_benchmarks=self.panel.load_benchmarks,
                save_benchmark=self.panel.save_benchmark,
                active_tab=self.panel.active_tab,
            )
        )


class _ProfileTabButton(discord.ui.Button):
    def __init__(self, panel: ProfilePanelView, tab: str) -> None:
        labels = {
            "overview": ("Podgląd", "✨"),
            "gear": ("Sprzęt", "🖱️"),
            "aim": ("Cel", "🎯"),
            "ranks": ("Rangi + PB", "🏆"),
        }
        label, emoji = labels[tab]
        style = discord.ButtonStyle.primary if panel.active_tab == tab else discord.ButtonStyle.secondary
        super().__init__(
            label=label,
            emoji=emoji,
            style=style,
            custom_id=f"profile:tab:{tab}",
        )
        self.panel = panel
        self.tab = tab

    async def callback(self, interaction: discord.Interaction) -> None:
        if interaction.user.id != self.panel.viewer_id:
            await interaction.response.send_message(
                "Ta karta profilu należy do innego gracza.", ephemeral=True
            )
            return
        updated_view = ProfilePanelView(
            member=self.panel.member,
            viewer_id=self.panel.viewer_id,
            profile=self.panel.profile,
            valorant_rank=valorant_rank_from_member(self.panel.member),
            save_profile=self.panel.save_profile,
            load_profile=self.panel.load_profile,
            benchmarks=self.panel.benchmarks,
            load_benchmarks=self.panel.load_benchmarks,
            save_benchmark=self.panel.save_benchmark,
            active_tab=self.tab,
        )
        await interaction.response.edit_message(view=updated_view)


class ProfilePanelView(discord.ui.LayoutView):
    def __init__(
        self,
        *,
        member: discord.abc.User,
        viewer_id: int,
        profile: ProfileData,
        valorant_rank: str | None,
        save_profile: SaveProfileCallback,
        load_profile: LoadProfileCallback,
        benchmarks: list[BenchmarkRow] | None = None,
        load_benchmarks: LoadBenchmarksCallback | None = None,
        save_benchmark: SaveBenchmarkCallback | None = None,
        active_tab: str = "overview",
    ) -> None:
        super().__init__(timeout=900)
        self.member = member
        self.viewer_id = viewer_id
        self.profile = profile
        self.save_profile = save_profile
        self.load_profile = load_profile
        self.benchmarks = benchmarks or []
        self.load_benchmarks = load_benchmarks
        self.save_benchmark = save_benchmark
        self.active_tab = active_tab

        header = discord.ui.Section(
            discord.ui.TextDisplay(
                f"# {_escape_display_name(member.display_name)}\n"
                f"**VALORANT**  {escape_profile_text(valorant_rank or 'Nie wykryto rangi z roli')}"
            ),
            accessory=discord.ui.Thumbnail(member.display_avatar.url),
        )
        content = discord.ui.Container(
            header,
            discord.ui.Separator(),
            discord.ui.TextDisplay(
                _profile_page_content(
                    profile,
                    valorant_rank,
                    active_tab,
                    self.benchmarks,
                    can_edit=viewer_id == member.id,
                )
            ),
            accent_color=discord.Colour.from_rgb(41, 126, 179),
        )
        content.add_item(
            discord.ui.ActionRow(
                *[
                    _ProfileTabButton(self, tab)
                    for tab in ("overview", "gear", "aim", "ranks")
                ]
            )
        )

        if viewer_id == member.id:
            content.add_item(
                discord.ui.ActionRow(
                    _ProfileActionButton(self, "gear"),
                    _ProfileActionButton(self, "aim"),
                    _ProfileActionButton(self, "details"),
                    _ProfileActionButton(self, "pb"),
                    _ProfileActionButton(self, "refresh"),
                )
            )
        self.add_item(content)
