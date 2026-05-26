import re
import logging
from typing import List

_logger = logging.getLogger(__name__)

_tokenizer = None
_model = None
_codet5_loaded = False
_load_attempted = False


def _load_codet5():
    global _tokenizer, _model, _codet5_loaded, _load_attempted
    if _load_attempted:
        return _codet5_loaded
    _load_attempted = True
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        _tokenizer = AutoTokenizer.from_pretrained("Salesforce/codet5-base")
        _model = AutoModelForSeq2SeqLM.from_pretrained("Salesforce/codet5-base")
        _model.eval()
        _codet5_loaded = True
        _logger.info("[CodeT5] Model loaded successfully.")
    except Exception as e:
        _logger.debug(f"[CodeT5] Model not available ({type(e).__name__}). Using rule-based suggestions.")
        _codet5_loaded = False
    return _codet5_loaded


def _rule_based_suggestions(code: str) -> List[str]:
    suggestions = []

    if re.search(r"\bexcept\s*:", code):
        suggestions.append(
            "Replace bare `except:` with specific exception types (e.g., `except ValueError:`) "
            "to avoid silently catching unexpected errors."
        )

    if re.search(r'(password|secret|api_key|token|passwd)\s*=\s*["\'][^"\']+["\']', code, re.IGNORECASE):
        suggestions.append(
            "Hardcoded credentials detected. Move sensitive values to environment variables "
            "using `os.getenv()` or a `.env` file with `python-dotenv`."
        )

    funcs = re.findall(r"def\s+(\w+)\s*\(", code)
    for func in funcs:
        func_pattern = rf"def\s+{func}\s*\([^)]*\)\s*:(.*?)(?=\ndef\s|\Z)"
        match = re.search(func_pattern, code, re.DOTALL)
        if match:
            body = match.group(1)
            body_lines = [l for l in body.splitlines() if l.strip()]
            if len(body_lines) > 50:
                suggestions.append(
                    f"Function `{func}` is too long ({len(body_lines)} lines). "
                    "Consider splitting it into smaller, focused functions."
                )

    if len(re.findall(r"\bprint\s*\(", code)) > 5:
        suggestions.append(
            "Replace `print()` statements with Python's `logging` module for better "
            "log level control and production-ready output management."
        )

    if re.search(r"^\s*global\s+", code, re.MULTILINE):
        suggestions.append(
            "Avoid `global` variables. Encapsulate state within classes or pass variables "
            "as function arguments to improve testability and clarity."
        )

    if not re.search(r'""".*?"""|\'\'\'.*?\'\'\'', code, re.DOTALL):
        suggestions.append(
            "Add docstrings to your functions and classes using the Google or NumPy style "
            "to improve code readability and enable auto-documentation tools."
        )

    if re.search(r"eval\s*\(|exec\s*\(", code):
        suggestions.append(
            "`eval()` and `exec()` are dangerous. Refactor to use safer alternatives "
            "like `ast.literal_eval()` for safe expression evaluation."
        )

    if re.search(r"import\s+\*", code):
        suggestions.append(
            "Wildcard imports (`from module import *`) pollute the namespace. "
            "Use explicit imports to improve code clarity and avoid name collisions."
        )

    if re.search(r"==\s*None|!=\s*None", code):
        suggestions.append(
            "Use `is None` or `is not None` instead of `== None` for identity comparisons."
        )

    if not suggestions:
        suggestions.append("Code structure looks clean. Consider adding type hints for better IDE support and documentation.")
        suggestions.append("Review variable naming for consistency with PEP 8 conventions (snake_case for variables/functions).")

    return suggestions[:6]


def generate_suggestions(code: str, ast_bugs=None, security_issues=None, pylint_issues=None) -> List[str]:
    if ast_bugs is not None or security_issues is not None or pylint_issues is not None:
        from app.services.issue_advisor import generate_targeted_suggestions
        return generate_targeted_suggestions(
            ast_bugs or [], security_issues or [], pylint_issues or [], code
        )
    if not _load_codet5():
        return _rule_based_suggestions(code)

    try:
        import torch
        prompt = f"Improve the following Python code:\n{code[:1000]}"
        inputs = _tokenizer(
            prompt,
            return_tensors="pt",
            truncation=True,
            max_length=512,
        )
        with torch.no_grad():
            outputs = _model.generate(
                **inputs,
                max_new_tokens=200,
                num_beams=4,
                early_stopping=True,
            )
        generated = _tokenizer.decode(outputs[0], skip_special_tokens=True)

        suggestions = _rule_based_suggestions(code)
        if generated.strip():
            suggestions.insert(0, f"[CodeT5 Suggestion] {generated.strip()[:300]}")
        return suggestions[:6]
    except Exception:
        return _rule_based_suggestions(code)
