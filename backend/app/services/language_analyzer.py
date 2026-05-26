"""
Multi-language static analyzer using regex-based rule matching.
Supports: JavaScript / JSX / TypeScript, Java, C, C++, HTML, CSS
No external tools required — all rules run on pure Python regex.

Each finding: {type, line, title, reason, fix, severity}
"""
import re
from typing import List, Dict, Any, Tuple

# ─────────────────────────────────────────────────────────────────────────────
# Rule schema:  (pattern, title, reason, fix, severity, type)
# pattern is compiled re.Pattern; applied per-line OR on full source.
# ─────────────────────────────────────────────────────────────────────────────

def _r(pattern: str, flags=0):
    return re.compile(pattern, flags)


# ══════════════════════════════════════════════════════════════════════════════
# JAVASCRIPT / JSX / TYPESCRIPT rules
# ══════════════════════════════════════════════════════════════════════════════
_JS_RULES: List[Tuple] = [
    (_r(r'\beval\s*\('),
     "Use of `eval()` — Code Injection Risk",
     "`eval()` executes arbitrary JavaScript from a string at runtime. If any part of the "
     "string comes from user input or an external source, attackers can run arbitrary code "
     "in the browser (DOM-based XSS) or on the server (Node.js RCE).",
     "Replace with safer alternatives:\n"
     "  • For JSON: use `JSON.parse()` instead of `eval()`.\n"
     "  • For math: use a dedicated safe-eval library.\n"
     "  • Never pass user-controlled strings to `eval()`.",
     "High", "security"),

    (_r(r'\.innerHTML\s*=(?!=)'),
     "Unsafe `innerHTML` Assignment — XSS Risk",
     "Assigning to `.innerHTML` directly injects raw HTML into the DOM. If the value "
     "contains any user-controlled data, attackers can inject `<script>` tags or event "
     "handlers, executing arbitrary JavaScript in the victim's browser (CWE-79).",
     "Use `.textContent` for plain text (safe, auto-escaped):\n"
     "  element.textContent = userInput;  // safe\n"
     "If you need HTML, sanitize first with DOMPurify:\n"
     "  element.innerHTML = DOMPurify.sanitize(userInput);",
     "High", "security"),

    (_r(r'document\.write\s*\('),
     "`document.write()` — XSS and Performance Risk",
     "`document.write()` inserts raw HTML directly into the document stream. It can enable "
     "XSS if user data is included, and calling it after page load overwrites the entire page.",
     "Use DOM manipulation instead:\n"
     "  const el = document.createElement('div');\n"
     "  el.textContent = content;\n"
     "  document.body.appendChild(el);",
     "High", "security"),

    (_r(r'dangerouslySetInnerHTML'),
     "React `dangerouslySetInnerHTML` — XSS Risk",
     "`dangerouslySetInnerHTML` bypasses React's built-in XSS protection and directly "
     "injects raw HTML. Its name is intentionally alarming. Any user-controlled content "
     "here enables stored or reflected XSS attacks.",
     "Sanitize the HTML with DOMPurify before passing it:\n"
     "  <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(content) }} />\n"
     "Better: restructure to use React components and avoid raw HTML entirely.",
     "High", "security"),

    (_r(r'(?<![=!<>])=(?!=)\s*[\'"`][^\'"`]{3,}[\'"`].*(?:password|secret|api[_-]?key|token|auth)',
        re.IGNORECASE),
     "Hardcoded Secret / Credential",
     "A variable containing a sensitive value (password, API key, token) has a hardcoded "
     "string literal. Secrets committed to source control are exposed to everyone with "
     "repo access, and persist in git history even after removal.",
     "Store secrets in environment variables:\n"
     "  const apiKey = process.env.REACT_APP_API_KEY;\n"
     "  const apiKey = process.env.API_KEY; // Node.js\n"
     "Use a .env file with dotenv (add to .gitignore).",
     "High", "security"),

    (_r(r'\bconsole\.(log|debug|info|warn)\s*\('),
     "`console.log()` in Production Code",
     "Console statements left in production code expose internal application state, "
     "variable values, and logic to any user who opens DevTools. This leaks information "
     "useful to attackers and degrades performance.",
     "Remove all console statements before deploying to production.\n"
     "Use a proper logging library (e.g., winston, loglevel) that can be silenced:\n"
     "  import logger from './logger';\n"
     "  logger.debug('value:', val); // silenced in production",
     "Medium", "style"),

    (_r(r'\bvar\s+\w'),
     "Use `let` / `const` Instead of `var`",
     "`var` has function scope (not block scope) and is hoisted to the top of its function. "
     "This causes subtle bugs where variables 'leak' out of if/for blocks and are accessible "
     "before their declaration. `var` in loops with closures is a classic JavaScript trap.",
     "Replace `var` with `const` (for values that don't change) or `let` (for reassigned values):\n"
     "  const name = 'Alice';  // immutable binding\n"
     "  let count = 0;         // mutable binding, block-scoped",
     "Medium", "bug"),

    (_r(r'[^=!<>]=[^=>].*\bnull\b|[^=!<>]=[^=>].*\bundefined\b', re.IGNORECASE),
     "Use `===` / `!==` for Comparisons",
     "JavaScript's `==` performs type coercion before comparing, causing surprising results: "
     "`0 == '0'` is true, `null == undefined` is true, `'' == false` is true. "
     "This leads to logic bugs that are hard to diagnose.",
     "Always use strict equality `===` and `!==`:\n"
     "  if (value === null) { ... }   // correct\n"
     "  if (value !== undefined) { ... }  // correct",
     "Medium", "bug"),

    (_r(r'setTimeout\s*\(\s*["\']|setInterval\s*\(\s*["\']'),
     "`setTimeout`/`setInterval` with String Argument",
     "Passing a string to `setTimeout` or `setInterval` causes it to be evaluated "
     "like `eval()`. This is a code injection risk if the string contains any "
     "user-controlled content.",
     "Always pass a function reference or arrow function:\n"
     "  setTimeout(() => doSomething(), 1000);  // safe\n"
     "  setTimeout(doSomething, 1000);           // safe",
     "High", "security"),

    (_r(r'catch\s*\([^)]*\)\s*\{\s*\}'),
     "Empty `catch` Block — Exception Swallowed",
     "An empty catch block silently discards the error. The program continues in an "
     "unknown state with no diagnostic information, making bugs almost impossible to find.",
     "At minimum, log the error:\n"
     "  catch (err) {\n"
     "    console.error('Operation failed:', err);\n"
     "  }",
     "High", "bug"),

    (_r(r'require\s*\(\s*[\'"]child_process[\'"]|from\s+[\'"]child_process[\'"]'),
     "Usage of `child_process` — Command Injection Risk",
     "Executing child processes is dangerous if any argument includes user-controlled data. "
     "An attacker can inject shell metacharacters to run arbitrary commands on the server.",
     "Sanitize all inputs and prefer `execFile` over `exec` (execFile does not use a shell):\n"
     "  const { execFile } = require('child_process');\n"
     "  execFile('cmd', [arg1], callback); // safer — no shell\n"
     "Never build command strings by concatenating user input.",
     "High", "security"),

    (_r(r'Object\.assign\s*\(\s*\{\s*\}\s*,\s*req\.body'),
     "Prototype Pollution via `Object.assign({}, req.body)`",
     "Merging request body directly into an empty object can allow an attacker to set "
     "`__proto__` properties, polluting the Object prototype and affecting all objects "
     "in the application (CVE class: Prototype Pollution).",
     "Use a schema validator (Joi, Zod, class-validator) to whitelist and validate\n"
     "exactly which properties are allowed from the request body before using them.",
     "High", "security"),

    (_r(r'Math\.random\s*\(\s*\).*(?:token|password|secret|key|session)',
        re.IGNORECASE),
     "`Math.random()` for Security Tokens",
     "`Math.random()` is not cryptographically secure. Its output is predictable and "
     "should never be used for tokens, passwords, session IDs, or any security-sensitive value.",
     "Use the Web Crypto API:\n"
     "  const array = new Uint8Array(32);\n"
     "  crypto.getRandomValues(array); // cryptographically secure\n"
     "Or in Node.js: `crypto.randomBytes(32).toString('hex')`",
     "High", "security"),

    (_r(r'target=["\']_blank["\'](?!.*rel=)'),
     "Missing `rel=\"noopener noreferrer\"` on `target=\"_blank\"`",
     "Opening a link with `target=\"_blank\"` gives the new page access to your page via "
     "`window.opener`, enabling a reverse tabnabbing attack where the new page redirects "
     "your original tab to a phishing site.",
     'Add `rel="noopener noreferrer"` to all `target="_blank"` links:\n'
     '  <a href="..." target="_blank" rel="noopener noreferrer">',
     "Medium", "security"),

    (_r(r'\.then\s*\([^)]*\)\s*;'),
     "Possible Unhandled Promise Rejection",
     "A `.then()` call without a corresponding `.catch()` means any rejection from "
     "the promise will be silently ignored. In Node.js this can crash the process; "
     "in browsers it hides errors.",
     "Always chain a `.catch()` handler:\n"
     "  fetchData().then(process).catch(err => console.error(err));\n"
     "Or use async/await with try/catch:\n"
     "  try { const data = await fetchData(); }\n"
     "  catch (err) { console.error(err); }",
     "Medium", "bug"),
]

