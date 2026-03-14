"""
Client per Anthropic Claude API.
Wrappa generation, structured output e prompt management.
"""
import logging
from typing import Any, Dict, List, Optional, Type
import json

import anthropic
from pydantic import BaseModel

logger = logging.getLogger(__name__)


class ClaudeClient:
    """
    Wrapper Anthropic Claude API.
    Supporta: generazione testo, JSON strutturato, streaming.
    """

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-6"):
        self.client = anthropic.AsyncAnthropic(api_key=api_key)
        self.model = model

    async def generate(self, system_prompt: str, user_prompt: str,
                        max_tokens: int = 2048,
                        temperature: float = 0.7) -> str:
        """Genera testo libero."""
        message = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
        )
        return message.content[0].text

    async def generate_structured(self, system_prompt: str, user_prompt: str,
                                   output_schema: Type[BaseModel],
                                   max_tokens: int = 4096) -> BaseModel:
        """
        Genera output strutturato usando tool_use come schema enforcement.
        Ritorna istanza Pydantic validata.
        """
        tool_def = {
            "name": "structured_output",
            "description": "Output strutturato per elaborazione programmatica",
            "input_schema": output_schema.model_json_schema(),
        }
        message = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{"role": "user", "content": user_prompt}],
            tools=[tool_def],
            tool_choice={"type": "tool", "name": "structured_output"},
        )
        for block in message.content:
            if block.type == "tool_use":
                return output_schema(**block.input)
        raise ValueError("Claude non ha restituito tool_use output")

    async def analyze_image(self, system_prompt: str, user_prompt: str,
                             image_url: str, max_tokens: int = 1024) -> str:
        """Analizza un'immagine (creatività ads competitor)."""
        message = await self.client.messages.create(
            model=self.model,
            max_tokens=max_tokens,
            system=system_prompt,
            messages=[{
                "role": "user",
                "content": [
                    {"type": "image", "source": {"type": "url", "url": image_url}},
                    {"type": "text", "text": user_prompt},
                ],
            }],
        )
        return message.content[0].text

    async def generate_variants(self, system_prompt: str, base_prompt: str,
                                 n_variants: int = 3, max_tokens: int = 2048) -> List[str]:
        """Genera N varianti indipendenti dello stesso contenuto."""
        variants = []
        for i in range(n_variants):
            variant_prompt = f"{base_prompt}\n\n[Variante {i+1} di {n_variants} — usa approccio diverso]"
            result = await self.generate(system_prompt, variant_prompt, max_tokens)
            variants.append(result)
        return variants
