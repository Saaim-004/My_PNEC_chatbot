"""CPU-only local ONNX inference. No Hub lookups, runtime downloads or API keys."""

from functools import lru_cache

import numpy as np

from .knowledge import ROOT


class Transformer:
    def __init__(self, folder, length):
        import onnxruntime as ort

        ort.disable_telemetry_events()
        from tokenizers import Tokenizer

        path = ROOT / "models" / folder
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=length)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        config = ort.SessionOptions()
        config.intra_op_num_threads = 2
        config.inter_op_num_threads = 1
        config.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
        self.session = ort.InferenceSession(
            str(path / "model_quint8_avx2.onnx"),
            sess_options=config,
            providers=["CPUExecutionProvider"],
        )

    def forward(self, items):
        encoded = self.tokenizer.encode_batch(items)
        inputs = {
            name: np.asarray([getattr(x, key) for x in encoded], dtype=np.int64)
            for name, key in [
                ("input_ids", "ids"),
                ("token_type_ids", "type_ids"),
                ("attention_mask", "attention_mask"),
            ]
        }
        return self.session.run(None, inputs)[0], inputs["attention_mask"]


class SemanticModels:
    def __init__(self):
        self.encoder = Transformer("encoder", 96)
        self.reranker = Transformer("reranker", 192)

    def embed(self, texts):
        chunks = []
        for i in range(0, len(texts), 24):
            states, attention = self.encoder.forward(texts[i : i + 24])
            mask = attention[..., None].astype(np.float32)
            # Mean pool only real tokens, then normalize for cosine via dot product.
            mean = (states * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
            chunks.append(mean / np.linalg.norm(mean, axis=1, keepdims=True).clip(min=1e-9))
        return np.vstack(chunks)

    def rerank(self, query, records):
        pairs = [(query, r.question + " " + r.answer) for r in records]
        logits, _ = self.reranker.forward(pairs)
        # A compressed ranking feature, never presented as a probability.
        return 1 / (1 + np.exp(-np.clip(logits.ravel(), -30, 30) / 3))


@lru_cache(maxsize=1)
def load_models():
    return SemanticModels()
