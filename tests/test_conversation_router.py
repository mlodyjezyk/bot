from __future__ import annotations

import unittest

from conversation_router import (
    ResponseTier,
    personal_context_user_ids,
    route_message,
    select_channel_context,
)


class ConversationRouterTests(unittest.TestCase):
    def test_casual_chat_uses_no_external_context_or_tools(self):
        route = route_message("Siema, co tam?")

        self.assertEqual(route.tier, ResponseTier.CHAT)
        self.assertFalse(route.use_catalog)
        self.assertFalse(route.use_web)
        self.assertFalse(route.use_profile)
        self.assertFalse(route.use_community_memory)
        self.assertFalse(route.use_advisor)

    def test_peripheral_question_uses_local_gear_tier(self):
        route = route_message("Jaka podkładka będzie dobra do Valoranta?")

        self.assertEqual(route.tier, ResponseTier.LOCAL_GEAR)
        self.assertTrue(route.use_catalog)
        self.assertFalse(route.use_web)
        self.assertFalse(route.use_profile)

    def test_audio_and_iem_categories_use_local_gear_tier(self):
        for question in ("Poleć mikrofon", "Czy interfejs audio ma sens?", "Jakie IEM-y do FPS?"):
            with self.subTest(question=question):
                route = route_message(question)
                self.assertTrue(route.use_catalog)

    def test_current_price_question_adds_web_search(self):
        route = route_message("Jaka jest teraz cena tej myszki?")

        self.assertEqual(route.tier, ResponseTier.WEB_RESEARCH)
        self.assertTrue(route.use_catalog)
        self.assertTrue(route.use_web)
        self.assertFalse(route.use_profile)

    def test_explicit_internet_search_phrase_adds_web_search(self):
        route = route_message("Przeszukaj internet i sprawdź dostępność tej myszki")

        self.assertEqual(route.tier, ResponseTier.WEB_RESEARCH)
        self.assertTrue(route.use_web)

    def test_budgeted_product_search_uses_advisor_instructions(self):
        route = route_message("Wyszukaj mi myszki do 200 zł")

        self.assertTrue(route.use_web)
        self.assertTrue(route.use_advisor)

    def test_plain_product_question_does_not_use_advisor_panel(self):
        route = route_message("Jaką myszkę mam teraz?")

        self.assertFalse(route.use_advisor)

    def test_recommendation_for_author_uses_personalized_tier(self):
        route = route_message("Poleć mi mysz pod mój chwyt")

        self.assertEqual(route.tier, ResponseTier.PERSONALIZED)
        self.assertTrue(route.use_profile)
        self.assertTrue(route.use_web)

    def test_uncertain_detailed_question_uses_one_model_with_web_search(self):
        route = route_message("Nie wiem, którą mysz wybrać. Dokładnie przeanalizuj różnice")

        self.assertEqual(route.tier, ResponseTier.WEB_RESEARCH)
        self.assertTrue(route.use_web)

    def test_personal_gear_question_uses_profile_memory_and_web(self):
        route = route_message("Jaka mysz będzie dobra pod mój setup?")

        self.assertEqual(route.tier, ResponseTier.PERSONALIZED)
        self.assertTrue(route.use_catalog)
        self.assertTrue(route.use_web)
        self.assertTrue(route.use_profile)
        self.assertTrue(route.use_community_memory)

    def test_explicit_deep_review_uses_search_with_one_model(self):
        route = route_message("Porównaj te myszki, zweryfikuj źródła i dokładnie przeanalizuj różnice")

        self.assertEqual(route.tier, ResponseTier.WEB_RESEARCH)
        self.assertTrue(route.use_catalog)
        self.assertTrue(route.use_web)
        self.assertFalse(route.use_profile)
        self.assertFalse(route.use_community_memory)

    def test_personal_context_excludes_unrelated_channel_participants(self):
        subject_ids = personal_context_user_ids(author_id=101)

        self.assertEqual(subject_ids, [101])

    def test_direct_reply_can_scope_context_to_a_human_target(self):
        subject_ids = personal_context_user_ids(
            author_id=101,
            replied_to_author_id=202,
            bot_id=999,
        )

        self.assertEqual(subject_ids, [101, 202])

    def test_reply_to_bot_does_not_add_bot_as_a_personal_subject(self):
        subject_ids = personal_context_user_ids(
            author_id=101,
            replied_to_author_id=999,
            bot_id=999,
        )

        self.assertEqual(subject_ids, [101])

    def test_personal_context_keeps_bot_replies_but_excludes_other_members(self):
        messages = [
            (101, "X", "Szukam myszki do 300 zł"),
            (999, "Bot", "Moja poprzednia odpowiedź o tej myszce."),
            (202, "Y", "Ja chcę setup do 500 zł"),
        ]

        selected = select_channel_context(
            messages,
            author_id=101,
            bot_id=999,
            isolate_personal=True,
        )

        self.assertEqual(selected, messages[:2])

    def test_shared_chat_can_still_use_all_channel_messages(self):
        messages = [(101, "X", "Hej"), (202, "Y", "Siema")]

        selected = select_channel_context(messages, author_id=101, isolate_personal=False)

        self.assertEqual(selected, messages)

    def test_explicit_reply_context_keeps_only_author_and_reply_target(self):
        messages = [
            (101, "X", "Szukam myszki"),
            (999, "Bot", "Poprzednia odpowiedź."),
            (202, "Y", "Mój budżet to 500 zł"),
            (303, "Z", "Ja mam 100 zł"),
        ]

        selected = select_channel_context(
            messages,
            author_id=101,
            replied_to_author_id=202,
            bot_id=999,
            isolate_personal=True,
        )

        self.assertEqual(selected, messages[:3])


if __name__ == "__main__":
    unittest.main()
