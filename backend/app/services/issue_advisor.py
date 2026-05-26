"""
Maps Bandit test_ids and Pylint symbols to human-readable reasons and fix suggestions.
These are expert-written explanations that turn raw tool output into actionable advice.
"""
from typing import Dict, Any, List

# ── Bandit B-code → reason + fix ─────────────────────────────────────────────
BANDIT_ADVICE: Dict[str, Dict[str, str]] = {
    "B101": {
        "reason": "assert statements are stripped when Python runs in optimized mode (`python -O`). "
                  "Using assert for input validation or security checks is unreliable in production.",
        "fix": "Replace assert with explicit if/raise:\n  if not condition: raise ValueError('message')",
    },
    "B102": {
        "reason": "os.execl* functions replace the current process with a new one and are vulnerable "
                  "to command injection if arguments include user-controlled data.",
        "fix": "Validate and sanitize all inputs before passing to exec functions. "
               "Consider using subprocess with an explicit argument list instead.",
    },
    "B103": {
        "reason": "Overly permissive file permissions (e.g., 0o777) allow any system user to "
                  "read, write, or execute the file, enabling privilege escalation attacks.",
        "fix": "Use restrictive permissions: 0o600 for private files, 0o644 for public-read files.",
    },
    "B104": {
        "reason": "Binding to 0.0.0.0 makes the service accessible on ALL network interfaces, "
                  "including public-facing ones. This may expose internal services unintentionally.",
        "fix": "Bind to '127.0.0.1' for local-only services. Use a reverse proxy (nginx) "
               "to expose only intended endpoints publicly.",
    },
    "B105": {
        "reason": "A hardcoded password in source code is visible to anyone who reads the file "
                  "or the version control history. Credentials must never be in source code.",
        "fix": "Store passwords in environment variables: `os.getenv('DB_PASSWORD')`\n"
               "Use python-dotenv for local development with a .gitignored .env file.",
    },
    "B106": {
        "reason": "A hardcoded password is being passed as a function argument, embedding a "
                  "credential directly into the source code.",
        "fix": "Pass the password from an environment variable or a secure vault:\n"
               "  password=os.getenv('SERVICE_PASSWORD')",
    },
    "B107": {
        "reason": "An empty string is being used as a password. This provides zero security "
                  "and effectively disables authentication.",
        "fix": "Use a strong, randomly generated password stored in an environment variable.",
    },
    "B108": {
        "reason": "Using predictable temporary file paths (e.g., /tmp/myapp.tmp) is vulnerable "
                  "to symlink attacks where an attacker pre-creates the path to hijack writes.",
        "fix": "Use the `tempfile` module which creates secure, unpredictable temp files:\n"
               "  with tempfile.NamedTemporaryFile(delete=False) as f: ...",
    },
    "B110": {
        "reason": "A try/except/pass block silently swallows exceptions, hiding errors. "
                  "The program continues in an unknown state without any diagnostic information.",
        "fix": "Log the exception at minimum:\n"
               "  import logging\n  except Exception as e: logging.exception('Error: %s', e)",
    },
    "B201": {
        "reason": "Flask is running in debug mode, which enables an interactive debugger accessible "
                  "via the browser. This allows arbitrary code execution on the server.",
        "fix": "Never run Flask with debug=True in production:\n"
               "  app.run(debug=False)  # or use FLASK_DEBUG=0 in environment",
    },
    "B301": {
        "reason": "pickle.load() deserializes arbitrary Python objects. Any attacker who controls "
                  "the pickled data can execute arbitrary code during deserialization (CWE-502).",
        "fix": "Use JSON for data exchange. If pickle is required, only load data that has been "
               "verified with an HMAC signature to prove it hasn't been tampered with.",
    },
    "B302": {
        "reason": "marshal.loads() is unsafe for untrusted data — it can cause crashes and "
                  "may be exploitable for code execution.",
        "fix": "Use JSON or a dedicated serialization library with strict schema validation.",
    },
    "B303": {
        "reason": "MD5 is cryptographically broken. Collisions (two different inputs with the same hash) "
                  "can be generated in seconds, making it useless for security purposes.",
        "fix": "Use SHA-256: `hashlib.sha256(data).hexdigest()`\n"
               "For passwords, use bcrypt or argon2 (never a generic hash function).",
    },
    "B304": {
        "reason": "DES/3DES encryption uses short key sizes (56-bit/112-bit) that are vulnerable "
                  "to brute-force attacks. DES was broken in 1997.",
        "fix": "Use AES-256 with a secure mode (GCM for authenticated encryption):\n"
               "  from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes",
    },
    "B305": {
        "reason": "ECB (Electronic Codebook) cipher mode encrypts each block independently, "
                  "revealing patterns in the plaintext. Identical plaintext blocks produce "
                  "identical ciphertext blocks, breaking confidentiality.",
        "fix": "Use AES-GCM (authenticated encryption) or at minimum AES-CBC with a random IV.",
    },
    "B306": {
        "reason": "mktemp() is vulnerable to race conditions (TOCTOU). An attacker can create "
                  "a file at the returned path between the call and when you actually use it.",
        "fix": "Use tempfile.mkstemp() or tempfile.NamedTemporaryFile() instead.",
    },
    "B307": {
        "reason": "eval() executes arbitrary Python code from a string, enabling Remote Code "
                  "Execution if any user-controlled data reaches it.",
        "fix": "Use ast.literal_eval() for safely evaluating literals. "
               "Redesign to avoid dynamic code evaluation entirely.",
    },
    "B311": {
        "reason": "random.random() and related functions use a pseudo-random number generator "
                  "that is predictable and NOT cryptographically secure. An attacker can predict "
                  "or reproduce the output.",
        "fix": "For security-sensitive values (tokens, passwords, session IDs), use:\n"
               "  import secrets\n  token = secrets.token_hex(32)",
    },
    "B312": {
        "reason": "telnetlib transmits all data including credentials in plain text. "
                  "Anyone on the network can read the communication.",
        "fix": "Use SSH via paramiko library for secure remote communication.",
    },
    "B314": {
        "reason": "Using xml.etree.ElementTree.parse() on untrusted XML is vulnerable to "
                  "XML External Entity (XXE) attacks, which can read local files or trigger SSRF.",
        "fix": "Use defusedxml library:\n  import defusedxml.ElementTree as ET\n  tree = ET.parse(file)",
    },
    "B322": {
        "reason": "In Python 2, input() evaluates the input as Python code (like eval()). "
                  "This is a code execution vulnerability.",
        "fix": "Use raw_input() in Python 2, or migrate to Python 3 where input() is safe.",
    },
    "B324": {
        "reason": "SHA-1 has been cryptographically broken since 2017 (SHAttered attack). "
                  "It is no longer suitable for digital signatures or integrity verification.",
        "fix": "Use SHA-256: `hashlib.sha256(data).hexdigest()` for data integrity.",
    },
    "B404": {
        "reason": "Importing the subprocess module is flagged because it is commonly used to "
                  "execute shell commands which can be dangerous if inputs are not sanitized.",
        "fix": "Ensure you never pass user-controlled data to subprocess. "
               "Always use a list for the command, never shell=True with user input.",
    },
    "B501": {
        "reason": "SSL certificate verification is disabled. This makes the connection vulnerable "
                  "to man-in-the-middle (MITM) attacks where attackers intercept your traffic.",
        "fix": "Enable certificate verification:\n"
               "  requests.get(url, verify=True)  # True is the default\n"
               "Never set verify=False in production.",
    },
    "B502": {
        "reason": "SSL with no certificate verification is being used. MITM attacks can intercept "
                  "all communication.",
        "fix": "Always verify SSL certificates. Load a proper CA bundle if using custom certificates.",
    },
    "B601": {
        "reason": "Using paramiko exec_command with shell=True or with unsanitized user input "
                  "can lead to remote command injection.",
        "fix": "Sanitize all inputs before passing to exec_command. "
               "Avoid constructing commands from user-supplied strings.",
    },
    "B602": {
        "reason": "subprocess.Popen with shell=True routes the command through the shell, "
                  "making it vulnerable to injection if any part is user-controlled.",
        "fix": "Use a list of arguments instead:\n"
               "  subprocess.Popen(['cmd', 'arg1'], shell=False)",
    },
    "B603": {
        "reason": "subprocess.run without shell=True is generally safer, but ensure argument "
                  "lists do not include unsanitized user input.",
        "fix": "Validate all user input before using in subprocess calls. "
               "Prefer allowlisting valid values.",
    },
    "B604": {
        "reason": "A function call with shell=True executes the command via the OS shell, "
                  "making it vulnerable to shell injection attacks.",
        "fix": "Remove shell=True and use a list-based command:\n"
               "  subprocess.run(['program', 'arg'], shell=False, check=True)",
    },
    "B605": {
        "reason": "os.system() passes the command to the shell making it vulnerable to "
                  "injection. It also doesn't capture output and uses shell globbing.",
        "fix": "Use subprocess.run([...], capture_output=True, check=True) instead.",
    },
    "B608": {
        "reason": "SQL query is being constructed using string operations. If any variable "
                  "contains user input, this enables SQL injection attacks (CWE-89), "
                  "which can leak or destroy your entire database.",
        "fix": "Use parameterized queries:\n"
               "  cursor.execute('SELECT * FROM t WHERE id = %s', (user_id,))\n"
               "  # SQLAlchemy ORM handles this automatically",
    },
    "B703": {
        "reason": "Django mark_safe() marks a string as safe HTML, bypassing XSS protection. "
                  "Using it with any user-controlled data enables Cross-Site Scripting.",
        "fix": "Never use mark_safe() with user input. "
               "Use Django's template system which auto-escapes by default.",
    },
}