# ══════════════════════════════════════════════════════════════════════════════
# JAVA rules
# ══════════════════════════════════════════════════════════════════════════════
_JAVA_RULES: List[Tuple] = [
    (_r(r'Statement.*execute.*\+|createStatement.*\+.*select|".*SELECT.*"\s*\+',
        re.IGNORECASE),
     "SQL Injection via String Concatenation",
     "Building SQL queries by concatenating strings with user input allows an attacker "
     "to inject malicious SQL (e.g., `' OR 1=1 --`), bypassing authentication or "
     "dumping the entire database (CWE-89, OWASP Top 10 #3).",
     "Always use PreparedStatement with parameterized queries:\n"
     "  PreparedStatement ps = conn.prepareStatement(\n"
     "      \"SELECT * FROM users WHERE id = ?\");\n"
     "  ps.setInt(1, userId);",
     "High", "security"),

    (_r(r'(?:String\s+\w*[Pp]ass\w*\s*=\s*\"[^\"]{3,}\"|String\s+\w*[Ss]ecret\w*\s*=\s*\")',
        re.IGNORECASE),
     "Hardcoded Password / Secret",
     "A credential or secret is hardcoded as a String literal in Java source code. "
     "This is visible to anyone with repository access and persists in git history. "
     "Java `.class` files can be decompiled to recover hardcoded strings trivially.",
     "Load secrets from environment variables or a secrets manager:\n"
     "  String password = System.getenv(\"DB_PASSWORD\");\n"
     "Or use a config framework (Spring @Value, Micronaut @Value).",
     "High", "security"),

    (_r(r'System\.out\.print|System\.err\.print'),
     "`System.out.println` — Use a Logger",
     "Using `System.out.println` for logging is uncontrollable in production — "
     "you cannot set log levels, redirect output, or correlate with other systems. "
     "It also leaks internal state to server logs visible to operators.",
     "Use SLF4J with Logback or Log4j2:\n"
     "  import org.slf4j.Logger;\n"
     "  import org.slf4j.LoggerFactory;\n"
     "  private static final Logger log = LoggerFactory.getLogger(MyClass.class);\n"
     "  log.debug(\"value: {}\", value);",
     "Medium", "style"),

    (_r(r'catch\s*\(\w+(?:\s+\w+)?\)\s*\{[\s\n]*\}'),
     "Empty `catch` Block — Exception Swallowed",
     "An empty catch block silently discards exceptions. The program continues in an "
     "inconsistent state with no diagnostic information. This is one of the most "
     "dangerous anti-patterns in Java — it hides bugs completely.",
     "Log the exception at minimum:\n"
     "  catch (Exception e) {\n"
     "      log.error(\"Unexpected error\", e);\n"
     "  }",
     "High", "bug"),

    (_r(r'\.printStackTrace\(\)'),
     "`e.printStackTrace()` — Exposes Stack Trace",
     "Printing a stack trace to stdout/stderr exposes internal class names, method names, "
     "line numbers, and library versions. This information assists attackers in crafting "
     "targeted exploits. In production, stack traces should never reach end users.",
     "Log the exception using a proper logger:\n"
     "  log.error(\"Operation failed\", e);  // SLF4J logs full stack trace securely",
     "Medium", "security"),

    (_r(r'if\s*\(.*==\s*\"[^\"]*\"|\"[^\"]*\"\s*=='),
     "String Comparison with `==` Instead of `.equals()`",
     "In Java, `==` on Strings compares object references (memory addresses), not content. "
     "Two `String` objects with identical text can have different references, making `==` "
     "return `false` even when the strings are equal. This causes authentication bypass bugs.",
     "Always use `.equals()` for String content comparison:\n"
     "  if (\"expected\".equals(userInput)) { ... }  // null-safe form",
     "High", "bug"),

    (_r(r'new\s+Random\s*\(\s*\).*(?:token|password|secret|key|session)',
        re.IGNORECASE),
     "`java.util.Random` for Security — Use `SecureRandom`",
     "`java.util.Random` uses a linear congruential generator that is predictable. "
     "An attacker who observes a few outputs can predict all future values. "
     "This is unsuitable for tokens, passwords, or any security-sensitive value.",
     "Use `java.security.SecureRandom`:\n"
     "  SecureRandom random = new SecureRandom();\n"
     "  byte[] token = new byte[32];\n"
     "  random.nextBytes(token);",
     "High", "security"),

    (_r(r'MessageDigest\.getInstance\s*\(\s*\"(?:MD5|SHA-1|SHA1)\"',
        re.IGNORECASE),
     "Weak Hash Algorithm (MD5 / SHA-1)",
     "MD5 and SHA-1 are cryptographically broken. MD5 collision attacks take seconds "
     "on modern hardware. SHA-1 was deprecated by NIST in 2011 and broken in 2017. "
     "They are unsuitable for password hashing, digital signatures, or data integrity.",
     "Use SHA-256 or SHA-3:\n"
     "  MessageDigest.getInstance(\"SHA-256\");\n"
     "For passwords, use BCrypt:\n"
     "  BCryptPasswordEncoder encoder = new BCryptPasswordEncoder();\n"
     "  String hash = encoder.encode(rawPassword);",
     "High", "security"),

    (_r(r'Runtime\.getRuntime\(\)\.exec|ProcessBuilder'),
     "Command Execution — Shell Injection Risk",
     "Executing OS commands from Java is dangerous if any argument is user-controlled. "
     "Attackers can inject shell metacharacters to run arbitrary commands on the server.",
     "Validate all inputs with an allowlist before passing to exec/ProcessBuilder. "
     "Use a list of arguments (not a single shell string):\n"
     "  new ProcessBuilder(\"cmd\", \"arg1\", sanitizedArg).start();",
     "High", "security"),

    (_r(r'new\s+ObjectInputStream'),
     "Unsafe Java Deserialization (`ObjectInputStream`)",
     "Java's `ObjectInputStream.readObject()` can execute arbitrary code during "
     "deserialization. This has led to critical RCE vulnerabilities in many frameworks "
     "(Apache Commons, WebLogic, Spring). (CWE-502)",
     "Avoid Java serialization for untrusted data. Use JSON (Jackson, Gson) or "
     "protobuf instead. If serialization is required, implement a `resolveClass()` "
     "filter that whitelists allowed classes.",
     "High", "security"),

    (_r(r'catch\s*\(\s*Exception\s+\w+\s*\)\s*\{'),
     "Overly Broad Exception Catch (`Exception`)",
     "Catching the base `Exception` type intercepts all exceptions including "
     "`RuntimeException`, `NullPointerException`, and `OutOfMemoryError`. "
     "This hides bugs and makes debugging extremely difficult.",
     "Catch the most specific exception type(s) needed:\n"
     "  catch (IOException | SQLException e) { ... }",
     "Medium", "bug"),

    (_r(r'List\s+\w+\s*=\s*new\s+ArrayList\s*\(\s*\)|Map\s+\w+\s*=\s*new\s+HashMap'),
     "Raw Generic Type (missing type parameter)",
     "Using raw types like `List` instead of `List<String>` defeats Java's type system. "
     "You lose compile-time type checking, causing potential `ClassCastException` at runtime.",
     "Always specify the generic type parameter:\n"
     "  List<String> names = new ArrayList<>();  // type-safe",
     "Medium", "bug"),
]

