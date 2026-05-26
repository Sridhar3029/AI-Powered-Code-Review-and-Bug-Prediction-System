import re
import logging
from typing import Optional

_logger = logging.getLogger(__name__)

_tokenizer = None
_model = None
_codebert_loaded = False
_load_attempted = False


def _load_codebert():
    global _tokenizer, _model, _codebert_loaded, _load_attempted
    if _load_attempted:
        return _codebert_loaded
    _load_attempted = True
    try:
        from transformers import AutoTokenizer, AutoModel
        import torch
        _tokenizer = AutoTokenizer.from_pretrained("microsoft/codebert-base")
        _model = AutoModel.from_pretrained("microsoft/codebert-base")
        _model.eval()
        _codebert_loaded = True
        _logger.info("[CodeBERT] Model loaded successfully.")
    except Exception as e:
        _logger.debug(f"[CodeBERT] Model not available ({type(e).__name__}). Using fallback analysis.")
        _codebert_loaded = False
    return _codebert_loaded


def _fallback_semantic_analysis(code: str) -> str:
    issues = []
    lines = code.splitlines()
    total_lines = len([l for l in lines if l.strip()])

    func_count = len(re.findall(r"\bdef\s+\w+", code))
    class_count = len(re.findall(r"\bclass\s+\w+", code))
    import_count = len(re.findall(r"^\s*(import|from)\s+", code, re.MULTILINE))
    comment_lines = len([l for l in lines if l.strip().startswith("#")])
    has_docstrings = bool(re.search(r'""".*?"""', code, re.DOTALL) or re.search(r"'''.*?'''", code, re.DOTALL))
    bare_except = len(re.findall(r"\bexcept\s*:", code))
    hardcoded_creds = len(re.findall(r'(password|secret|api_key|token)\s*=\s*["\'][^"\']+["\']', code, re.IGNORECASE))
    global_vars = len(re.findall(r"^\s*global\s+", code, re.MULTILINE))
    print_calls = len(re.findall(r"\bprint\s*\(", code))

    doc_ratio = comment_lines / max(total_lines, 1)

    summary_parts = [
        f"Code contains {total_lines} lines with {func_count} function(s) and {class_count} class(es).",
    ]

    if has_docstrings:
        summary_parts.append("Docstrings detected — good documentation practice.")
    else:
        summary_parts.append("No docstrings found — consider adding documentation.")

    if doc_ratio < 0.05 and total_lines > 30:
        issues.append("Low comment ratio — code may be hard to maintain.")
    
    if bare_except > 0:
        issues.append(f"Found {bare_except} bare except clause(s) — too broad exception handling.")
    
    if hardcoded_creds > 0:
        issues.append(f"Potential hardcoded credentials detected ({hardcoded_creds} occurrence(s)).")

    if global_vars > 3:
        issues.append(f"Excessive use of global variables ({global_vars}) — consider encapsulation.")

    if print_calls > 10:
        issues.append(f"High number of print statements ({print_calls}) — consider using logging.")

    if func_count > 0:
        avg_func_len = total_lines / func_count
        if avg_func_len > 50:
            issues.append("Some functions appear to be too long — consider refactoring.")

    if issues:
        summary_parts.append("Semantic patterns identified: " + " | ".join(issues))
    else:
        summary_parts.append("No critical semantic anti-patterns detected.")

    return " ".join(summary_parts)


def analyze_with_codebert(code: str) -> str:
    if not _load_codebert():
        return _fallback_semantic_analysis(code)

    try:
        import torch
        max_length = 512
        tokens = _tokenizer(
            code[:2000],
            return_tensors="pt",
            truncation=True,
            max_length=max_length,
            padding=True,
        )
        with torch.no_grad():
            outputs = _model(**tokens)

        cls_embedding = outputs.last_hidden_state[:, 0, :]
        embedding_norm = torch.norm(cls_embedding).item()

        structural_summary = _fallback_semantic_analysis(code)

        semantic_score = min(100, max(0, embedding_norm / 10 * 100))
        return (
            f"[CodeBERT Semantic Analysis] Embedding norm: {embedding_norm:.2f} | "
            f"Semantic complexity score: {semantic_score:.1f}/100. {structural_summary}"
        )
    except Exception as e:
        return _fallback_semantic_analysis(code)
