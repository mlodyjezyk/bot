import os
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from google.genai import types

with patch.dict(os.environ, {"DISCORD_TOKEN": "unit-test"}, clear=True), patch("dotenv.load_dotenv"):
    import bot

from conversation_router import route_message
from openrouter_provider import OpenRouterRequestError, ProviderResponse
from web_search import SearchResponse


class BotProviderTests(unittest.IsolatedAsyncioTestCase):
    async def test_gemini_can_answer_without_openrouter(self):
        model = AsyncMock(return_value=SimpleNamespace(text=" Krótka odpowiedź. "))
        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=model)))
        route = route_message("Siema")
        contents = [types.Content(role="user", parts=[types.Part.from_text(text="Siema")])]
        with (
            patch.object(bot, "AI_PRIMARY_PROVIDER", "gemini"),
            patch.object(bot, "gemini_client", client),
            patch.object(bot, "generate_openrouter", new_callable=AsyncMock) as openrouter,
        ):
            response, used = await bot.generate_with_retry(contents, route)
        model.assert_awaited_once()
        openrouter.assert_not_awaited()
        self.assertEqual(model.await_args.kwargs["config"].max_output_tokens, 512)
        self.assertEqual(response.text, "Krótka odpowiedź.")
        self.assertTrue(used.startswith("gemini:"))

    async def test_rate_limit_switches_provider_and_reuses_one_search(self):
        model = AsyncMock(return_value=SimpleNamespace(text="Wyniki."))
        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=model)))
        route = route_message("Porównaj myszy i sprawdź źródła")
        contents = [types.Content(role="user", parts=[types.Part.from_text(text="Porównaj myszy")])]
        search = SearchResponse("Testowy wynik", [("Źródło", "https://example.com/mouse")])
        with (
            patch.object(bot, "AI_PRIMARY_PROVIDER", "openrouter"),
            patch.object(bot, "gemini_client", client),
            patch.object(bot, "OPENROUTER_SETTINGS", SimpleNamespace(is_ready_for=lambda _: True)),
            patch.object(bot, "generate_openrouter", side_effect=OpenRouterRequestError(
                "OpenRouter HTTP 429", status_code=429
            )) as openrouter,
            patch("openrouter_provider.search_web", return_value=search) as web,
        ):
            response, _ = await bot.generate_with_retry(contents, route)
        openrouter.assert_awaited_once()
        web.assert_called_once_with("Porównaj myszy")
        self.assertEqual(response.sources, search.sources)
        self.assertEqual(model.await_args.kwargs["config"].max_output_tokens, 1200)
        self.assertIn("Testowy wynik", model.await_args.kwargs["contents"][-1].parts[0].text)

    async def test_empty_gemini_answer_falls_back_to_openrouter(self):
        model = AsyncMock(return_value=SimpleNamespace(text=" "))
        client = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=model)))
        route = route_message("Siema")
        with (
            patch.object(bot, "AI_PRIMARY_PROVIDER", "gemini"),
            patch.object(bot, "gemini_client", client),
            patch.object(bot, "OPENROUTER_SETTINGS", SimpleNamespace(is_ready_for=lambda _: True)),
            patch.object(bot, "generate_openrouter", return_value=ProviderResponse(
                "Cześć", [], "vendor/chat:free"
            )) as openrouter,
        ):
            response, used = await bot.generate_with_retry([], route)
        openrouter.assert_awaited_once()
        self.assertEqual(response.text, "Cześć")
        self.assertEqual(used, "openrouter:vendor/chat:free")
