import os
import time
from pathlib import Path
from typing import Any, Literal

# ── 强制缓存进 D 盘，绝不写 C:\Users\…\.cache ──────────────
BASE = Path(__file__).resolve().parent
os.environ.setdefault("HF_HOME", str(BASE / "hf_cache"))
os.environ.setdefault("TRANSFORMERS_CACHE", str(BASE / "hf_cache" / "transformers"))
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
# ───────────────────────────────────────────────────────────

import torch
from transformers import AutoConfig, AutoModelForSequenceClassification, AutoTokenizer
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field
import uvicorn

MODEL_ID = "BAAI/bge-reranker-v2-m3"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
PORT = 9997

print(f"\nLoading: {MODEL_ID} -> device={DEVICE}")

cfg = AutoConfig.from_pretrained(MODEL_ID, trust_remote_code=True)

model = AutoModelForSequenceClassification.from_pretrained(
    MODEL_ID,
    config=cfg,
    trust_remote_code=True,
    torch_dtype=torch.float16 if DEVICE == "cuda" else torch.float32,
).to(DEVICE).eval()

tokenizer = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)

print(f"Model ready on [{DEVICE}]\n")

# ── FastAPI ─────────────────────────────────────────────────
app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class ErrorBody(BaseModel):
    message: str
    type: str = "invalid_request_error"
    param: str | None = None
    code: str | None = None


class DocumentObject(BaseModel):
    text: str | None = None
    content: str | None = None

    model_config = ConfigDict(extra="allow")


class RerankRequest(BaseModel):
    model: str | None = None
    query: str
    documents: list[str | DocumentObject]
    top_n: int | None = Field(default=None, ge=1)
    top_k: int | None = Field(default=None, ge=1)
    return_documents: bool = False
    max_length: int = Field(default=512, ge=1, le=4096)


class RerankResult(BaseModel):
    index: int
    relevance_score: float
    document: str | None = None


class RerankResponse(BaseModel):
    id: str
    object: Literal["list"] = "list"
    model: str
    results: list[RerankResult]
    meta: dict[str, Any]


def _bad_request(message: str, *, param: str | None = None, code: str | None = None) -> HTTPException:
    return HTTPException(
        status_code=400,
        detail={"error": ErrorBody(message=message, param=param, code=code).model_dump()},
    )


def _extract_document_text(doc: str | DocumentObject) -> str:
    if isinstance(doc, str):
        if not doc.strip():
            raise _bad_request("Document text must not be empty.", param="documents")
        return doc

    text = doc.content or doc.text
    if not text or not text.strip():
        raise _bad_request(
            "Each document object must include a non-empty 'text' or 'content' field.",
            param="documents",
            code="invalid_document",
        )
    return text


def _score(query: str, doc: str, max_length: int) -> float:
    """单对 (query, doc) 交叉编码器打分"""
    inputs = tokenizer(
        [query], [doc],
        padding=True, truncation=True, max_length=max_length,
        return_tensors="pt",
    ).to(DEVICE)

    with torch.no_grad():
        logits = model(**inputs).logits
        val = logits.squeeze(-1).squeeze(0)
        return float(val if val.ndim == 0 else val[-1])

@app.post("/v1/rerank", response_model=RerankResponse)
async def rerank_endpoint(payload: RerankRequest):
    if payload.model and payload.model != MODEL_ID:
        raise _bad_request(
            f"Unsupported model '{payload.model}'. Available model: '{MODEL_ID}'.",
            param="model",
            code="model_not_found",
        )

    if not payload.query.strip():
        raise _bad_request("Query must not be empty.", param="query")

    if not payload.documents:
        raise _bad_request("Documents must contain at least one item.", param="documents")

    limit = payload.top_n or payload.top_k or len(payload.documents)
    docs_with_text = [(idx, _extract_document_text(doc)) for idx, doc in enumerate(payload.documents)]

    results = []
    for idx, text in docs_with_text:
        score = _score(payload.query, text, payload.max_length)
        item = RerankResult(index=idx, relevance_score=float(score))
        if payload.return_documents:
            item.document = text
        results.append(item)

    results.sort(key=lambda x: x.relevance_score, reverse=True)
    results = results[:limit]

    return RerankResponse(
        id=f"rerank-{int(time.time() * 1000)}",
        model=payload.model or MODEL_ID,
        results=results,
        meta={
            "model": MODEL_ID,
            "input_count": len(payload.documents),
            "returned_count": len(results),
            "max_length": payload.max_length,
        },
    )
    
    
@app.get("/v1/models")
async def list_models():
    """OpenAI 兼容的模型列表接口"""
    return {
        "object": "list",
        "data": [{
            "id": MODEL_ID,
            "object": "model",
            "created": 1715367049,
            "owned_by": "BAAI"
        }]
    }

@app.get("/health")
async def health():
    return {
        "ok": True,
        "device": DEVICE,
        "model": MODEL_ID,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
    }

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=PORT)
