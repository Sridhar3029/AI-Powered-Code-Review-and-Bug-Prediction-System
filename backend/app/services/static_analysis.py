import subprocess
import json
import re
import sys
import os
from typing import Dict, Any
from app.services.ast_analyzer import analyze_ast
from app.services.issue_advisor import enrich_pylint_issues, enrich_security_issues

try:
    from radon.complexity import cc_visit
    from radon.metrics import mi_visit, h_visit
    from radon.raw import analyze
    RADON_AVAILABLE = True
except ImportError:
    RADON_AVAILABLE = False


def run_pylint(file_path: str) -> Dict[str, Any]:
    try:
        result = subprocess.run(
            [
                sys.executable, "-m", "pylint", file_path,
                "--output-format=json",
                "--score=yes",
                "--disable=import-error,no-name-in-module,missing-module-docstring,"
                "missing-class-docstring,missing-function-docstring",
            ],
            capture_output=True,
            text=True,
            timeout=90,
        )
        issues = []
        score = 0.0

        # Extract JSON array robustly (pylint may mix score line into stdout)
        combined_out = result.stdout or ""
        json_match = re.search(r"\[.*\]", combined_out, re.DOTALL)
        if json_match:
            try:
                raw = json.loads(json_match.group())
                for item in raw:
                    issues.append({
                        "type": item.get("type", ""),
                        "message": item.get("message", ""),
                        "line": item.get("line", 0),
                        "symbol": item.get("symbol", ""),
                        "category": item.get("category", ""),
                    })
            except json.JSONDecodeError:
                pass

        # Score may appear in stdout or stderr
        for text in [result.stdout, result.stderr]:
            for line in (text or "").split("\n"):
                if "Your code has been rated at" in line:
                    try:
                        score_str = line.split("rated at")[1].strip().split("/")[0].strip()
                        score = float(score_str)
                        break
                    except Exception:
                        pass
            if score > 0.0:
                break

        # If no score found but we got issues, estimate from issue count
        if score == 0.0 and not issues:
            score = 10.0
        elif score == 0.0 and issues:
            deductions = len([i for i in issues if i.get("type") in ("error", "warning")]) * 0.3
            score = max(0.0, 10.0 - deductions)

        score = max(0.0, min(10.0, score))
        return {"pylint_score": round(score, 2), "pylint_issues": enrich_pylint_issues(issues)}
    except Exception as e:
        return {"pylint_score": 5.0, "pylint_issues": [{"message": str(e), "type": "error"}]}


def run_bandit(file_path: str) -> Dict[str, Any]:
    try:
        result = subprocess.run(
            [sys.executable, "-m", "bandit", "-f", "json", "-q", file_path],
            capture_output=True,
            text=True,
            timeout=90,
        )
        issues = []
        score = 10.0

        output = result.stdout.strip() or result.stderr.strip()
        if output:
            try:
                data = json.loads(output)
                for issue in data.get("results", []):
                    issues.append({
                        "test_id": issue.get("test_id", ""),
                        "test_name": issue.get("test_name", ""),
                        "issue_text": issue.get("issue_text", ""),
                        "severity": issue.get("issue_severity", ""),
                        "confidence": issue.get("issue_confidence", ""),
                        "line": issue.get("line_number", 0),
                    })
                severity_weights = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
                total_weight = sum(
                    severity_weights.get(i["severity"].upper(), 1) for i in issues
                )
                score = max(0.0, 10.0 - total_weight * 0.5)
            except json.JSONDecodeError:
                pass

        enriched = enrich_security_issues(issues)
        return {
            "bandit_score": round(score, 2),
            "security_issues": enriched,
            "security_issues_count": len(enriched),
        }
    except FileNotFoundError:
        return {"bandit_score": 5.0, "security_issues": [], "security_issues_count": 0}
    except Exception as e:
        return {
            "bandit_score": 0.0,
            "security_issues": [{"issue_text": str(e), "severity": "ERROR"}],
            "security_issues_count": 1,
        }


def run_radon(code_content: str) -> Dict[str, Any]:
    if not RADON_AVAILABLE:
        return {
            "complexity_details": {},
            "halstead_metrics": {},
            "maintainability_index": 50.0,
            "avg_complexity": 1.0,
        }
    try:
        complexity_blocks = cc_visit(code_content)
        complexity_details = {}
        total_complexity = 0
        for block in complexity_blocks:
            complexity_details[block.name] = {
                "complexity": block.complexity,
                "rank": block.rank,
                "type": type(block).__name__,
                "line": block.lineno,
            }
            total_complexity += block.complexity

        avg_complexity = (
            total_complexity / len(complexity_blocks) if complexity_blocks else 1.0
        )

        mi_score = mi_visit(code_content, multi=True)
        mi_value = float(mi_score) if isinstance(mi_score, (int, float)) else 50.0

        try:
            h = h_visit(code_content)
            halstead = {
                "h1": h.h1,
                "h2": h.h2,
                "N1": h.N1,
                "N2": h.N2,
                "vocabulary": h.vocabulary,
                "length": h.length,
                "volume": round(h.volume, 2),
                "difficulty": round(h.difficulty, 2),
                "effort": round(h.effort, 2),
            }
        except Exception:
            halstead = {}

        return {
            "complexity_details": complexity_details,
            "halstead_metrics": halstead,
            "maintainability_index": round(mi_value, 2),
            "avg_complexity": round(avg_complexity, 2),
        }
    except Exception as e:
        return {
            "complexity_details": {},
            "halstead_metrics": {},
            "maintainability_index": 50.0,
            "avg_complexity": 1.0,
        }


def run_static_analysis(file_path: str, code_content: str) -> Dict[str, Any]:
    pylint_result = run_pylint(file_path)
    bandit_result = run_bandit(file_path)
    radon_result = run_radon(code_content)
    ast_bugs = analyze_ast(code_content)

    return {
        "pylint_score": pylint_result["pylint_score"],
        "pylint_issues": pylint_result["pylint_issues"],
        "bandit_score": bandit_result["bandit_score"],
        "security_issues": bandit_result["security_issues"],
        "security_issues_count": bandit_result["security_issues_count"],
        "complexity_details": radon_result["complexity_details"],
        "halstead_metrics": radon_result["halstead_metrics"],
        "maintainability_index": radon_result["maintainability_index"],
        "avg_complexity": radon_result["avg_complexity"],
        "ast_bugs": ast_bugs,
    }
