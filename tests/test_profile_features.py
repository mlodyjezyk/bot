from __future__ import annotations

import asyncio
import unittest
from types import SimpleNamespace

from profile_ui import ProfileEditModal, ProfilePanelView, _profile_page_content
from valorant_roles import is_valorant_game, parse_valorant_rank, valorant_rank_from_roles


async def save_profile(*args):
    return {}, None


async def load_profile(*args):
    return {}


async def load_benchmarks(*args):
    return []


async def save_benchmark(*args):
    return [], None


class ValorantRoleTests(unittest.TestCase):
    def test_parses_role_prefixes_and_roman_tiers(self):
        self.assertEqual(parse_valorant_rank("VALO | Diamond III"), ("Diamond 3", 18))
        self.assertEqual(parse_valorant_rank("[Valorant] Ascendant 1"), ("Ascendant 1", 19))

    def test_uses_highest_recognized_rank_and_ignores_other_roles(self):
        roles = ["Gold 2", "Moderator", "Radiant"]
        self.assertEqual(valorant_rank_from_roles(roles), "Radiant")
        self.assertIsNone(parse_valorant_rank("Silver Fox"))

    def test_recognizes_game_name_aliases(self):
        self.assertTrue(is_valorant_game("VALO"))
        self.assertTrue(is_valorant_game("Valorant"))
        self.assertFalse(is_valorant_game("CS2"))


class ProfilePanelTests(unittest.TestCase):
    def setUp(self):
        self.member = SimpleNamespace(
            id=123,
            display_name="Test Gamer",
            display_avatar=SimpleNamespace(url="https://example.com/avatar.png"),
        )

    def test_builds_owner_panel_with_interactive_actions(self):
        view = ProfilePanelView(
            member=self.member,
            viewer_id=self.member.id,
            profile={"display_name": self.member.display_name},
            valorant_rank="Diamond 2",
            save_profile=save_profile,
            load_profile=load_profile,
        )

        self.assertEqual(len(view.children), 1)
        action_row = view.children[0].children[-1]
        self.assertEqual(len(action_row.children), 5)
        tab_row = view.children[0].children[-2]
        self.assertEqual(
            {button.custom_id for button in tab_row.children},
            {
                "profile:tab:overview",
                "profile:tab:gear",
                "profile:tab:aim",
                "profile:tab:ranks",
            },
        )

    def test_profile_pages_show_gear_settings_ranks_and_pb(self):
        profile = {
            "bio": "Low sens enjoyer",
            "mouse": "OP1 8K",
            "main_game": "Valorant",
            "dpi": 800,
            "sens": "0.35",
            "cm_per_360": 46.7,
            "ranks_json": '{"CS2": "Faceit 10"}',
        }
        benchmarks = [("VT 1w4ts", 1245.0, 1700000000.0)]

        self.assertIn("OP1 8K", _profile_page_content(profile, "Diamond 2", "gear", benchmarks))
        self.assertIn("46.7 cm/360", _profile_page_content(profile, "Diamond 2", "aim", benchmarks))
        ranks_page = _profile_page_content(profile, "Diamond 2", "ranks", benchmarks, can_edit=True)
        self.assertIn("Faceit 10", ranks_page)
        self.assertIn("VT 1w4ts", ranks_page)
        self.assertIn("1245 pkt", ranks_page)

    def test_non_owner_gets_read_only_tabs_without_edit_actions(self):
        view = ProfilePanelView(
            member=self.member,
            viewer_id=999,
            profile={},
            valorant_rank=None,
            save_profile=save_profile,
            load_profile=load_profile,
            load_benchmarks=load_benchmarks,
            save_benchmark=save_benchmark,
        )

        content_children = view.children[0].children
        self.assertEqual(len(content_children), 4)
        self.assertEqual(len(content_children[-1].children), 4)
        self.assertIn("Brak zapisanych wyników", content_children[2].content)

    def test_tab_button_edits_the_message_to_the_selected_page(self):
        view = ProfilePanelView(
            member=self.member,
            viewer_id=self.member.id,
            profile={"mouse": "OP1 8K"},
            valorant_rank=None,
            save_profile=save_profile,
            load_profile=load_profile,
            load_benchmarks=load_benchmarks,
            save_benchmark=save_benchmark,
        )
        tab_row = view.children[0].children[-2]
        aim_button = next(button for button in tab_row.children if button.custom_id == "profile:tab:aim")

        class FakeResponse:
            async def edit_message(self, **kwargs):
                self.view = kwargs["view"]

        interaction = SimpleNamespace(
            user=SimpleNamespace(id=self.member.id),
            response=FakeResponse(),
        )
        asyncio.run(aim_button.callback(interaction))

        self.assertEqual(interaction.response.view.active_tab, "aim")

    def test_aim_modal_leaves_cm360_as_optional_override(self):
        modal = ProfileEditModal(
            mode="aim",
            profile={"sens": "0.35", "cm_per_360": 40},
            owner_id=self.member.id,
            source_message=None,
            save_profile=save_profile,
            load_profile=load_profile,
        )

        self.assertEqual(modal.inputs["sens"].default, "0.35")
        self.assertEqual(modal.inputs["cm_per_360"].default, "")
        self.assertEqual(len(modal.children), 5)


if __name__ == "__main__":
    unittest.main()
