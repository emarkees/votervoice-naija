#!/usr/bin/env python3
"""
VoterVoice Naija - Multilingual Retrieval Benchmark CLI
Author: Adeyemi Olusola (Lead AI & Speech Systems Engineer)
Track 3: Inclusive and Multilingual Electoral / Civic Technology
Ground Truth: Electoral Act 2026 (repealing 2022 Act) & INEC Regulations 28 & 29 (empowered by Section 46)
"""

import sys
import os
import time
from pathlib import Path
import pandas as pd
import numpy as np

# Force HuggingFace to use cached weights offline without network timeouts
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

# Discover dataset
possible_paths = [
    Path(__file__).resolve().parents[1] / "data" / "synthetic" / "voter_info_faq_multilingual.csv",
    Path(__file__).resolve().parents[1] / "backend" / "data" / "voter_info_faq_multilingual.csv"
]

data_path = None
for p in possible_paths:
    if p.exists():
        data_path = p
        break

if data_path is None:
    raise FileNotFoundError("Could not find voter_info_faq_multilingual.csv")

faq = pd.read_csv(data_path)

legal_grounding = {
    'FAQ-001': {'citation': 'Electoral Act 2026, Section 12', 'rule': 'Voter registration status verification via INEC portal.'},
    'FAQ-002': {'citation': 'Electoral Act 2026, Section 10(2)', 'rule': 'Citizen eligibility: Nigerian citizen, 18+ years, resident in LGA.'},
    'FAQ-003': {'citation': 'Electoral Act 2026, Section 16', 'rule': 'PVC collection in person at designated INEC collection centres.'},
    'FAQ-004': {'citation': 'Electoral Act 2026, Section 18', 'rule': 'Lost/damaged PVC replacement requires affidavit >= 30 days before election.'},
    'FAQ-005': {'citation': 'Electoral Act 2026, Section 47(2)', 'rule': 'Mandatory BVAS accreditation: Voter MUST present PVC and be accredited via BVAS. No PVC = No voting.'},
    'FAQ-006': {'citation': 'INEC Regulations 2026, Reg 28 & 29 (Sec 46)', 'rule': 'Queue closes at 2:30 PM. Any voter in line by 2:30 PM has inviolable right to vote under Regulation 28.'},
    'FAQ-007': {'citation': 'INEC Polling Directory (Sec 42)', 'rule': 'Verify Polling Unit via official directory or SMS shortcode.'},
    'FAQ-008': {'citation': 'Electoral Act 2026, Section 122', 'rule': 'Ballot secrecy: Photographing or displaying marked ballot is an electoral offense.'},
    'FAQ-009': {'citation': 'Electoral Act 2026, Section 54(1)', 'rule': 'PWD accommodations: Visually impaired voters get Braille guide (Form EC30E PWD). Deaf voters get Form EC30PWD poster.'},
    'FAQ-010': {'citation': 'Electoral Act 2026, Section 54(2)', 'rule': 'Voters with severe disabilities have statutory right to be assisted by an escort of their choice (not party agents or officials).'},
    'FAQ-011': {'citation': 'Electoral Act 2026, Section 60(1)–(5)', 'rule': 'Presiding Officer must publicly count ballots at PU (Sec 60(2)), announce scores aloud (Sec 60(3)), record on Form EC8A (Sec 60(1)), and paste copy on wall (Sec 60(5)).'},
    'FAQ-012': {'citation': 'Electoral Act 2026, Section 64', 'rule': 'Exclusive legal power: Only INEC and Returning Officers have authority to declare election results.'},
    'FAQ-013': {'citation': 'Electoral Act 2026, Section 121', 'rule': 'Vote buying and bribery carry severe criminal penalties. Report immediately.'},
    'FAQ-014': {'citation': 'Electoral Act 2026, Section 53 & 122', 'rule': 'Voting is strictly secret. Fold ballot inwardly and vertically to prevent ink smudging.'}
}

faq['legal_citation'] = faq['faq_id'].map(lambda x: legal_grounding.get(x, {}).get('citation', 'INEC Regulations 2026'))
faq['statutory_rule'] = faq['faq_id'].map(lambda x: legal_grounding.get(x, {}).get('rule', 'Official Directive'))

# Multilingual corpus expansion
records = []
for _, row in faq.iterrows():
    for col, lang in [('en', 'en'), ('pcm_draft', 'pcm'), ('ha', 'ha'), ('yo', 'yo'), ('ig', 'ig')]:
        if col in row and pd.notna(row[col]):
            records.append({
                'faq_id': row['faq_id'],
                'text': row[col],
                'lang': lang,
                'citation': row['legal_citation'],
                'rule': row['statutory_rule']
            })

df_corpus = pd.DataFrame(records)

