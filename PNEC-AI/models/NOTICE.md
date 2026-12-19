# Pretrained model attribution

The following unmodified model files and tokenizers come from the public upstream repositories. Both upstream model cards designate Apache License 2.0. A [copy of the licence](LICENSE-2.0.txt) and the upstream model cards are included. No weights were fine-tuned or trained by the student team.

The system uses the ONNX CPU exports. The on-disk files are local inputs. Default operation makes no request to Hugging Face.

| Role | Upstream repository and revision | Original model card |
|---|---|---|
| encoder | [sentence-transformers/all-MiniLM-L6-v2 at 1110a243fd](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) | [README](encoder/README.md) |
| reranker | [cross-encoder/ms-marco-MiniLM-L6-v2 at 233902d25c](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2/tree/233902d25c440f23af6f7d6e94d2946bac0bee0a) | [README](reranker/README.md) |

## SHA-256 file digests

- models/encoder/model_quint8_avx2.onnx — b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21
- models/encoder/tokenizer.json — be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037
- models/reranker/model_quint8_avx2.onnx — c80a8b34256ea453093d612e3ac48d3d965a0c0a48c7906709af8b8e28461bf9
- models/reranker/tokenizer.json — d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66

The original ONNX path in each repository is onnx/model_quint8_avx2.onnx. Each tokenizer is tokenizer.json at repository root.

[RapidOCR](https://pypi.org/project/rapidocr/3.10.1/) supplies OCR models during package installation. [Ollama](https://docs.ollama.com/api/chat) and any generative model are separate optional software. They are not redistributed here.