# ══════════════════════════════════════════════════════════════════════════════
# C rules
# ══════════════════════════════════════════════════════════════════════════════
_C_RULES: List[Tuple] = [
    (_r(r'\bgets\s*\('),
     "`gets()` — Buffer Overflow (Removed in C11)",
     "`gets()` reads input into a buffer with no length limit. It will overflow any buffer "
     "if the input exceeds its size, enabling stack smashing, arbitrary code execution, "
     "or denial of service. It was removed from the C standard in C11 for this reason.",
     "Replace with `fgets()` which enforces a maximum length:\n"
     "  fgets(buffer, sizeof(buffer), stdin);",
     "High", "security"),

    (_r(r'\bstrcpy\s*\('),
     "`strcpy()` — Buffer Overflow Risk",
     "`strcpy()` copies a string without checking whether the destination buffer is large "
     "enough. If the source string is longer than the destination, it will write past the "
     "end of the buffer, corrupting memory and potentially enabling RCE.",
     "Use `strncpy()` or the safer `strlcpy()` with an explicit size limit:\n"
     "  strncpy(dest, src, sizeof(dest) - 1);\n"
     "  dest[sizeof(dest) - 1] = '\\0';  // ensure null termination",
     "High", "security"),

    (_r(r'\bstrcat\s*\('),
     "`strcat()` — Buffer Overflow Risk",
     "`strcat()` appends to a string without checking the destination buffer size. "
     "Appending a long string will overflow the buffer.",
     "Use `strncat()` with an explicit size limit:\n"
     "  strncat(dest, src, sizeof(dest) - strlen(dest) - 1);",
     "High", "security"),

    (_r(r'\bsprintf\s*\('),
     "`sprintf()` — Buffer Overflow Risk",
     "`sprintf()` writes a formatted string to a buffer without checking its size. "
     "A long format result will overflow the destination buffer.",
     "Use `snprintf()` which enforces a maximum length:\n"
     "  snprintf(buf, sizeof(buf), \"Hello %s\", name);",
     "High", "security"),

    (_r(r'\bscanf\s*\(\s*\"[^\"]*%s'),
     "`scanf(\"%s\")` Without Width Limit — Buffer Overflow",
     "`scanf(\"%s\", buf)` reads an unbounded string into `buf`. An attacker supplying "
     "input longer than the buffer causes a stack buffer overflow.",
     "Always specify a width limit matching the buffer size:\n"
     "  char buf[64];\n"
     "  scanf(\"%63s\", buf);  // reads at most 63 chars",
     "High", "security"),

    (_r(r'\bprintf\s*\(\s*\w+\s*\)'),
     "Format String Vulnerability — `printf(userInput)`",
     "Passing a user-controlled string directly as the format argument to `printf` "
     "enables a format string attack. An attacker can use `%x`, `%n` format specifiers "
     "to read memory or write to arbitrary memory addresses.",
     'Always use a literal format string:\n  printf("%s", userInput);  // safe',
     "High", "security"),

    (_r(r'\bsystem\s*\('),
     "`system()` — Command Injection Risk",
     "`system()` passes the command string to the OS shell. If any part of the string "
     "is user-controlled, an attacker can inject shell commands to execute arbitrary code.",
     "Use `execve()` or `execvp()` with an explicit argument array instead of a shell string:\n"
     "  char *args[] = {\"cmd\", \"arg1\", NULL};\n"
     "  execvp(args[0], args);",
     "High", "security"),

    (_r(r'\bmalloc\s*\([^)]+\)\s*;(?!\s*if)'),
     "`malloc()` Return Value Not Checked",
     "`malloc()` returns `NULL` when memory allocation fails (out of memory). "
     "Using a `NULL` pointer immediately dereferences it, causing a segmentation fault "
     "and program crash. In embedded systems this can be a denial-of-service vector.",
     "Always check the return value of `malloc()`:\n"
     "  int *ptr = malloc(size);\n"
     "  if (ptr == NULL) { perror(\"malloc\"); exit(1); }",
     "High", "bug"),

    (_r(r'\brand\s*\(\s*\).*(?:token|password|secret|key|session)',
        re.IGNORECASE),
     "`rand()` for Security — Not Cryptographically Secure",
     "`rand()` uses a simple linear congruential generator that is predictable. "
     "It should never be used to generate security-sensitive values like tokens or keys.",
     "Use `getrandom()` (Linux) or `/dev/urandom` for cryptographic randomness:\n"
     "  int fd = open(\"/dev/urandom\", O_RDONLY);\n"
     "  read(fd, buffer, sizeof(buffer));\n"
     "  close(fd);",
     "High", "security"),

    (_r(r'\bfree\s*\(\s*\w+\s*\)\s*;'),
     "Pointer Not Set to NULL After `free()`",
     "Calling `free()` on a pointer without setting it to NULL leaves a dangling pointer. "
     "A later accidental `free()` on the same pointer (double-free) corrupts the heap, "
     "potentially enabling use-after-free exploits.",
     "Set the pointer to NULL immediately after freeing:\n"
     "  free(ptr);\n"
     "  ptr = NULL;  // prevents double-free and use-after-free",
     "High", "bug"),
]

