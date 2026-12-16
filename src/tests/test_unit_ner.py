from data_labeller.ner import process_projects as pp


class FakePipeline:
    def __init__(self, results):
        self.results = results
    def __call__(self, text):
        return self.results


def test_predict_filters_low_confidence(monkeypatch):
    monkeypatch.setattr(pp, "ner", FakePipeline([
        {"score": 0.5, "entity_group": "PER", "start": 0, "end": 3, "word": "Tom"},
    ]))
    assert pp.predict("Tom") == []


def test_predict_maps_and_normalises_labels(monkeypatch):
    monkeypatch.setattr(pp, "ner", FakePipeline([
        {"score": 0.9, "entity_group": "B-PER", "start": 0, "end": 3, "word": "Tom"},
        {"score": 0.8, "entity_group": "ORG", "start": 10, "end": 13, "word": "IBM"},
    ]))
    labels = pp.predict("Tom works at IBM")
    assert labels[0]["type"] == "person"
    assert labels[1]["type"] == "organisation"


def test_predict_empty_text_returns_no_labels(monkeypatch):
    monkeypatch.setattr(pp, "ner", FakePipeline([{"score": 0.99}]))
    assert pp.predict("") == []