# ── Pylint symbol → reason + fix ─────────────────────────────────────────────
PYLINT_ADVICE: Dict[str, Dict[str, str]] = {
    "undefined-variable": {
        "reason": "A variable is used before it is defined. This will raise a `NameError` at runtime "
                  "when this line executes.",
        "fix": "Define the variable before using it. Check for typos in the variable name.",
    },
    "undefined-loop-variable": {
        "reason": "A loop variable is used outside the loop where it was defined. "
                  "If the loop never executes (empty iterable), this raises NameError.",
        "fix": "Initialize the variable before the loop: `result = None` "
               "and check if it's None after the loop.",
    },
    "used-before-assignment": {
        "reason": "A variable is referenced before it is assigned in all code paths. "
                  "Depending on branching, this can raise `UnboundLocalError` at runtime.",
        "fix": "Initialize the variable with a default value at the start of the function "
               "before any conditional branches.",
    },
    "no-member": {
        "reason": "Calling a method or accessing an attribute that doesn't exist on the object. "
                  "This will raise `AttributeError` at runtime.",
        "fix": "Check the correct attribute/method name in the object's documentation. "
               "Use `dir(obj)` or `help(obj)` to inspect available members.",
    },
    "not-callable": {
        "reason": "Trying to call something that is not a function (e.g., calling an integer or None). "
                  "This will raise `TypeError` at runtime.",
        "fix": "Verify the variable holds a callable. Check if you accidentally "
               "overwrote a function name with a value.",
    },
    "too-many-branches": {
        "reason": "The function has too many if/elif/else branches, making it hard to understand "
                  "and test. High branch count correlates strongly with bug probability.",
        "fix": "Refactor by extracting sub-conditions into separate well-named functions, "
               "or use a dictionary for dispatch: `handlers = {'a': func_a, 'b': func_b}`",
    },
    "too-many-statements": {
        "reason": "The function has too many statements, violating the Single Responsibility Principle. "
                  "Large functions are harder to test, debug, and modify safely.",
        "fix": "Break the function into smaller, focused functions each doing one thing. "
               "Aim for functions under 20-30 lines.",
    },
    "too-many-arguments": {
        "reason": "Functions with too many parameters are difficult to call correctly, "
                  "test comprehensively, and maintain. This often indicates a design problem.",
        "fix": "Group related parameters into a dataclass or named tuple:\n"
               "  from dataclasses import dataclass\n"
               "  @dataclass\n  class Config: param1: str; param2: int",
    },
    "too-many-locals": {
        "reason": "Having too many local variables in a function makes it hard to track "
                  "program state and indicates the function is doing too much.",
        "fix": "Extract logical sub-tasks into separate functions that each handle "
               "a focused part of the computation.",
    },
    "too-many-return-statements": {
        "reason": "Multiple return statements make it hard to follow all exit paths "
                  "and ensure consistent behavior (e.g., cleanup, logging).",
        "fix": "Consolidate returns where possible. For complex cases, use a single "
               "result variable and one return at the end.",
    },
    "duplicate-code": {
        "reason": "Duplicated code violates the DRY (Don't Repeat Yourself) principle. "
                  "When a bug is found in duplicated code, it must be fixed in every copy — "
                  "and developers often miss some copies.",
        "fix": "Extract the repeated code into a shared function and call it from both places.",
    },
    "broad-except": {
        "reason": "Catching `Exception` or a very broad exception type hides bugs. "
                  "You may accidentally catch errors you didn't intend to, masking real problems.",
        "fix": "Catch the most specific exception type possible:\n"
               "  except (ValueError, KeyError) as e: ...",
    },
    "bare-except": {
        "reason": "Bare `except:` catches everything including SystemExit and KeyboardInterrupt, "
                  "making it impossible to terminate the program normally and hiding all errors.",
        "fix": "Always specify the exception type: `except ValueError as e:`",
    },
    "pointless-statement": {
        "reason": "A statement that has no effect — it computes a value but doesn't assign it, "
                  "return it, or use it in any way. This is always a bug.",
        "fix": "Either assign the value to a variable, pass it to a function, "
               "or remove the statement if it's unnecessary.",
    },
    "unnecessary-pass": {
        "reason": "A `pass` statement where the class/function already has other code is redundant. "
                  "It adds noise without purpose.",
        "fix": "Remove the `pass` statement.",
    },
    "unreachable": {
        "reason": "Code after a `return`, `raise`, `break`, or `continue` statement "
                  "will never execute. This is a logic error.",
        "fix": "Remove the unreachable code, or move the `return`/`raise` "
               "to after the code that should run.",
    },
    "invalid-name": {
        "reason": "Variable/function name doesn't follow Python naming conventions (PEP 8). "
                  "Inconsistent naming makes code harder to read and maintain.",
        "fix": "Use snake_case for variables and functions, PascalCase for classes:\n"
               "  user_name = ...  # not UserName or userName",
    },
    "line-too-long": {
        "reason": "Lines over 100 characters are hard to read, especially with multiple "
                  "files open side-by-side, and require horizontal scrolling.",
        "fix": "Break long lines using Python's implicit line continuation inside "
               "parentheses, or use backslash continuation.",
    },
    "trailing-whitespace": {
        "reason": "Trailing whitespace creates noise in diffs and is a common source "
                  "of merge conflicts.",
        "fix": "Configure your editor to trim trailing whitespace on save.",
    },
    "unused-import": {
        "reason": "An imported module/name is never used in the file. "
                  "This increases startup time and makes it unclear what the file depends on.",
        "fix": "Remove the unused import statement.",
    },
    "unused-variable": {
        "reason": "A variable is assigned but never read. This wastes memory and "
                  "often indicates a bug (forgot to use the result of an operation).",
        "fix": "Either use the variable or prefix it with `_` to signal it's intentionally unused.",
    },
    "redefined-outer-name": {
        "reason": "A local variable has the same name as an outer scope variable, "
                  "shadowing it. This can cause subtle bugs where you think you're "
                  "using the outer value but are actually using the local one.",
        "fix": "Rename either the local or outer variable to avoid the shadow.",
    },
    "global-statement": {
        "reason": "Using `global` makes functions dependent on hidden external state, "
                  "making them hard to test and causing concurrency bugs.",
        "fix": "Pass the value as a parameter and return the updated value.",
    },
    "attribute-defined-outside-init": {
        "reason": "Instance attributes should be defined in `__init__`. Defining them elsewhere "
                  "means the attribute may not exist when accessed, causing AttributeError.",
        "fix": "Move all instance attribute definitions to `__init__` with default values.",
    },
    "missing-timeout": {
        "reason": "Making an HTTP/network request without a timeout can hang indefinitely "
                  "if the remote server stops responding, freezing your application.",
        "fix": "Always specify a timeout:\n"
               "  requests.get(url, timeout=30)  # 30 seconds",
    },
    "consider-using-with": {
        "reason": "Resources like files and database connections must be closed even if an "
                  "exception occurs. Not using `with` risks resource leaks.",
        "fix": "Use context managers:\n"
               "  with open('file.txt') as f:\n"
               "      data = f.read()  # file is always closed",
    },
    "unspecified-encoding": {
        "reason": "Opening a file without specifying encoding uses the platform default, "
                  "which varies between Windows, Linux, and macOS, causing encoding errors.",
        "fix": "Always specify encoding explicitly:\n  open('file.txt', encoding='utf-8')",
    },
}


