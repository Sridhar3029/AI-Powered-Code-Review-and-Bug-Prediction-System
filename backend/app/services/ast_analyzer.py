"""
AST-based bug and vulnerability detector.
Uses Python's built-in `ast` module — no external models or training required.
Each finding includes: title, reason (why it is a problem), fix (how to resolve it).
"""
import ast
import re
from typing import List, Dict, Any


def analyze_ast(code: str) -> List[Dict[str, Any]]:
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [{
            "type": "bug", "line": e.lineno or 0,
            "title": "Syntax Error",
            "reason": f"Python cannot parse this file: {e.msg}. The code will not run at all.",
            "fix": "Fix the syntax error shown above. Common causes: missing colon after def/if/for, "
                   "mismatched parentheses/brackets, incorrect indentation.",
            "severity": "High",
        }]

    visitor = _BugVisitor(code)
    visitor.visit(tree)
    return visitor.bugs


class _BugVisitor(ast.NodeVisitor):
    def __init__(self, code: str):
        self.bugs: List[Dict[str, Any]] = []
        self._code = code
        self._lines = code.splitlines()
        self._defined_names: set = set()

    def _add(self, line: int, title: str, reason: str, fix: str,
             severity: str = "Medium", btype: str = "bug"):
        self.bugs.append({
            "type": btype,
            "line": line,
            "title": title,
            "reason": reason,
            "fix": fix,
            "severity": severity,
        })

    # ── Mutable default arguments ────────────────────────────────────────────
    def visit_FunctionDef(self, node: ast.FunctionDef):
        all_defaults = node.args.defaults + [d for d in node.args.kw_defaults if d]
        for default in all_defaults:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                kind = type(default).__name__.lower()
                self._add(node.lineno,
                    "Mutable Default Argument",
                    f"Function `{node.name}` uses a mutable `{kind}` as a default argument. "
                    "This object is created once at function definition and shared across ALL calls. "
                    "Mutating it in one call will affect all subsequent calls, causing subtle data bugs.",
                    f"Replace with `None` and initialize inside the body:\n"
                    f"  def {node.name}(arg=None):\n"
                    f"      if arg is None: arg = {kind}()",
                    "High")
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    # ── Exception handling issues ─────────────────────────────────────────────
    def visit_ExceptHandler(self, node: ast.ExceptHandler):
        if node.type is None:
            self._add(node.lineno,
                "Bare `except:` Clause",
                "Catching all exceptions with bare `except:` intercepts system signals like "
                "KeyboardInterrupt, SystemExit and MemoryError. This prevents the user from "
                "stopping the program and hides serious runtime errors silently.",
                "Specify the exact exception(s) to catch:\n"
                "  except ValueError:\n"
                "  except (TypeError, KeyError) as e:\n"
                "Only use `except Exception as e:` if you truly need a catch-all.",
                "High")
        elif (len(node.body) == 1 and isinstance(node.body[0], ast.Pass)):
            exc_name = ast.unparse(node.type) if node.type else "Exception"
            self._add(node.lineno,
                "Exception Silently Swallowed",
                f"This handler catches `{exc_name}` but does nothing (`pass`). "
                "The error disappears silently — this is one of the hardest bugs to diagnose "
                "because the program continues in an invalid state without any warning.",
                "At minimum, log the exception so it can be investigated:\n"
                "  import logging\n"
                "  except Exception as e:\n"
                "      logging.exception('Unexpected error: %s', e)",
                "High")
        self.generic_visit(node)

    # ── Dangerous built-in calls ──────────────────────────────────────────────
    def visit_Call(self, node: ast.Call):
        func = node.func

        # eval()
        if isinstance(func, ast.Name) and func.id == "eval":
            self._add(node.lineno,
                "Use of `eval()` — Remote Code Execution Risk",
                "`eval()` executes any Python expression from a string at runtime. "
                "If any part of the input comes from user input, network data, or files, "
                "an attacker can execute arbitrary code on your server (RCE vulnerability).",
                "Use `ast.literal_eval()` to safely parse literals (strings, numbers, lists, dicts).\n"
                "If you need to evaluate math expressions, use a dedicated safe-eval library.\n"
                "Never pass user-controlled data to `eval()`.",
                "High", "security")

        # exec()
        elif isinstance(func, ast.Name) and func.id == "exec":
            self._add(node.lineno,
                "Use of `exec()` — Arbitrary Code Execution Risk",
                "`exec()` compiles and executes arbitrary Python code strings at runtime. "
                "This is a critical vulnerability: if an attacker can influence the input, "
                "they gain full control of the running process.",
                "Redesign the logic to avoid dynamic code execution entirely. "
                "If building a plugin system, use importlib with strict validation instead.",
                "High", "security")

        # os.system()
        elif (isinstance(func, ast.Attribute) and func.attr == "system"
              and isinstance(func.value, ast.Name) and func.value.id == "os"):
            self._add(node.lineno,
                "Use of `os.system()` — Shell Injection Risk",
                "`os.system()` passes the command string directly to the OS shell. "
                "If any part of the command is user-controlled, an attacker can inject "
                "shell metacharacters (`;`, `|`, `&&`) to execute arbitrary commands.",
                "Use `subprocess.run([cmd, arg1, arg2], check=True)` with a list — "
                "this bypasses the shell entirely and is immune to injection.\n"
                "Never build shell commands by string concatenation with user input.",
                "High", "security")

        # subprocess with shell=True
        elif (isinstance(func, ast.Attribute)
              and func.attr in ("run", "call", "Popen", "check_output", "check_call")):
            for kw in node.keywords:
                if (kw.arg == "shell"
                        and isinstance(kw.value, ast.Constant)
                        and kw.value.value is True):
                    self._add(node.lineno,
                        "subprocess `shell=True` — Command Injection Risk",
                        "Using `shell=True` routes the command through the OS shell interpreter. "
                        "Attackers can inject shell metacharacters to run arbitrary commands. "
                        "This has led to many real-world RCE vulnerabilities.",
                        "Remove `shell=True` and pass arguments as a list:\n"
                        "  subprocess.run(['cmd', 'arg1', 'arg2'], check=True)\n"
                        "Only use `shell=True` with fully hardcoded, non-user-influenced strings.",
                        "High", "security")

        # pickle.load / pickle.loads
        elif (isinstance(func, ast.Attribute)
              and func.attr in ("load", "loads")
              and isinstance(func.value, ast.Name)
              and func.value.id == "pickle"):
            self._add(node.lineno,
                "Unsafe Deserialization via `pickle`",
                "`pickle.load()` can execute arbitrary Python code during deserialization. "
                "Any attacker who can influence the pickled data can achieve RCE. "
                "This is a known critical vulnerability class (CWE-502).",
                "Use JSON or MessagePack for untrusted data. If pickle is unavoidable, "
                "only deserialize data signed with HMAC to prove its integrity:\n"
                "  import hmac, hashlib\n"
                "  # verify HMAC before unpickling",
                "High", "security")

        # hashlib weak algorithms
        elif (isinstance(func, ast.Attribute) and func.attr == "new"
              and isinstance(func.value, ast.Name) and func.value.id == "hashlib"):
            for arg in node.args:
                if isinstance(arg, ast.Constant) and str(arg.value).lower() in ("md5", "sha1"):
                    self._add(node.lineno,
                        f"Weak Hash Algorithm: {str(arg.value).upper()}",
                        f"{str(arg.value).upper()} is cryptographically broken. "
                        "MD5 collisions can be generated in seconds on a laptop. "
                        "SHA-1 was officially deprecated by NIST. Both are unsuitable "
                        "for password hashing, digital signatures, or data integrity checks.",
                        "Use SHA-256 or SHA-3 for data integrity: `hashlib.sha256(data).hexdigest()`\n"
                        "For password hashing, use bcrypt or argon2:\n"
                        "  from argon2 import PasswordHasher\n"
                        "  ph = PasswordHasher()\n"
                        "  hash = ph.hash(password)",
                        "Medium", "security")

        # input() in Python (can be dangerous in certain contexts)
        elif isinstance(func, ast.Name) and func.id == "__import__":
            self._add(node.lineno,
                "Dynamic Import via `__import__()`",
                "Using `__import__()` directly is an advanced and error-prone way to import modules. "
                "It bypasses Python's standard import machinery and can be a security risk "
                "if the module name comes from user input.",
                "Use `importlib.import_module(name)` with strict validation of the module name, "
                "or restructure the code to use static imports.",
                "Medium", "security")

        self.generic_visit(node)

    # ── None comparison style bug ─────────────────────────────────────────────
    def visit_Compare(self, node: ast.Compare):
        for op, comp in zip(node.ops, node.comparators):
            if isinstance(comp, ast.Constant) and comp.value is None:
                if isinstance(op, ast.Eq):
                    self._add(node.lineno,
                        "Use `is None` Instead of `== None`",
                        "Using `== None` calls the `__eq__` method which can be overridden "
                        "by custom classes to return unexpected values. `None` is a singleton "
                        "and should always be compared with identity, not equality.",
                        "Replace `== None` with `is None`:\n"
                        "  if value is None:  # correct",
                        "Low")
                elif isinstance(op, ast.NotEq):
                    self._add(node.lineno,
                        "Use `is not None` Instead of `!= None`",
                        "Same issue as `== None`: the `__eq__` method may be overridden, "
                        "making `!= None` unreliable. Use identity comparison instead.",
                        "Replace `!= None` with `is not None`:\n"
                        "  if value is not None:  # correct",
                        "Low")
        self.generic_visit(node)

    # ── Hardcoded secrets ─────────────────────────────────────────────────────
    def visit_Assign(self, node: ast.Assign):
        _SECRET_KW = {
            "password", "passwd", "secret", "api_key", "apikey", "token",
            "auth_token", "access_token", "private_key", "db_password",
            "database_password", "client_secret", "aws_secret",
        }
        for target in node.targets:
            if isinstance(target, ast.Name):
                name_lower = target.id.lower()
                if any(kw in name_lower for kw in _SECRET_KW):
                    if (isinstance(node.value, ast.Constant)
                            and isinstance(node.value.value, str)
                            and len(node.value.value) > 3):
                        self._add(node.lineno,
                            f"Hardcoded Secret: `{target.id}`",
                            f"The variable `{target.id}` contains a hardcoded string that looks like "
                            "a credential or secret. Secrets in source code are exposed in version "
                            "control history, logs, and to anyone who can read the file. "
                            "This violates the 12-Factor App methodology.",
                            f"Move to an environment variable:\n"
                            f"  import os\n"
                            f"  {target.id} = os.getenv('{target.id.upper()}')\n"
                            "For local dev, use python-dotenv with a `.env` file (add `.env` to .gitignore).",
                            "High", "security")
        self.generic_visit(node)

    # ── Wildcard imports ──────────────────────────────────────────────────────
    def visit_ImportFrom(self, node: ast.ImportFrom):
        for alias in node.names:
            if alias.name == "*":
                self._add(node.lineno,
                    f"Wildcard Import: `from {node.module} import *`",
                    "Wildcard imports inject all public names from the module into the current "
                    "namespace. This pollutes the namespace, makes it impossible to know where "
                    "a name comes from, and can silently shadow existing names causing hard-to-find bugs.",
                    f"Import only what you need:\n"
                    f"  from {node.module} import SpecificClass, specific_function\n"
                    "This makes dependencies explicit and prevents namespace pollution.",
                    "Medium")
        self.generic_visit(node)

    # ── Global variable abuse ─────────────────────────────────────────────────
    def visit_Global(self, node: ast.Global):
        names = ", ".join(node.names)
        self._add(node.lineno,
            f"Global Variable: `{names}`",
            f"Declaring `global {names}` makes this function depend on and modify external "
            "module-level state. Functions that use global state are harder to test, "
            "debug and reuse because their behavior depends on hidden external context. "
            "It also creates race conditions in concurrent code.",
            "Pass the data as function parameters and return updated values:\n"
            "  def process(data):  # receives data explicitly\n"
            "      return modified_data  # returns result explicitly\n"
            "For shared mutable state, use a class to encapsulate it.",
            "Medium")
        self.generic_visit(node)

    # ── Infinite loop without break ───────────────────────────────────────────
    def visit_While(self, node: ast.While):
        if isinstance(node.test, ast.Constant) and node.test.value is True:
            has_break = any(isinstance(n, ast.Break) for n in ast.walk(node))
            if not has_break:
                self._add(node.lineno,
                    "Infinite Loop — No `break` Statement",
                    "`while True:` without a `break` statement creates an infinite loop. "
                    "The program will run forever, consuming 100% CPU and eventually "
                    "causing a hang or out-of-memory crash.",
                    "Add a `break` condition inside the loop, or use a condition in the while header:\n"
                    "  while condition_is_true:\n"
                    "      ...\n"
                    "      if done: break",
                    "High")
        self.generic_visit(node)

    # ── Unreachable code ──────────────────────────────────────────────────────
    def visit_FunctionDef_body(self, stmts):
        for i, stmt in enumerate(stmts[:-1]):
            if isinstance(stmt, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                next_stmt = stmts[i + 1]
                if not isinstance(next_stmt, (ast.Return, ast.Raise, ast.Pass)):
                    self._add(getattr(next_stmt, "lineno", 0),
                        "Unreachable Code After Return/Raise",
                        f"Code after a `{type(stmt).__name__.lower()}` statement will never execute. "
                        "This is either a logic error (the return is too early) or dead code "
                        "that should be removed.",
                        "Either remove the unreachable code, or move the `return`/`raise` "
                        "after the code that should execute first.",
                        "Medium")

    # ── SQL injection via string formatting ───────────────────────────────────
    def visit_BinOp(self, node: ast.BinOp):
        if isinstance(node.op, ast.Mod):
            left_src = ast.unparse(node.left) if hasattr(ast, "unparse") else ""
            _sql_kw = ("SELECT", "INSERT", "UPDATE", "DELETE", "DROP", "WHERE")
            if any(kw in left_src.upper() for kw in _sql_kw):
                self._add(node.lineno,
                    "Potential SQL Injection via String Formatting",
                    "Building SQL queries with `%` string formatting directly embeds variables "
                    "into the SQL string. If any variable contains user input, an attacker "
                    "can inject malicious SQL (e.g., `' OR 1=1 --`) to bypass authentication "
                    "or dump the entire database (CWE-89).",
                    "Use parameterized queries / prepared statements:\n"
                    "  cursor.execute('SELECT * FROM users WHERE id = %s', (user_id,))\n"
                    "  # SQLAlchemy: session.query(User).filter(User.id == user_id)\n"
                    "Never build SQL by concatenating/formatting with user input.",
                    "High", "security")
        self.generic_visit(node)
