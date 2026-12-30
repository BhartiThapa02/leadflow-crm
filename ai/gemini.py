"""The only file that talks to Google Gemini. To change AI provider, change this file."""

import time
from dataclasses import dataclass

from django.conf import settings
from google import genai
from google.genai import types


# These are small jobs, so a little thinking is enough. It keeps answers fast and cheap.
QUICK = types.ThinkingConfig(thinking_level="low")


class AIUnavailable(Exception):
    """Gemini is off, too slow, over its limit, or gave an answer we can't use."""


@dataclass
class Usage:
    """How long a call took and how many tokens it used."""

    ms: int = 0
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def cost(self):
        return (
            self.input_tokens * settings.AI_PRICE_INPUT
            + self.output_tokens * settings.AI_PRICE_OUTPUT
        ) / 1_000_000


def is_on():
    return bool(settings.GEMINI_API_KEY)


def _client():
    """Use as `with _client() as client:`. The connection closes when the block ends."""
    if not is_on():
        raise AIUnavailable("No Gemini key is set.")
    # If Google is busy for a moment, try up to 3 times before giving up.
    retry = types.HttpRetryOptions(attempts=3, http_status_codes=[500, 502, 503, 504])
    return genai.Client(
        api_key=settings.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=60_000, retry_options=retry),
    )


def ask_for_fields(instructions, text, schema):
    """Ask Gemini to answer in the fixed fields of `schema`. Returns (answer, usage)."""
    started = time.monotonic()
    try:
        with _client() as client:
            response = client.models.generate_content(
                model=settings.GEMINI_MODEL,
                contents=text,
                config=types.GenerateContentConfig(
                    system_instruction=instructions,
                    thinking_config=QUICK,
                    response_mime_type="application/json",
                    response_json_schema=schema.model_json_schema(),
                ),
            )
        # Check the answer ourselves too. A model's word is not proof that the fields are right.
        answer = schema.model_validate_json(response.text or "")
    except AIUnavailable:
        raise
    except Exception as error:
        raise AIUnavailable(str(error)) from error
    count = response.usage_metadata
    usage = Usage(
        ms=int((time.monotonic() - started) * 1000),
        input_tokens=(count and count.prompt_token_count) or 0,
        output_tokens=((count and count.candidates_token_count) or 0)
        + ((count and count.thoughts_token_count) or 0),
    )
    return answer, usage


def embed(text, purpose):
    """Turn text into 768 numbers. Texts with a similar meaning get similar numbers."""
    prefix = "title: none | text: " if purpose == "document" else "task: search result | query: "
    try:
        with _client() as client:
            result = client.models.embed_content(
                model=settings.GEMINI_EMBED_MODEL,
                contents=[types.Content(parts=[types.Part.from_text(text=prefix + text)])],
                config=types.EmbedContentConfig(output_dimensionality=768),
            )
        return result.embeddings[0].values
    except AIUnavailable:
        raise
    except Exception as error:
        raise AIUnavailable(str(error)) from error


def chat_with_tools(instructions, question, tools, run_tool, max_steps=5):
    """Let Gemini choose from `tools` until it can answer. Returns its final text.

    `tools` only describes the functions. Our own code runs them in `run_tool`,
    so the AI can never do anything that is not on the list.
    """
    config = types.GenerateContentConfig(
        system_instruction=instructions,
        thinking_config=QUICK,
        tools=[types.Tool(function_declarations=tools)],
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )
    contents = [types.Content(role="user", parts=[types.Part.from_text(text=question)])]
    try:
        with _client() as client:
            for _ in range(max_steps):
                response = client.models.generate_content(
                    model=settings.GEMINI_MODEL, contents=contents, config=config
                )
                calls = response.function_calls or []
                if not calls:
                    if not response.text:
                        raise AIUnavailable("Gemini gave an empty answer.")
                    return response.text
                # Send Gemini's own turn back unchanged, then the results with matching ids.
                contents.append(response.candidates[0].content)
                results = []
                for call in calls:
                    part = types.Part.from_function_response(
                        name=call.name, response={"result": run_tool(call.name, dict(call.args or {}))}
                    )
                    part.function_response.id = call.id
                    results.append(part)
                contents.append(types.Content(role="user", parts=results))
    except AIUnavailable:
        raise
    except Exception as error:
        raise AIUnavailable(str(error)) from error
    raise AIUnavailable("The assistant needed too many steps.")
