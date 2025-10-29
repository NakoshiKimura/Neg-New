import os, logging
from transformers import pipeline
from langdetect import detect
import nltk
from nltk.tokenize import sent_tokenize

# Ensure tokenizer data is available
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt', quiet=True)

log = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# MODEL SELECTION
# -----------------------------------------------------------------------------
# Default to lightweight BART model (no SentencePiece needed)
ZS_MODEL = os.environ.get("ZS_MODEL", "facebook/bart-large-mnli")
SUM_MODEL = os.environ.get("SUM_MODEL", "facebook/bart-large-cnn")  # lightweight summarizer

_ZS = None
_SUM = None

def get_zero_shot():
    """Load zero-shot classification pipeline safely."""
    global _ZS
    if _ZS is not None:
        return _ZS
    try:
        _ZS = pipeline("zero-shot-classification", model=ZS_MODEL, device=-1)
        log.info(f"Loaded zero-shot model: {ZS_MODEL}")
    except Exception as e:
        log.error(f"Failed to load zero-shot model {ZS_MODEL}: {e}")
        _ZS = None
    return _ZS

def get_summarizer():
    """Load summarization model safely."""
    global _SUM
    if _SUM is not None:
        return _SUM
    try:
        _SUM = pipeline("summarization", model=SUM_MODEL, tokenizer=SUM_MODEL, device=-1)
        log.info(f"Loaded summarization model: {SUM_MODEL}")
    except Exception as e:
        log.error(f"Failed to load summarizer {SUM_MODEL}: {e}")
        _SUM = None
    return _SUM

# -----------------------------------------------------------------------------
# LANGUAGE DETECTION
# -----------------------------------------------------------------------------
def autodetect_lang(text):
    try:
        return detect(text)
    except Exception:
        return "en"

# -----------------------------------------------------------------------------
# CLASSIFICATION LABELS
# -----------------------------------------------------------------------------
CANDIDATE_LABELS = [
    "bankruptcy", "fraud", "data breach", "ransomware", "cyber attack",
    "money laundering", "sanctions violation", "corruption", "bribery",
    "regulatory fine", "lawsuit", "whistleblower", "product recall",
    "service outage", "environmental violation", "safety incident",
    "negative review", "customer complaint", "minor incident"
]

# -----------------------------------------------------------------------------
# MAIN CLASSIFY FUNCTION
# -----------------------------------------------------------------------------
def classify(text):
    """Perform zero-shot classification. Returns a dict with label and score."""
    zs = get_zero_shot()
    if zs is None:
        # Fallback if model failed
        return {"label": "unknown", "score": 0.0}
    try:
        result = zs(text, CANDIDATE_LABELS, multi_label=False)
        return {
            "label": result["labels"][0],
            "score": float(result["scores"][0])
        }
    except Exception as e:
        log.error(f"Classification failed: {e}")
        return {"label": "unknown", "score": 0.0}

# -----------------------------------------------------------------------------
# SUMMARIZATION
# -----------------------------------------------------------------------------
def summarize(text, max_words=80):
    s = get_summarizer()
    if s is not None:
        try:
            out = s(text, max_length=128, min_length=32, do_sample=False, truncation=True)
            return out[0]["summary_text"].strip()
        except Exception as e:
            log.warning(f"Summarization fallback: {e}")
    # Fallback to first sentences
    sents = sent_tokenize(text)
    return " ".join(sents[:2])[:600]