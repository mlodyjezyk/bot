from __future__ import annotations

import asyncio
import io
import json
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

from google.genai import types

from conversation_router import ResponseTier, route_message
from openrouter_provider import (
    DEFAULT_OPENROUTER_FALLBACK_MODELS,
    DEFAULT_OPENROUTER_MODEL,
    OpenRouterSettings,
    OpenRouterRequestError,
    ProviderResponse,
    _post_responses,
    build_payload,
    generate,
    parse_response,
    _generate_for_model,
)
from web_search import SearchResponse


class OpenRouterProviderTests(unittest.TestCase):
    def setUp(self):
        self.settings = OpenRouterSettings(
            api_key="test-key",
            models={
                ResponseTier.CHAT: "vendor/cheap-chat",
                ResponseTier.WEB_RESEARCH: "vendor/strong-research",
            },
        )

    def test_chat_payload_has_no_web_or_multi_model_tools(self):
        route = route_message("Siema, co tam?")
        payload = build_payload(
            [types.Content(role="user", parts=[types.Part.from_text(text="Siema" )])],
            route,
            "instructions",
            self.settings,
        )

        self.assertEqual(payload["model"], "vendor/cheap-chat")
        self.assertEqual(payload["max_output_tokens"], 512)
        self.assertNotIn("tools", payload)
        self.assertNotIn("max_tool_calls", payload)

    def test_web_route_payload_does_not_add_a_paid_server_search_tool(self):
        route = route_message("Porównaj te myszy i zweryfikuj źródła")
        payload = build_payload(
            [types.Content(role="user", parts=[types.Part.from_text(text="Porównaj")])],
            route,
            "instructions",
            self.settings,
        )

        self.assertEqual(payload["model"], "vendor/strong-research")
        self.assertNotIn("tools", payload)
        self.assertNotIn("max_tool_calls", payload)

    def test_research_uses_one_model_with_search_context(self):
        route = route_message("Porównaj te myszy i zweryfikuj źródła")
        contents = [types.Content(role="user", parts=[types.Part.from_text(text="Porównaj")])]
        calls = []

        def fake_post(payload, api_key, timeout):
            calls.append(payload)
            model = payload.get("model") or payload["models"][0]
            return ProviderResponse(text=f"Analiza od {model}", sources=[])

        search = SearchResponse(
            context="Mouse review and price.\nSource: https://example.com/mouse",
            sources=[("Mouse review", "https://example.com/mouse")],
        )
        with (
            patch("openrouter_provider.search_web", return_value=search) as web_search,
            patch("openrouter_provider._post_responses", side_effect=fake_post),
        ):
            response = asyncio.run(generate(contents, route, "instructions", self.settings))

        web_search.assert_called_once_with("Porównaj")
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["model"], "vendor/strong-research")
        self.assertTrue(all("tools" not in call for call in calls))
        final_input = " ".join(
            part.get("text", "")
            for message in calls[0]["input"]
            for part in message["content"]
        )
        self.assertIn("https://example.com/mouse", final_input)
        self.assertIn(("Mouse review", "https://example.com/mouse"), response.sources)
        self.assertTrue(response.text)

    def test_advisor_uses_one_model_and_returns_search_sources(self):
        route = route_message("Wyszukaj mi myszki do 200 zł")
        contents = [types.Content(role="user", parts=[types.Part.from_text(text="Myszki do 200 zł")])]
        calls = []

        def fake_post(payload, api_key, timeout):
            calls.append(payload)
            return ProviderResponse(
                text="Rekomendacja w budżecie",
                sources=[("Oferta", "https://example.com/offer")],
            )

        search = SearchResponse(
            context="Budget mouse listing.\nSource: https://example.com/listing",
            sources=[("Budget mouse listing", "https://example.com/listing")],
        )
        with (
            patch("openrouter_provider.search_web", return_value=search),
            patch("openrouter_provider._post_responses", side_effect=fake_post),
        ):
            response = asyncio.run(generate(contents, route, "instructions", self.settings))

        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]["model"], "vendor/strong-research")
        self.assertNotIn("tools", calls[0])
        self.assertIn("Budget mouse listing", str(calls[0]["input"]))
        self.assertIn("Respect the stated budget", calls[0]["instructions"])
        self.assertEqual(response.text, "Rekomendacja w budżecie")
        self.assertEqual(len(response.sources), 2)
        self.assertIn(("Budget mouse listing", "https://example.com/listing"), response.sources)
        self.assertIn(("Oferta", "https://example.com/offer"), response.sources)

    def test_search_uses_only_latest_question_and_is_skipped_for_chat(self):
        chat_route = route_message("Siema, co tam?")
        contents = [types.Content(role="user", parts=[types.Part.from_text(text="Siema")])]
        calls = []

        def fake_post(payload, api_key, timeout):
            calls.append(payload)
            return ProviderResponse(text="Cześć", sources=[])

        with (
            patch("openrouter_provider.search_web") as search,
            patch("openrouter_provider._post_responses", side_effect=fake_post),
        ):
            asyncio.run(generate(contents, chat_route, "instructions", self.settings))

        search.assert_not_called()
        self.assertEqual(len(calls), 1)

    def test_parses_text_and_deduplicates_source_citations(self):
        parsed = parse_response({
            "model": "google/gemma-4-31b-it:free",
            "output": [{
                "type": "message",
                "content": [{
                    "type": "output_text",
                    "text": "Odpowiedź.",
                    "annotations": [
                        {"type": "url_citation", "url_citation": {"title": "Example", "url": "https://example.com"}},
                        {"type": "url_citation", "url_citation": {"title": "Example", "url": "https://example.com"}},
                    ],
                }],
            }],
        })

        self.assertEqual(parsed.text, "Odpowiedź.")
        self.assertEqual(parsed.sources, [("Example", "https://example.com")])
        self.assertEqual(parsed.model, "google/gemma-4-31b-it:free")

    def test_parses_top_level_responses_output_text(self):
        parsed = parse_response({
            "model": "openrouter/free",
            "output_text": "Odpowiedź z routera.",
            "output": [],
        })

        self.assertEqual(parsed.text, "Odpowiedź z routera.")
        self.assertEqual(parsed.model, "openrouter/free")

    def test_empty_responses_are_retryable_by_model_fallback(self):
        with self.assertRaises(OpenRouterRequestError) as raised:
            parse_response({
                "status": "incomplete",
                "incomplete_details": {"reason": "max_output_tokens"},
                "output": [],
            })

        self.assertEqual(raised.exception.status_code, 200)
        self.assertTrue(raised.exception.retryable)
        self.assertIn("status=incomplete", str(raised.exception))
        self.assertIn("reason=max_output_tokens", str(raised.exception))

    def test_model_chain_skips_google_alternatives_for_google_primary(self):
        route = route_message("Siema, co tam?")
        settings = OpenRouterSettings.from_environment({
            "OPENROUTER_API_KEY": "test-key",
            "OPENROUTER_DEFAULT_MODEL": "google/gemma-4-31b-it:free",
            "OPENROUTER_FALLBACK_MODELS": (
                "google/gemma-4-26b-a4b-it:free,meta/muse-ember-1.1:free"
            ),
        })

        self.assertEqual(settings.model_chain(settings.model_for(route)), (
            "google/gemma-4-31b-it:free",
            "meta/muse-ember-1.1:free",
            "openrouter/free",
        ))

        payload = build_payload(
            [types.Content(role="user", parts=[types.Part.from_text(text="Siema")])],
            route,
            "instructions",
            settings,
        )

        self.assertEqual(payload["model"], "google/gemma-4-31b-it:free")
        self.assertNotIn("models", payload)

    def test_upstream_429_tries_the_next_free_model(self):
        route = route_message("Siema, co tam?")
        settings = OpenRouterSettings.from_environment({
            "OPENROUTER_API_KEY": "test-key",
            "OPENROUTER_DEFAULT_MODEL": "google/gemma-4-31b-it:free",
            "OPENROUTER_FALLBACK_MODELS": "openrouter/free",
        })
        contents = [types.Content(role="user", parts=[types.Part.from_text(text="Siema")])]
        calls = []

        def fake_post(payload, api_key, timeout):
            calls.append(payload)
            if len(calls) == 1:
                raise OpenRouterRequestError(
                    "OpenRouter returned HTTP 429",
                    status_code=429,
                    limit_source="upstream_provider_shared_pool",
                )
            return ProviderResponse(
                text="Cześć",
                sources=[],
                model="mock/free-model:free",
            )

        with patch("openrouter_provider._post_responses", side_effect=fake_post):
            response = asyncio.run(
                _generate_for_model(
                    contents,
                    route,
                    "instructions",
                    settings,
                    "google/gemma-4-31b-it:free",
                )
            )

        self.assertEqual([call["model"] for call in calls], [
            "google/gemma-4-31b-it:free",
            "openrouter/free",
        ])
        self.assertEqual(response.model, "mock/free-model:free")

    def test_unlabelled_429_switches_model_without_inflating_random_router_budget(self):
        route = route_message("Siema")
        settings = OpenRouterSettings(
            api_key="test-key", models={ResponseTier.CHAT: "vendor/chat:free"},
            fallback_model_list=("openrouter/free",),
        )
        with patch("openrouter_provider._post_responses", side_effect=[
            OpenRouterRequestError("rate limit", status_code=429),
            OpenRouterRequestError("reason=max_output_tokens", status_code=200, retryable=True),
        ]) as post:
            with self.assertRaisesRegex(OpenRouterRequestError, "max_output_tokens"):
                asyncio.run(generate([], route, "instructions", settings))
        self.assertEqual(
            [(call.args[0]["model"], call.args[0]["max_output_tokens"]) for call in post.call_args_list],
            [("vendor/chat:free", 512), ("openrouter/free", 512)],
        )

    def test_exhaustion_switches_model_without_raising_budget_and_stops_after_three(self):
        route = route_message("Porównaj te myszy i zweryfikuj źródła")
        settings = OpenRouterSettings(
            api_key="test-key", models={ResponseTier.WEB_RESEARCH: "vendor/main:free"},
            fallback_model_list=("vendor/backup:free", "vendor/third:free", "vendor/fourth:free"),
        )
        exhausted = OpenRouterRequestError("reason=max_output_tokens", status_code=200, retryable=True)
        with patch("openrouter_provider._post_responses", side_effect=exhausted) as post:
            with self.assertRaisesRegex(OpenRouterRequestError, "max_output_tokens"):
                asyncio.run(_generate_for_model([], route, "instructions", settings, "vendor/main:free"))
        self.assertEqual(
            [(call.args[0]["model"], call.args[0]["max_output_tokens"]) for call in post.call_args_list],
            [("vendor/main:free", 1200), ("vendor/backup:free", 1200), ("vendor/third:free", 1200)],
        )

    def test_image_requests_start_on_the_vision_model(self):
        route = route_message("Co jest na screenie?")
        settings = OpenRouterSettings.from_environment({"OPENROUTER_API_KEY": "test-key"})
        contents = [types.Content(role="user", parts=[
            types.Part.from_bytes(data=b"png", mime_type="image/png"),
            types.Part.from_text(text="Co jest na screenie?"),
        ])]
        calls = []

        def fake_post(payload, api_key, timeout):
            calls.append(payload["model"])
            return ProviderResponse(text="Widzę wynik.", sources=[], model=payload["model"])

        with patch("openrouter_provider._post_responses", side_effect=fake_post):
            response = asyncio.run(generate(contents, route, "instructions", settings))

        self.assertEqual(calls, ["nvidia/nemotron-3.5-super-vl:free"])
        self.assertEqual(response.model, "nvidia/nemotron-3.5-super-vl:free")

    def test_every_tier_defaults_to_the_free_model(self):
        settings = OpenRouterSettings.from_environment({
            "OPENROUTER_API_KEY": "test-key",
        })

        self.assertEqual(set(settings.models.values()), {DEFAULT_OPENROUTER_MODEL})
        self.assertEqual(settings.fallback_model_list, DEFAULT_OPENROUTER_FALLBACK_MODELS)
        self.assertTrue(settings.is_ready_for(route_message("Porównaj i zweryfikuj źródła")))

    def test_default_and_per_tier_model_can_be_overridden(self):
        settings = OpenRouterSettings.from_environment({
            "OPENROUTER_API_KEY": "test-key",
            "OPENROUTER_DEFAULT_MODEL": "vendor/default:free",
            "OPENROUTER_MODEL_WEB": "vendor/web:free",
        })

        self.assertEqual(settings.model_for(route_message("Siema")), "vendor/default:free")
        self.assertEqual(settings.model_for(route_message("co jest teraz najnowsze?")), "vendor/web:free")

    def test_paid_model_overrides_are_rejected(self):
        for variable, value in (
            ("OPENROUTER_DEFAULT_MODEL", "vendor/paid-model"),
            ("OPENROUTER_MODEL_CHAT", "vendor/paid-model"),
            ("OPENROUTER_MODEL_WEB", "vendor/paid-model"),
            ("OPENROUTER_FALLBACK_MODELS", "vendor/paid-model"),
        ):
            with self.subTest(variable=variable):
                with self.assertRaisesRegex(ValueError, ":free"):
                    OpenRouterSettings.from_environment({variable: value})

    def test_http_errors_include_safe_provider_code_and_message(self):
        body = json.dumps({
            "error": {
                "code": "rate_limit_exceeded",
                "message": "Provider returned error",
                "metadata": {
                    "provider_name": "Google AI Studio",
                    "limit_source": "upstream_provider_shared_pool",
                    "retry_after_seconds": 59,
                    "raw": "Gemma temporarily rate-limited upstream",
                },
            },
        }).encode()
        http_error = HTTPError(
            "https://openrouter.ai/api/v1/responses",
            429,
            "Too Many Requests",
            {},
            io.BytesIO(body),
        )

        with patch("openrouter_provider.urlopen", side_effect=http_error):
            with self.assertRaisesRegex(
                OpenRouterRequestError,
                r"HTTP 429 \(rate_limit_exceeded: Provider returned error: provider_name=Google AI Studio",
            ) as raised:
                _post_responses({}, "test-key", 1)

        detail = str(raised.exception)
        self.assertEqual(raised.exception.status_code, 429)
        self.assertEqual(raised.exception.limit_source, "upstream_provider_shared_pool")
        self.assertIn("limit_source=upstream_provider_shared_pool", detail)
        self.assertIn("retry_after=59s", detail)
        self.assertIn("temporarily rate-limited upstream", detail)

    def test_http_error_diagnostics_redact_api_keys(self):
        fake_key = "sk-or-v1-" + "1234567890abcdefghijklmnop"
        body = json.dumps({
            "error": {
                "code": "unauthorized",
                "message": f"Invalid credential {fake_key}",
            },
        }).encode()
        http_error = HTTPError(
            "https://openrouter.ai/api/v1/responses",
            401,
            "Unauthorized",
            {},
            io.BytesIO(body),
        )

        with patch("openrouter_provider.urlopen", side_effect=http_error):
            with self.assertRaises(OpenRouterRequestError) as raised:
                _post_responses({}, "test-key", 1)

        self.assertIn("[redacted key]", str(raised.exception))
        self.assertNotIn("1234567890", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
