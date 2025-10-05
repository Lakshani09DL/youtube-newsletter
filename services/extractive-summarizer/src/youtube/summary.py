import nltk
nltk.download('punkt_tab')
from sentence_transformers import SentenceTransformer, util
from nltk.tokenize import sent_tokenize
from embeddings.embedder import embed_extractive_summary
from db.mongo_client import store_extractive
from qdrant.qdrant_cli import insert_summary
import torch
from transformers import BartTokenizer, BartForConditionalGeneration
from sklearn.cluster import KMeans

# BART setup (abstractive)
bart_tokenizer = BartTokenizer.from_pretrained("facebook/bart-large-cnn")
bart_model = BartForConditionalGeneration.from_pretrained("facebook/bart-large-cnn")

sbert_model_name = "sentence-transformers/all-mpnet-base-v2"
sbert = SentenceTransformer(sbert_model_name)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
sbert.to(device)

# ---------------------------
# Hierarchical embeddings
# ---------------------------
def get_hierarchical_embeddings(text, segment_size=8):
    sentences = sent_tokenize(text)
    if not sentences:
        return [], torch.empty(0)
    sentence_embs = sbert.encode(sentences, convert_to_tensor=True).to(device)

    # Segment embeddings
    segment_embs = []
    for i in range(0, len(sentences), segment_size):
        chunk_emb = sentence_embs[i:i+segment_size].mean(dim=0)
        segment_embs.extend([chunk_emb] * min(segment_size, len(sentences)-i))
    segment_embs = torch.stack(segment_embs)

    # Weighted fusion
    enriched_embs = 0.7 * sentence_embs + 0.3 * segment_embs
    return sentences, enriched_embs

# ---------------------------
# Dynamic sentence count
# ---------------------------
def dynamic_top_k(n_sentences, short_k=20, long_k=50):
    if n_sentences < 200:
        return short_k
    elif n_sentences > 800:
        return long_k
    else:
        # Linear scaling
        return int(short_k + (long_k - short_k) * (n_sentences / 800))
    

# ---------------------------
# Cluster-based selection 
# ---------------------------

def select_sentences_cluster_with_lead_cosine(text, short_k=20, long_k=50, n_head=2):
    sentences, enriched_embs = get_hierarchical_embeddings(text)
    n_sentences = len(sentences)
    if n_sentences == 0:
        return ""

    top_k = dynamic_top_k(n_sentences, short_k=short_k, long_k=long_k)

    # Always include lead sentences
    selected_idx = list(range(min(n_head, n_sentences)))

    # If we already reached top_k, truncate
    selected_idx = selected_idx[:top_k]
    remaining = top_k - len(selected_idx)

    if remaining > 0 and n_sentences > len(selected_idx):
        # Cluster remaining sentences
        cluster_candidates = [i for i in range(n_sentences) if i not in selected_idx]
        n_clusters = min(remaining, max(1, len(cluster_candidates)//10))
        if n_clusters > 0:
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            cluster_embs = enriched_embs[cluster_candidates].cpu().numpy()
            cluster_ids = kmeans.fit_predict(cluster_embs)

            # Global embedding for cosine similarity
            global_emb = enriched_embs.mean(dim=0, keepdim=True)

            for cluster_id in range(n_clusters):
                cluster_idx = [cluster_candidates[i] for i in range(len(cluster_candidates)) if cluster_ids[i]==cluster_id]
                if not cluster_idx:
                    continue
                cluster_vectors = enriched_embs[cluster_idx]
                sims = util.pytorch_cos_sim(cluster_vectors, global_emb).cpu().numpy().flatten()
                
                # Pick top 3 sentences per cluster (or fewer if cluster smaller)
                top_n = min(3, len(cluster_idx))
                best_idxs = [cluster_idx[i] for i in sims.argsort()[-top_n:][::-1]]  # descending
                selected_idx.extend(best_idxs)
                
                if len(selected_idx) >= top_k:
                    break

    # Final selection: sorted and capped to top_k
    selected_idx = sorted(selected_idx)[:top_k]
    return " ".join([sentences[i] for i in selected_idx])




# ---------------------------
# Abstractive Refinement (Chunked BART)
# ---------------------------
def abstractive_refine(text, max_input_len=1024, max_output_len=250):
    """
    Refine extractive summary into an abstractive one using BART.
    Handles long texts by chunking.
    """
    if not text.strip():
        return ""

    sentences = sent_tokenize(text)
    chunks = []
    current_chunk = ""
    current_len = 0

    for sent in sentences:
        tokens = bart_tokenizer.tokenize(sent)
        if current_len + len(tokens) < max_input_len:
            current_chunk += " " + sent
            current_len += len(tokens)
        else:
            chunks.append(current_chunk.strip())
            current_chunk = sent
            current_len = len(tokens)
    if current_chunk:
        chunks.append(current_chunk.strip())

    summaries = []
    for chunk in chunks:
        inputs = bart_tokenizer([chunk], max_length=max_input_len, truncation=True, return_tensors="pt").to(device)
        summary_ids = bart_model.generate(
            **inputs,
            max_length=max_output_len,
            num_beams=4,
            length_penalty=2.0,
            early_stopping=True,
            no_repeat_ngram_size=3
        )
        chunk_summary = bart_tokenizer.decode(summary_ids[0], skip_special_tokens=True)
        summaries.append(chunk_summary)

    return " ".join(summaries)


def summarize_in_sections(transcript, section_word_limit=500, use_abstractive=True):
    """
    Split transcript into ~500-word sections, summarize each, then combine.
    """
    words = transcript.split()
    sections = []
    for i in range(0, len(words), section_word_limit):
        sections.append(" ".join(words[i:i+section_word_limit]))

    extractive_sections = []
    abstractive_sections = []

    for sec in sections:
        extractive_summary = select_sentences_cluster_with_lead_cosine(sec)
        extractive_sections.append(extractive_summary)

        if use_abstractive:
            abstractive_summary = abstractive_refine(extractive_summary)
            abstractive_sections.append(abstractive_summary)

    final_extractive = " ".join(extractive_sections)
    final_abstractive = " ".join(abstractive_sections) if use_abstractive else ""

    return {
        "extractive_sections": extractive_sections,
        "abstractive_sections": abstractive_sections,
        "final_extractive": final_extractive,
        "final_abstractive": final_abstractive
    }

# ---------------------------
# Unified Pipeline Wrapper
# ---------------------------
def generate_extractive_summary(transcript, use_abstractive=False):
    result = summarize_in_sections(transcript, section_word_limit=500, use_abstractive=use_abstractive)
    return result["final_abstractive"] if use_abstractive else result["final_extractive"]



def store_extractive_summary(video_id: str, extractive_summary: str, store_qdrant=True):
    """
    Store extractive summary in MongoDB and Qdrant .

    Args:
        video_id (str)
        extractive_summary (str)
        store_qdrant (bool): whether to store embedding in Qdrant
    """
    # Update MongoDB
    store_extractive(video_id=video_id,extractive_summary=extractive_summary)

    # Store embedding in Qdrant
    
    if store_qdrant:
        vector = embed_extractive_summary(extractive_summary)
        insert_summary(
            video_id=video_id,
            vector=vector.tolist() if hasattr(vector, "tolist") else vector,
            metadata={"video_id": video_id}
        )