def enrich_pylint_issues(issues: list) -> list:
    enriched = []
    for issue in issues:
        symbol = issue.get("symbol", "")
        advice = PYLINT_ADVICE.get(symbol, {})
        enriched.append({
            **issue,
            "reason": advice.get("reason", ""),
            "fix": advice.get("fix", "Review and fix the reported issue."),
        })
    return enriched


def enrich_security_issues(issues: list) -> list:
    enriched = []
    for issue in issues:
        test_id = issue.get("test_id", "")
        advice = BANDIT_ADVICE.get(test_id, {})
        enriched.append({
            **issue,
            "reason": advice.get(
                "reason",
                issue.get("issue_text", "Security vulnerability detected by Bandit."),
            ),
            "fix": advice.get(
                "fix",
                "Review the flagged code and follow secure coding best practices.",
            ),
        })
    return enriched


def generate_targeted_suggestions(
    ast_bugs: List[Dict[str, Any]],
    security_issues: List[Dict[str, Any]],
    pylint_issues: List[Dict[str, Any]],
    code: str,
) -> List[str]:
    suggestions = []
    seen_titles = set()

    # Priority 1: High-severity AST bugs
    for bug in sorted(ast_bugs, key=lambda x: {"High": 0, "Medium": 1, "Low": 2}.get(x["severity"], 1)):
        title = bug["title"]
        if title not in seen_titles and len(suggestions) < 3:
            seen_titles.add(title)
            suggestions.append(
                f"[Line {bug['line']}] Fix \"{title}\": {bug['fix']}"
            )

    # Priority 2: High/Medium security issues
    for issue in security_issues:
        if issue.get("severity", "").upper() in ("HIGH", "MEDIUM") and len(suggestions) < 5:
            fix = issue.get("fix", "")
            name = issue.get("test_name", issue.get("issue_text", "Security issue"))
            if fix and name not in seen_titles:
                seen_titles.add(name)
                suggestions.append(
                    f"[Line {issue.get('line', '?')}] Security — {name}: {fix.splitlines()[0]}"
                )

    # Priority 3: Structural pylint issues
    structural_symbols = {
        "too-many-branches", "too-many-statements", "too-many-arguments",
        "broad-except", "attribute-defined-outside-init", "missing-timeout",
    }
    for issue in pylint_issues:
        sym = issue.get("symbol", "")
        if sym in structural_symbols and sym not in seen_titles and len(suggestions) < 6:
            advice = PYLINT_ADVICE.get(sym, {})
            if advice.get("fix"):
                seen_titles.add(sym)
                suggestions.append(
                    f"[Line {issue.get('line', '?')}] {advice['fix'].splitlines()[0]}"
                )

    # Fill remaining slots with generic good-practice suggestions if needed
    _generic = [
        "Add type hints to all function signatures for better IDE support and documentation.",
        "Add docstrings to public functions and classes (Google or NumPy style).",
        "Write unit tests for each function using pytest to catch regressions early.",
        "Use logging instead of print() statements for production-quality output control.",
        "Run `pip install bandit pylint` in CI/CD to catch security and quality issues automatically.",
    ]
    for g in _generic:
        if len(suggestions) >= 6:
            break
        suggestions.append(g)

    return suggestions[:6]