# ══════════════════════════════════════════════════════════════════════════════
# C++ rules (all C rules + C++-specific)
# ══════════════════════════════════════════════════════════════════════════════
_CPP_EXTRA_RULES: List[Tuple] = [
    (_r(r'\busing\s+namespace\s+std\s*;'),
     "`using namespace std;` — Namespace Pollution",
     "Putting `using namespace std;` in header files (or even .cpp files) imports ALL "
     "std names into the global namespace. This causes hidden name conflicts: your "
     "variable `count` clashes with `std::count`, causing cryptic compilation errors.",
     "Use explicit prefixes instead:\n"
     "  std::vector<int> vec;\n"
     "  std::cout << value;\n"
     "Or import only what you need at function scope:\n"
     "  using std::cout;  // limited scope",
     "Medium", "bug"),

    (_r(r'\bnew\s+\w+(?:\[[\w\s]+\])?\s*;'),
     "Heap Allocation — Verify `delete` is Called",
     "Allocating heap memory with `new` without a corresponding `delete` (or `delete[]`) "
     "causes a memory leak. In long-running programs the process eventually exhausts "
     "available memory.",
     "Prefer RAII smart pointers which automatically manage memory:\n"
     "  auto ptr = std::make_unique<MyClass>();   // auto-deleted\n"
     "  auto arr = std::make_unique<int[]>(size); // auto-deleted\n"
     "Only use raw `new`/`delete` in very specific low-level code.",
     "High", "bug"),

    (_r(r'catch\s*\(\s*\.\.\.\s*\)\s*\{[\s\n]*\}'),
     "Empty `catch(...)` Block — All Exceptions Swallowed",
     "`catch(...)` catches every possible exception including `std::bad_alloc` and "
     "system signals. An empty body silently discards all of them, hiding crashes "
     "and making debugging impossible.",
     "Log or handle the exception:\n"
     "  catch (...) {\n"
     "      std::cerr << \"Unknown exception caught\" << std::endl;\n"
     "      throw;  // re-throw if you can't handle it\n"
     "  }",
     "High", "bug"),

    (_r(r'\bstd::cin\s*>>\s*\w+'),
     "`std::cin >>` Without Input Validation",
     "Reading from `std::cin` without validating the input type causes the stream to "
     "enter a fail state if the user types unexpected data. The variable may be left "
     "uninitialized or hold garbage values causing undefined behavior.",
     "Check the stream state after reading:\n"
     "  if (!(std::cin >> value)) {\n"
     "      std::cerr << \"Invalid input\\n\";\n"
     "      std::cin.clear();\n"
     "      std::cin.ignore(std::numeric_limits<std::streamsize>::max(), '\\n');\n"
     "  }",
     "Medium", "bug"),
]