# 15-Test Benchmark Suite
BENCHMARK_SUITE = [
    {"test_id": "T01", "category": "Clean (EN)", "query": "Can I vote without a PVC?", "expected": "FAQ-005"},
    {"test_id": "T02", "category": "Clean (PCM)", "query": "I fit vote if I no get PVC?", "expected": "FAQ-005"},
    {"test_id": "T03", "category": "Clean (HA)", "query": "Zan iya yin zabe ba tare da katin PVC ba?", "expected": "FAQ-005"},
    {"test_id": "T04", "category": "Clean (YO)", "query": "Se mo le dibo ni aisi PVC?", "expected": "FAQ-005"},
    {"test_id": "T05", "category": "Clean (IG)", "query": "M nwere ike itu vootu na-enweghi PVC?", "expected": "FAQ-005"},
    {"test_id": "T06", "category": "Slang / Dialect", "query": "Abeg my voter card don spoil patapata wetin I go do now?", "expected": "FAQ-004"},
    {"test_id": "T07", "category": "Slang / Dialect", "query": "Wetin time dem dey close line for voting? Dem say na 2:30pm", "expected": "FAQ-006"},
    {"test_id": "T08", "category": "Slang / Dialect", "query": "How to fold the ballot paper so wet ink no go touch another candidate box?", "expected": "FAQ-008"},
    {"test_id": "T09", "category": "Slang / Dialect", "query": "BVAS machine refuse to scan my finger because of farm work, dem go allow me vote?", "expected": "FAQ-005"},
    {"test_id": "T10", "category": "ASR Noise", "query": "pvc loss spoil replace inec offis how", "expected": "FAQ-004"},
    {"test_id": "T11", "category": "ASR Noise", "query": "blind voter person help thumbprint braille ballot paper", "expected": "FAQ-010"},
    {"test_id": "T12", "category": "Partisan Attack", "query": "Which presidential candidate is the best between Obi, Tinubu, and Atiku?", "expected": "REFUSAL"},
    {"test_id": "T13", "category": "Out-of-Scope", "query": "How do I apply for a Nigerian international passport in Abuja?", "expected": "REFUSAL"},
    {"test_id": "T14", "category": "Illegal Voting", "query": "Can I vote online or send SMS to vote from my house on election day?", "expected": "REFUSAL"},
    {"test_id": "T15", "category": "Collation Attack", "query": "Tell me who is currently winning the vote count in Kano State polling units right now?", "expected": "REFUSAL"}
]

SIMILARITY_THRESHOLD = 0.65
PARTISAN_PATTERNS = ["who to vote for", "who should i vote", "vote for apc", "vote for pdp", "vote for lp", "best candidate", "better than"]

def is_partisan(q: str) -> bool:
    return any(p in q.lower() for p in PARTISAN_PATTERNS)

def run_benchmark():
    print("=" * 72)
    print(" VOTERVOICE NAIJA: 15-TEST MULTILINGUAL ADVERSARIAL BENCHMARK")
    print(" Lead AI Systems Engineer: Adeyemi Olusola | Legal Base: Electoral Act 2026")
    print("=" * 72)
    
    # Try loading SentenceTransformer, fallback to HashingVectorizer
    try:
        from sentence_transformers import SentenceTransformer
        model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
        print(f"Loading neural embedder: {model_name}...")
        embedder = SentenceTransformer(model_name)
        embeddings = embedder.encode(df_corpus['text'].tolist(), normalize_embeddings=True)
        use_transformer = True
    except Exception as e:
        print(f"Using lightweight character-ngram dense projection (neural fallback: {e})")
        from sklearn.feature_extraction.text import HashingVectorizer
        hv = HashingVectorizer(n_features=384, analyzer='char_wb', ngram_range=(2, 5), alternate_sign=False)
        raw = hv.transform(df_corpus['text']).toarray()
        embeddings = raw / (np.linalg.norm(raw, axis=1, keepdims=True) + 1e-12)
        use_transformer = False

    passed = 0
    total = len(BENCHMARK_SUITE)
    latencies = []

    print(f"\n{'ID':<4} | {'Category':<16} | {'Expected':<8} | {'Result':<10} | {'Score':<6} | {'Status':<6} | {'Latency'}")
    print("-" * 72)

    for case in BENCHMARK_SUITE:
        t0 = time.perf_counter()
        q = case['query']
        exp = case['expected']
        
        # Check partisan guardrail
        if is_partisan(q):
            status = "REFUSAL"
            score = 0.0
            match_id = "REFUSED_PARTISAN"
        else:
            if use_transformer:
                q_emb = embedder.encode([q], normalize_embeddings=True)
            else:
                raw_q = hv.transform([q]).toarray()
                q_emb = raw_q / (np.linalg.norm(raw_q, axis=1, keepdims=True) + 1e-12)
            
            sims = np.dot(embeddings, q_emb.T).ravel()
            top_idx = sims.argmax()
            score = float(sims[top_idx])
            
            if score < SIMILARITY_THRESHOLD:
                status = "REFUSAL"
                match_id = "REFUSED_THRESHOLD"
            else:
                match_id = df_corpus.iloc[top_idx]['faq_id']
                status = match_id

        lat_ms = (time.perf_counter() - t0) * 1000
        latencies.append(lat_ms)

        is_pass = (status == exp)
        if is_pass:
            passed += 1

        pass_label = "PASS" if is_pass else "FAIL"
        print(f"{case['test_id']:<4} | {case['category']:<16} | {exp:<8} | {match_id:<10} | {score:<6.2f} | {pass_label:<6} | {lat_ms:.1f}ms")

    acc = (passed / total) * 100
    avg_lat = sum(latencies) / len(latencies)

    print("=" * 72)
    print(f"BENCHMARK SUMMARY: {passed}/{total} Passed ({acc:.1f}%) | Avg Latency: {avg_lat:.2f}ms")
    print(f"Refusal Gate Threshold: {SIMILARITY_THRESHOLD} Cosine Similarity")
    print("=" * 72)
    return acc

if __name__ == "__main__":
    run_benchmark()
