"""Opt-in Dahl feature probes. Output contains feature status only."""

import asyncio
import json

from langchain_core.tools import tool
from pydantic import BaseModel

from equity_research.config import Settings


class Reply(BaseModel):
    answer: str


@tool
def echo_probe(value: str) -> str:
    """Echo a test value for the provider capability check."""
    return value


async def run():
    model = Settings.load().model_client()
    prompt = "Respond with the word ready."

    def check(action):
        try:
            return bool(action())
        except Exception:  # noqa: BLE001 - record only feature status.
            return False

    async def asynchronous():
        try:
            return bool((await model.ainvoke(prompt)).content)
        except Exception:  # noqa: BLE001 - record only feature status.
            return False

    def native_tools():
        response = model.bind_tools([echo_probe], tool_choice="echo_probe").invoke(
            "Call echo_probe with value ready."
        )
        return any(call["name"] == "echo_probe" for call in response.tool_calls)

    def json_schema():
        response = model.with_structured_output(Reply, method="json_schema").invoke(
            "Return a JSON object with answer set to ready."
        )
        return isinstance(response, Reply) and response.answer.casefold() == "ready"

    print(json.dumps({
        "invoke": check(lambda: model.invoke(prompt).content),
        "native_tools": check(native_tools),
        "native_json_schema": check(json_schema),
        "streaming": check(lambda: any(chunk.content for chunk in model.stream(prompt))),
        "async": await asynchronous(),
    }, indent=2))


if __name__ == "__main__":
    asyncio.run(run())
