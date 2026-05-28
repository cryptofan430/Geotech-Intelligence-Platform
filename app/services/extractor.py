from __future__ import annotations

import json
import re

from app.config import settings
from app.schemas.borehole import BoreholeExtracted

SYSTEM_PROMPT = """You are a geotechnical data extraction specialist.
Extract structured data from SPT (Standard Penetration Test) borehole reports.

Return ONLY valid JSON matching this schema:
{
  "code": "string (borehole ID)",
  "name": "string or null",
  "latitude": number or null,
  "longitude": number or null,
  "raw_location": "string or null",
  "coordinate_system": "string or null (e.g. WGS84, SIRGAS2000 UTM 22S)",
  "elevation_m": number or null,
  "groundwater_depth_m": number or null,
  "total_depth_m": number or null,
  "project_name": "string or null",
  "soil_layers": [
    {
      "depth_from_m": number,
      "depth_to_m": number,
      "description": "string",
      "uscs_class": "string or null",
      "color": "string or null",
      "consistency": "string or null"
    }
  ],
  "spt_readings": [
    {
      "depth_m": number,
      "n_value": integer or null,
      "blows_1": integer or null,
      "blows_2": integer or null,
      "blows_3": integer or null,
      "recovery_pct": number or null,
      "notes": "string or null"
    }
  ],
  "confidence": number between 0 and 1,
  "notes": "string or null"
}

Rules:
- Depths in meters unless clearly stated otherwise (convert if needed).
- N-value is the SPT blow count (typically sum of 2nd and 3rd 15cm intervals, max 50).
- If coordinates are UTM, keep raw_location and coordinate_system; set lat/lon null unless convertible.
- Use empty arrays when no layers or SPT data found.
- confidence reflects extraction certainty (0-1).
"""


def _parse_json_response(raw: str) -> dict:
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


async def extract_borehole_data(text: str, filename: str) -> BoreholeExtracted:
    user_prompt = f"Source file: {filename}\n\nReport text:\n{text[:120_000]}"

    if settings.ai_provider == "anthropic":
        data = await _extract_anthropic(user_prompt)
    else:
        data = await _extract_openai(user_prompt)

    return BoreholeExtracted.model_validate(data)


async def _extract_openai(user_prompt: str) -> dict:
    from openai import AsyncOpenAI

    client = AsyncOpenAI(api_key=settings.openai_api_key)
    response = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
    )
    content = response.choices[0].message.content or "{}"
    return _parse_json_response(content)


async def _extract_anthropic(user_prompt: str) -> dict:
    from anthropic import AsyncAnthropic

    client = AsyncAnthropic(api_key=settings.anthropic_api_key)
    response = await client.messages.create(
        model=settings.anthropic_model,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
        temperature=0.1,
    )
    content = response.content[0].text if response.content else "{}"
    return _parse_json_response(content)
