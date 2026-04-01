import json
import os
import numpy as np
import torch

def generate_embeddings():
    """One-time script to generate embeddings.npy using torch model."""
    
    # Load schemes
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, '..', 'data', 'schemes.json')
    
    print(f'Loading schemes from {data_path}')
    with open(data_path, 'r', encoding='utf-8') as f:
        schemes = json.load(f)
    
    print(f'Loaded {len(schemes)} schemes')
    
    # Load torch model
    print('Loading torch model...')
    model = torch.hub.load('sentence-transformers/all-MiniLM-L6-v2', 'sentence_transformer')
    
    # Create texts
    def create_scheme_text(scheme):
        parts = [
            scheme.get('scheme_name', ''),
            scheme.get('category', ''),
            scheme.get('description', ''),
            scheme.get('benefits', ''),
            scheme.get('state', ''),
            ' '.join(scheme.get('occupation', [])),
            ' '.join(scheme.get('tags', [])),
        ]
        return ' | '.join(filter(None, parts))
    
    scheme_texts = [create_scheme_text(s) for s in schemes]
    
    # Encode
    print('Encoding schemes...')
    embeddings = model.encode(scheme_texts, show_progress_bar=True, batch_size=32, convert_to_numpy=True)
    
    # Normalize for cosine
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    embeddings = embeddings / (norms + 1e-10)
    
    # Save
    np.save(os.path.join(base_dir, 'embeddings.npy'), embeddings)
    print(f'Saved embeddings.npy: shape {embeddings.shape}')
    
    return embeddings.shape

if __name__ == '__main__':
    generate_embeddings()

