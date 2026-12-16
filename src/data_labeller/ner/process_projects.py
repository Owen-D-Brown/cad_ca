from __future__ import annotations

import os

from transformers import AutoModelForTokenClassification, AutoTokenizer, pipeline

LABEL_TYPES = {
    "PER": "person",
    "ORG": "organisation",
    "LOC": "location",
    "MISC": "miscellaneous"
}

ner = None

def load_ner():
    global ner
    if ner is None:
        model_path = os.environ["MODEL_PATH"]
        tokenizer = AutoTokenizer.from_pretrained(model_path, local_files_only=True)
        model = AutoModelForTokenClassification.from_pretrained(model_path, local_files_only=True)
        ner = pipeline(
            "token-classification",
            model = model,
            tokenizer = tokenizer,
            aggregation_strategy="first",
            device=-1
        )
    return ner


def predict(text: str) -> list[dict]:
    if ner is None:
        load_ner()

    if not text:
        return []

    labels = []
    for result in ner(text):
        score = float(result["score"])
        if score < 0.7:
            continue

        raw = str(result.get("entity_group"))
        label = raw.removeprefix("B-").removeprefix("I-").upper()
        labels.append({
                "start": int(result["start"]),
                "end": int(result["end"]),
                "name": str(result["word"]),
                "type": LABEL_TYPES.get(label),
            })
    return labels