_CPP_RULES = _C_RULES + _CPP_EXTRA_RULES

# ══════════════════════════════════════════════════════════════════════════════
# HTML rules
# ══════════════════════════════════════════════════════════════════════════════
_HTML_RULES: List[Tuple] = [
    (_r(r'\bon\w+\s*=\s*["\'][^"\']*["\']', re.IGNORECASE),
     "Inline Event Handler — XSS and CSP Violation",
     "Inline event handlers (`onclick=`, `onload=`, etc.) execute JavaScript inline in HTML. "
     "They violate Content Security Policy (CSP), making it impossible to enforce a "
     "no-inline-scripts policy. They also make it easy for XSS payloads to inject code.",
     "Move all event handling to external JavaScript files:\n"
     "  // Instead of: <button onclick=\"doThing()\">\n"
     "  document.getElementById('btn').addEventListener('click', doThing);",
     "High", "security"),

    (_r(r'<script[^>]+src=["\'][^"\']+["\'](?![^>]*integrity=)', re.IGNORECASE),
     "External `<script>` Without Subresource Integrity (SRI)",
     "Loading scripts from external CDNs without an `integrity` hash means an attacker "
     "who compromises the CDN can serve malicious JavaScript to all your users. "
     "This is a supply-chain attack vector.",
     "Add an `integrity` attribute with the hash of the expected file:\n"
     '  <script src="https://cdn.example.com/lib.js"\n'
     '          integrity="sha384-<hash>"\n'
     '          crossorigin="anonymous"></script>\n'
     "Generate hashes at: https://www.srihash.org/",
     "High", "security"),

    (_r(r'href=["\']javascript:', re.IGNORECASE),
     "`javascript:` URI in `href` — XSS Vector",
     "Using `javascript:` in an `href` attribute executes JavaScript when the link is "
     "clicked. This is a common XSS injection point and is blocked by modern CSPs.",
     "Use event listeners instead:\n"
     '  <a href="#" id="myLink">Click</a>\n'
     "  document.getElementById('myLink').addEventListener('click', handler);",
     "High", "security"),

    (_r(r'target=["\']_blank["\'](?![^>]*rel=["\'][^"\']*noopener)', re.IGNORECASE),
     "Missing `rel=\"noopener\"` on `target=\"_blank\"`",
     "Links with `target=\"_blank\"` without `rel=\"noopener\"` give the opened page "
     "access to `window.opener`, enabling reverse tabnabbing — the new page can redirect "
     "your page to a phishing site.",
     'Add rel="noopener noreferrer" to all _blank links:\n'
     '  <a href="url" target="_blank" rel="noopener noreferrer">Link</a>',
     "Medium", "security"),

    (_r(r'<iframe(?![^>]*sandbox)', re.IGNORECASE),
     "`<iframe>` Without `sandbox` Attribute",
     "An iframe without the `sandbox` attribute runs with the same permissions as your "
     "page, allowing the embedded content to execute scripts, submit forms, and access "
     "cookies. This enables clickjacking and content injection attacks.",
     'Add the sandbox attribute to restrict iframe capabilities:\n'
     '  <iframe sandbox="allow-scripts allow-same-origin" src="..."></iframe>\n'
     "Only add permissions that are actually required.",
     "Medium", "security"),

    (_r(r'<(?:font|center|marquee|blink|strike|tt)\b', re.IGNORECASE),
     "Deprecated HTML Tag",
     "HTML tags like `<font>`, `<center>`, `<marquee>`, `<blink>`, `<strike>`, and `<tt>` "
     "are deprecated and removed from the HTML5 standard. Browsers may drop support "
     "without notice.",
     "Use CSS for styling instead:\n"
     "  <p style='text-align:center'>  →  CSS: text-align: center\n"
     "  <font color='red'>             →  CSS: color: red",
     "Medium", "style"),

    (_r(r'<img(?![^>]*\balt\s*=)', re.IGNORECASE),
     "Missing `alt` Attribute on `<img>`",
     "Images without `alt` attributes are inaccessible to screen readers, violating "
     "WCAG 2.1 accessibility guidelines. They also display broken when images fail to load "
     "and lose SEO value.",
     'Add a descriptive alt attribute:\n'
     '  <img src="photo.jpg" alt="Description of image">\n'
     '  <img src="decorative.png" alt="">  <!-- empty string for decorative images -->',
     "Medium", "style"),

    (_r(r'<input[^>]*type=["\']password["\'][^>]*autocomplete=["\']on["\']',
        re.IGNORECASE),
     "Password Field with `autocomplete=\"on\"`",
     "Password fields with autocomplete enabled allow browsers to save passwords in "
     "browser storage, which may be accessible to other users on shared computers. "
     "Some regulations (PCI DSS) require disabling autocomplete on sensitive fields.",
     'Disable autocomplete on sensitive fields:\n'
     '  <input type="password" autocomplete="off">',
     "Low", "security"),

    (_r(r'<html(?![^>]*\blang\s*=)', re.IGNORECASE),
     "Missing `lang` Attribute on `<html>`",
     "Without a `lang` attribute, screen readers cannot determine the language of the "
     "page and may use the wrong voice/pronunciation. This is a WCAG 2.1 Level A "
     "accessibility failure.",
     'Add the lang attribute to the html element:\n  <html lang="en">',
     "Low", "style"),

    (_r(r'<meta[^>]*http-equiv=["\']refresh["\']', re.IGNORECASE),
     "Meta Refresh Redirect",
     "Using `<meta http-equiv=\"refresh\">` for page redirects is an outdated practice. "
     "It can be used for phishing (redirecting to a malicious site) and is flagged "
     "by security scanners as suspicious.",
     "Use HTTP 301/302 redirects on the server side, or JavaScript:\n"
     "  window.location.replace('new-url.html');",
     "Medium", "security"),
]

