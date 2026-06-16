"""Quick test to isolate segfault source."""
import os
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

import requests
import numpy as np

# Test 1: Load sentence transformers on CPU
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
print('1. Model loaded on CPU')

# Test 2: Embed something
emb = model.encode(['test query for project overview'])
print(f'2. Embedding done: shape={emb.shape}')

# Test 3: FAISS search
import faiss
dim = 384
base = faiss.IndexFlatL2(dim)
idx = faiss.IndexIDMap(base)
data = np.random.randn(100, dim).astype(np.float32)
ids = np.arange(100, dtype=np.int64)
idx.add_with_ids(data, ids)
D, I = idx.search(emb.astype(np.float32), 5)
print(f'3. FAISS search done: results={I[0]}')

# Test 4: Call Ollama
resp = requests.post('http://localhost:11434/api/generate', json={
    'model': 'phi3', 'prompt': 'Say hello', 'stream': False, 'options': {'num_predict': 20}
}, timeout=30)
print(f'4. Ollama: {resp.status_code}, response: {resp.json().get("response", "")[:50]}')

# Test 5: Threading (simulates uvicorn threadpool)
import concurrent.futures
def threaded_test():
    emb2 = model.encode(['another test query'])
    D2, I2 = idx.search(emb2.astype(np.float32), 3)
    resp2 = requests.post('http://localhost:11434/api/generate', json={
        'model': 'phi3', 'prompt': 'Say goodbye', 'stream': False, 'options': {'num_predict': 20}
    }, timeout=30)
    return f"thread OK: faiss={I2[0]}, ollama={resp2.status_code}"

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    f = ex.submit(threaded_test)
    result = f.result(timeout=60)
    print(f'5. ThreadPool: {result}')

print('\nALL TESTS PASSED - no segfault')
