"""
Generatore di ads copy per Meta Ads — usa Claude per generare varianti.
"""
import logging
from typing import List
from pydantic import BaseModel

from marketing_ai.core.base_module import BaseModule
from marketing_ai.core.api_clients.claude_client import ClaudeClient
from marketing_ai.modules.ads_copy_generator.schemas import (
    AdsCopyRequest, AdsCopyOutput, AdsCopyBatch
)
from marketing_ai.modules.ads_copy_generator.prompts import (
    SYSTEM_PROMPT, COPY_GENERATION_PROMPT, AUDIENCE_NOTES, OFFER_NOTES
)

logger = logging.getLogger(__name__)


class _ClaudeVariantsOutput(BaseModel):
    variants: List[AdsCopyOutput]
    generation_notes: str = ""


class AdsCopyGenerator(BaseModule):
    """
    Genera N varianti di ads copy ottimizzate per Meta Ads.
    Input:  AdsCopyRequest (audience, offer, zona, tone)
    Output: AdsCopyBatch   (N varianti pronte)
    Pubblica evento: marketing.ads.copy_generated
    """

    def __init__(self, db, event_bus, settings):
        super().__init__(db, event_bus, settings)
        self.claude = ClaudeClient(
            api_key=settings.ANTHROPIC_API_KEY,
            model=settings.CLAUDE_MODEL,
        )

    async def generate(self, request: AdsCopyRequest) -> AdsCopyBatch:
        self.log_execution("generate_copy", {
            "zona": request.zona,
            "audience": request.audience_type,
            "offer": request.offer_type,
        })

        user_prompt = COPY_GENERATION_PROMPT.format(
            n_variants=request.n_variants,
            zona=request.zona,
            audience_type=f"{request.audience_type} — {AUDIENCE_NOTES.get(request.audience_type, '')}",
            offer_type=f"{request.offer_type} — {OFFER_NOTES.get(request.offer_type, '')}",
            tone=request.tone,
            price_info=f"€{request.property_avg_price_eur:,}/mq" if request.property_avg_price_eur else "non disponibile",
            social_proof_instruction="includi dati reali (es. '47 proprietari serviti a Milano')" if request.include_social_proof else "non includere",
            competitor_note=f"\nMESSAGGIO COMPETITOR DA BATTERE: {request.competing_message}" if request.competing_message else "",
        )

        result = await self.claude.generate_structured(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            output_schema=_ClaudeVariantsOutput,
        )

        batch = AdsCopyBatch(
            request=request,
            variants=result.variants,
            generation_notes=result.generation_notes,
        )

        # Salva nel DB e pubblica evento
        await self._persist_batch(batch)
        self.emit("marketing.ads.copy_generated", {
            "zona": request.zona,
            "audience_type": request.audience_type,
            "offer_type": request.offer_type,
            "n_variants": len(batch.variants),
        })

        return batch

    async def _persist_batch(self, batch: AdsCopyBatch) -> None:
        async with self.db.session() as session:
            for i, variant in enumerate(batch.variants):
                await session.execute(
                    """
                    INSERT INTO ads_copy_variants
                        (zona, audience_type, offer_type, headline, primary_text,
                         description, cta, hook, unique_value_prop, tone)
                    VALUES
                        (:zona, :audience_type, :offer_type, :headline, :primary_text,
                         :description, :cta, :hook, :unique_value_prop, :tone)
                    """,
                    {
                        "zona": batch.request.zona,
                        "audience_type": batch.request.audience_type,
                        "offer_type": batch.request.offer_type,
                        "headline": variant.headline,
                        "primary_text": variant.primary_text,
                        "description": variant.description,
                        "cta": variant.cta,
                        "hook": variant.hook,
                        "unique_value_prop": variant.unique_value_prop,
                        "tone": batch.request.tone,
                    }
                )
