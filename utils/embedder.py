from fastapi import FastAPI
from pydantic import BaseModel
from sentence_transformers import SentenceTransformer

app = FastAPI()

MODEL_NAME = "Qwen/Qwen3-Embedding-0.6B"  
model = SentenceTransformer(MODEL_NAME, device="cpu")  

class EmbedReq(BaseModel):
    texts: list[str]

@app.post("/embed")
def embed(req: EmbedReq):
    emb = model.encode(
        req.texts,
        normalize_embeddings=True,
        batch_size=32,
        convert_to_numpy=True,
        show_progress_bar=False,
    )
    return {"embedding": emb.tolist()}