# ══════════════════════════════════════════════════════════════════════════════
# CSS rules
# ══════════════════════════════════════════════════════════════════════════════
_CSS_RULES: List[Tuple] = [
    (_r(r'!\s*important'),
     "Overuse of `!important`",
     "`!important` overrides all normal CSS specificity rules. Excessive use creates "
     "an arms race of `!important` declarations that makes it impossible to predict "
     "which style will actually apply. This is a major maintainability problem.",
     "Fix the underlying specificity issue instead of using `!important`:\n"
     "  • Be more specific: `.component .button { }` instead of `.button { }`\n"
     "  • Use BEM naming to avoid specificity conflicts\n"
     "  • `!important` is acceptable in utility classes (Tailwind-style) but not in component CSS",
     "Medium", "style"),

    (_r(r'z-index\s*:\s*(?:9{3,}|\d{4,})'),
     "Excessively Large `z-index` Value",
     "Using very large z-index values (999, 9999, 99999) is a code smell that indicates "
     "stacking context problems. It makes it impossible to insert elements between them "
     "and creates unpredictable layering.",
     "Use small, meaningful z-index values with a documented scale:\n"
     "  --z-dropdown: 100;\n"
     "  --z-modal: 200;\n"
     "  --z-tooltip: 300;\n"
     "Ensure parent elements have the correct `position` and `isolation` properties.",
     "Low", "style"),

    (_r(r'\*\s*\{'),
     "Universal Selector `*` — Performance Issue",
     "The CSS universal selector `* { }` matches every element in the DOM and forces "
     "the browser to evaluate the rule against all elements. In large DOMs, this can "
     "significantly slow down style recalculation.",
     "Target only what you need with specific selectors. A common valid use is:\n"
     "  *, *::before, *::after { box-sizing: border-box; }  // acceptable\n"
     "Avoid using `*` for resets in specific components.",
     "Low", "style"),

    (_r(r'\bfloat\s*:\s*(?:left|right)'),
     "Use of `float` for Layout",
     "Using CSS `float` for page layout is a legacy technique with many quirks — "
     "collapsed parent containers, clearfix hacks, and limited responsiveness. "
     "Modern CSS provides superior layout tools.",
     "Replace float-based layouts with Flexbox or CSS Grid:\n"
     "  display: flex; /* for one-dimensional layouts */\n"
     "  display: grid; /* for two-dimensional layouts */",
     "Low", "style"),

    (_r(r'font-size\s*:\s*\d+px'),
     "Pixel (`px`) Font Size — Accessibility Issue",
     "Using `px` for font sizes ignores user browser font-size preferences. "
     "Users with visual impairments who increase their browser's base font size "
     "will not see your text scale accordingly, violating WCAG 2.1 criteria.",
     "Use `rem` or `em` units which respect the user's base font size:\n"
     "  font-size: 1rem;   /* relative to root font size (usually 16px) */\n"
     "  font-size: 1.5em;  /* relative to parent element's font size */",
     "Low", "style"),

    (_r(r'\{\s*\}'),
     "Empty CSS Rule Set",
     "An empty CSS rule set `selector { }` has no effect but wastes bytes and suggests "
     "the intended styles were accidentally removed or never added.",
     "Either add the intended CSS properties or remove the empty rule set entirely.",
     "Low", "style"),

    (_r(r'color\s*:\s*#[0-9a-fA-F]{3,6}|background(?:-color)?\s*:\s*#[0-9a-fA-F]{3,6}'),
     "Hardcoded Color — Consider CSS Custom Properties",
     "Hardcoding color hex values throughout CSS makes theming, dark mode support, "
     "and brand color updates extremely difficult. A single color change requires "
     "a project-wide find-and-replace.",
     "Define colors as CSS custom properties (variables):\n"
     "  :root {\n"
     "    --color-primary: #7c3aed;\n"
     "    --color-text: #1e293b;\n"
     "  }\n"
     "  .button { background-color: var(--color-primary); }",
     "Low", "style"),
]


