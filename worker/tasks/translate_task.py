"""Translation tool task with simulated delay."""

import logging
import random
import time
from typing import Any

from worker.celery_app import celery_app

from .base import BaseToolTask

logger = logging.getLogger(__name__)

# Simulated translations (in reality would call an API)
MOCK_TRANSLATIONS = {
    "spanish": {
        "hello": "hola",
        "goodbye": "adiós",
        "thank you": "gracias",
        "how are you": "cómo estás",
        "good morning": "buenos días",
    },
    "french": {
        "hello": "bonjour",
        "goodbye": "au revoir",
        "thank you": "merci",
        "how are you": "comment allez-vous",
        "good morning": "bonjour",
    },
    "german": {
        "hello": "hallo",
        "goodbye": "auf wiedersehen",
        "thank you": "danke",
        "how are you": "wie geht es dir",
        "good morning": "guten morgen",
    },
}


@celery_app.task(base=BaseToolTask, bind=True, name="tools.translate")
def translate_task(
    self,
    tool_call_id: str,
    text: str,
    target_language: str,
    source_language: str = "english",
) -> dict[str, Any]:
    """
    Simulated translation tool that translates text to a target language.

    Simulates a 3-15 second delay to represent an external API call.
    """
    logger.info(
        f"Starting translate task: text='{text}', "
        f"target={target_language}, source={source_language}"
    )

    # Simulate API latency (3-15 seconds)
    delay = random.uniform(3, 15)
    time.sleep(delay)

    # Attempt to find a mock translation
    target_lang_lower = target_language.lower()
    text_lower = text.lower().strip()

    translated_text = text  # Default to original if no translation found

    if target_lang_lower in MOCK_TRANSLATIONS:
        translations = MOCK_TRANSLATIONS[target_lang_lower]
        if text_lower in translations:
            translated_text = translations[text_lower]
        else:
            # Simulate a translation by adding a prefix
            translated_text = f"[{target_language}] {text}"

    result = {
        "original_text": text,
        "translated_text": translated_text,
        "source_language": source_language,
        "target_language": target_language,
        "confidence": round(random.uniform(0.85, 0.99), 2),
    }

    logger.info(f"Translate task completed: {result}")
    return result
