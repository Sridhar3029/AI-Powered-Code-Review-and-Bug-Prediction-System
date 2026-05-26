import ast
import re
from typing import Dict, Any

# ── Universal regex patterns for counting code constructs ────────────────────
_FUNC_PATTERNS = {
    "javascript": re.compile(r'\b(?:function\s+\w+|(?:const|let|var)\s+\w+\s*=\s*(?:async\s*)?\(|=>\s*\{|\basync\s+function)'),
    "java":       re.compile(r'(?:public|private|protected|static|\s)+[\w<>\[\]]+\s+\w+\s*\([^)]*\)\s*(?:throws\s+\w+\s*)?\{'),
    "c":          re.compile(r'^\s*[\w\*]+\s+\w+\s*\([^;]*\)\s*\{', re.MULTILINE),
    "cpp":        re.compile(r'^\s*[\w\*:<>]+\s+\w[\w:]*\s*\([^;]*\)\s*(?:const\s*)?\{', re.MULTILINE),
    "html":       re.compile(r''),
    "css":        re.compile(r''),
}
_CLASS_PATTERNS = {
    "javascript": re.compile(r'\bclass\s+\w+'),
    "java":       re.compile(r'\bclass\s+\w+'),
    "c":          re.compile(r'\bstruct\s+\w+'),
    "cpp":        re.compile(r'\b(?:class|struct)\s+\w+'),
    "html":       re.compile(r''),
    "css":        re.compile(r''),
}
_BRANCH_PATTERNS = {
    "javascript": re.compile(r'\b(?:if|else\s+if|for|while|case|catch)\b'),
    "java":       re.compile(r'\b(?:if|else\s+if|for|while|case|catch)\b'),
    "c":          re.compile(r'\b(?:if|else\s+if|for|while|switch|case)\b'),
    "cpp":        re.compile(r'\b(?:if|else\s+if|for|while|switch|case|catch)\b'),
    "html":       re.compile(r''),
    "css":        re.compile(r''),
}


def count_lines(code: str) -> int:
    return len([l for l in code.splitlines() if l.strip()])


def count_nesting_depth(code: str) -> int:
    max_depth = 0
    current_depth = 0
    indent_stack = []
    for line in code.splitlines():
        stripped = line.lstrip()
        if not stripped:
            continue
        indent = len(line) - len(stripped)
        if indent_stack and indent <= indent_stack[-1]:
            while indent_stack and indent <= indent_stack[-1]:
                indent_stack.pop()
                current_depth -= 1
        if stripped.startswith(("if ", "for ", "while ", "with ", "try:", "except", "elif ")):
            indent_stack.append(indent)
            current_depth += 1
            max_depth = max(max_depth, current_depth)
    return max_depth


def extract_ast_features(code: str) -> Dict[str, Any]:
    features = {
        "num_functions": 0,
        "num_classes": 0,
        "num_imports": 0,
        "num_try_except": 0,
        "has_recursion": False,
    }
    try:
        tree = ast.parse(code)
        func_names = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                features["num_functions"] += 1
                func_names.add(node.name)
            elif isinstance(node, ast.ClassDef):
                features["num_classes"] += 1
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                features["num_imports"] += 1
            elif isinstance(node, ast.Try):
                features["num_try_except"] += 1

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                for child in ast.walk(node):
                    if isinstance(child, ast.Call):
                        if isinstance(child.func, ast.Name) and child.func.id == node.name:
                            features["has_recursion"] = True
                        elif isinstance(child.func, ast.Attribute) and child.func.attr == node.name:
                            features["has_recursion"] = True
    except SyntaxError:
        pass
    return features


def extract_universal_features(code: str, language: str) -> Dict[str, Any]:
    """Regex-based feature extraction for non-Python files."""
    func_pat = _FUNC_PATTERNS.get(language)
    class_pat = _CLASS_PATTERNS.get(language)
    branch_pat = _BRANCH_PATTERNS.get(language)

    num_functions = len(func_pat.findall(code)) if func_pat and func_pat.pattern else 0
    num_classes = len(class_pat.findall(code)) if class_pat and class_pat.pattern else 0
    branch_count = len(branch_pat.findall(code)) if branch_pat and branch_pat.pattern else 0
    avg_complexity = max(1.0, round(branch_count / max(num_functions, 1), 2))

    return {
        "num_functions": num_functions,
        "num_classes": num_classes,
        "num_imports": 0,
        "num_try_except": 0,
        "has_recursion": False,
        "avg_complexity": avg_complexity,
    }


def extract_features(analysis: Dict[str, Any], code_content: str, language: str = "python") -> Dict[str, Any]:
    if language == "python":
        lang_features = extract_ast_features(code_content)
    else:
        lang_features = extract_universal_features(code_content, language)

    loc = count_lines(code_content)
    nesting = count_nesting_depth(code_content)

    complexity_details = analysis.get("complexity_details", {})
    complexities = [v.get("complexity", 1) for v in complexity_details.values() if isinstance(v, dict)]
    avg_complexity = (sum(complexities) / len(complexities)) if complexities else lang_features.get("avg_complexity", 1.0)
    max_complexity = max(complexities) if complexities else avg_complexity

    mi = analysis.get("maintainability_index", 50.0)

    return {
        "lines_of_code": loc,
        "num_functions": lang_features["num_functions"],
        "num_classes": lang_features["num_classes"],
        "num_imports": lang_features.get("num_imports", 0),
        "cyclomatic_complexity": round(avg_complexity, 2),
        "max_complexity": round(max_complexity, 2),
        "maintainability_index": mi,
        "nesting_depth": nesting,
        "security_issues_count": analysis.get("security_issues_count", 0),
        "pylint_score": analysis.get("pylint_score", 0.0),
        "bandit_score": analysis.get("bandit_score", 10.0),
        "num_pylint_issues": len(analysis.get("pylint_issues", [])),
        "num_try_except": lang_features.get("num_try_except", 0),
        "has_recursion": int(lang_features.get("has_recursion", False)),
    }