# ══════════════════════════════════════════════════════════════════════════════
# Rule engine
# ══════════════════════════════════════════════════════════════════════════════
_RULES_BY_LANGUAGE = {
    "javascript": _JS_RULES,
    "java": _JAVA_RULES,
    "c": _C_RULES,
    "cpp": _CPP_RULES,
    "html": _HTML_RULES,
    "css": _CSS_RULES,
}


def _apply_rules(code: str, rules: List[Tuple]) -> List[Dict[str, Any]]:
    findings: List[Dict[str, Any]] = []
    lines = code.splitlines()
    seen: set = set()

    for pattern, title, reason, fix, severity, btype in rules:
        for lineno, line in enumerate(lines, start=1):
            if pattern.search(line):
                key = (title, lineno)
                if key in seen:
                    continue
                seen.add(key)
                findings.append({
                    "type": btype,
                    "line": lineno,
                    "title": title,
                    "reason": reason,
                    "fix": fix,
                    "severity": severity,
                })
    return sorted(findings, key=lambda x: ({"High": 0, "Medium": 1, "Low": 2}.get(x["severity"], 1), x["line"]))


def _compute_scores(bugs: List[Dict]) -> Tuple[float, float]:
    """Returns (quality_score 0-10, security_score 0-10)."""
    quality_issues = [b for b in bugs if b["type"] in ("bug", "style")]
    security_issues = [b for b in bugs if b["type"] == "security"]

    q_deductions = sum({"High": 1.5, "Medium": 0.7, "Low": 0.3}.get(b["severity"], 0.3)
                       for b in quality_issues)
    s_deductions = sum({"High": 2.0, "Medium": 1.0, "Low": 0.5}.get(b["severity"], 0.5)
                       for b in security_issues)

    return round(max(0.0, 10.0 - q_deductions), 2), round(max(0.0, 10.0 - s_deductions), 2)


def analyze_language(code: str, language: str) -> Dict[str, Any]:
    """
    Main entry point. Returns a dict compatible with run_static_analysis() output
    so the rest of the pipeline (feature_extraction, reports) works unchanged.
    """
    rules = _RULES_BY_LANGUAGE.get(language, [])
    all_bugs = _apply_rules(code, rules)

    security_bugs = [b for b in all_bugs if b["type"] == "security"]
    quality_bugs = [b for b in all_bugs if b["type"] != "security"]

    quality_score, security_score = _compute_scores(all_bugs)

    pylint_issues = [
        {
            "type": b["type"],
            "line": b["line"],
            "message": b["title"],
            "symbol": b["type"],
            "category": b["type"],
            "reason": b["reason"],
            "fix": b["fix"],
        }
        for b in quality_bugs
    ]

    sec_issues = [
        {
            "test_id": f"{language.upper()[:3]}-SEC",
            "test_name": b["title"],
            "issue_text": b["title"],
            "severity": b["severity"].upper(),
            "confidence": "HIGH",
            "line": b["line"],
            "reason": b["reason"],
            "fix": b["fix"],
        }
        for b in security_bugs
    ]

    return {
        "pylint_score": quality_score,
        "pylint_issues": pylint_issues,
        "bandit_score": security_score,
        "security_issues": sec_issues,
        "security_issues_count": len(sec_issues),
        "ast_bugs": all_bugs,
        "complexity_details": {},
        "halstead_metrics": {},
        "maintainability_index": min(100.0, quality_score * 10.0),
        "avg_complexity": 1.0,
    }
