"""
Code Analysis Module — Improvement Suggestions & Missing Documentation Detector
Returns detailed, structured analysis suitable for a senior-level project review.
"""

import ast
import re
import logging
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# ── Thresholds ───────────────────────────────────────────────────────────────
LARGE_FILE_LINES = 300
LARGE_FUNCTION_LINES = 50
MANY_FUNCTIONS_PER_FILE = 15
MANY_PARAMS = 6

IMPORTANT_FILE_PATTERNS = {
    "python": [r"^(?!test_|__)", r"(?:api|app|main|server|config|model|schema|util|helper|service|handler|view|route)"],
    "javascript": [r"^(?!test|spec|__)", r"(?:App|api|index|server|config|util|helper|service|hook|context|store)"],
    "java": [r"^(?!Test)", r"(?:Main|Service|Controller|Repository|Model|Config|Handler|Util)"],
}

CATEGORY_ORDER = [
    "architecture", "maintainability", "error-handling",
    "security", "testing", "configuration", "performance",
]


# ═══════════════════════════════════════════════════════════════════════════════
#  IMPROVEMENT SUGGESTIONS  (returns list of dicts)
# ═══════════════════════════════════════════════════════════════════════════════

def analyze_improvements(metadata, chunks: list) -> List[Dict[str, Any]]:
    """Analyze codebase and generate detailed, structured improvement suggestions."""
    suggestions: List[Dict[str, Any]] = []
    files = metadata.files
    root = Path(metadata.root_path)

    _suggest_large_files(files, suggestions)
    _suggest_python_function_issues(files, suggestions)
    _suggest_js_issues(files, suggestions)
    _suggest_config_issues(files, root, suggestions)
    _suggest_error_handling(files, suggestions)
    _suggest_organization(files, metadata, suggestions)
    _suggest_hardcoded_values(files, suggestions)

    # Deduplicate by title
    seen = set()
    unique = []
    for s in suggestions:
        key = s["title"].lower()
        if key not in seen:
            seen.add(key)
            unique.append(s)

    # Sort by category order
    def sort_key(s):
        cat = s.get("category", "")
        return CATEGORY_ORDER.index(cat) if cat in CATEGORY_ORDER else len(CATEGORY_ORDER)
    unique.sort(key=sort_key)

    return unique[:15]


# ── Suggestion builder helper ────────────────────────────────────────────────

def _s(title, category, problem, why, recommendation, files_list, benefit):
    return {
        "title": title,
        "category": category,
        "problem": problem,
        "why_it_matters": why,
        "recommended_improvement": recommendation,
        "affected_files": files_list,
        "expected_benefit": benefit,
    }


# ── Individual analysers ─────────────────────────────────────────────────────

def _suggest_large_files(files, out):
    large = sorted(
        [f for f in files if f.line_count > LARGE_FILE_LINES],
        key=lambda f: f.line_count, reverse=True,
    )
    if not large:
        return
    top = large[:5]
    paths = [f.path for f in top]
    sizes = ", ".join(f"{f.path} ({f.line_count} lines)" for f in top)
    out.append(_s(
        title="Split oversized source files",
        category="architecture",
        problem=f"Several files exceed {LARGE_FILE_LINES} lines: {sizes}. Large files mix multiple concerns and are harder to navigate, review, and test.",
        why="Files with too many responsibilities become bottlenecks during collaboration. Merge conflicts increase and it becomes difficult to reason about the scope of a change.",
        recommendation="Identify distinct responsibilities in each large file and extract them into focused modules. For example, separate route definitions from business logic, or split utility collections into domain-specific helpers.",
        files_list=paths,
        benefit="Improved readability, easier code reviews, reduced merge conflicts, and clearer ownership of each module.",
    ))


def _suggest_python_function_issues(files, out):
    large_funcs = []
    many_params = []
    crowded_files = []

    for f in files:
        if f.language.lower() != "python":
            continue
        abs_path = Path(f.absolute_path)
        if not abs_path.exists():
            continue
        try:
            content = abs_path.read_text(errors="ignore")
            tree = ast.parse(content)
        except Exception:
            continue

        func_count = 0
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            func_count += 1
            body_lines = (node.end_lineno - node.lineno) if hasattr(node, "end_lineno") and node.end_lineno else 0
            if body_lines > LARGE_FUNCTION_LINES:
                large_funcs.append({"file": f.path, "name": node.name, "lines": body_lines})
            n_params = len(node.args.args)
            if n_params > MANY_PARAMS:
                many_params.append({"file": f.path, "name": node.name, "params": n_params})

        if func_count > MANY_FUNCTIONS_PER_FILE:
            crowded_files.append({"file": f.path, "count": func_count})

    if large_funcs:
        top = large_funcs[:4]
        desc = "; ".join(f"{e['file']} → {e['name']}() is {e['lines']} lines" for e in top)
        out.append(_s(
            title="Break down oversized functions",
            category="maintainability",
            problem=f"Functions that are excessively long were detected: {desc}. Long functions are harder to understand, test, and reuse.",
            why="A function longer than ~50 lines often performs multiple logical steps that should be separate units. This makes unit testing impractical and increases the risk of introducing bugs when modifying the function.",
            recommendation="Extract logical sub-steps into well-named private helper functions. Each function should do one thing. Consider the Single Responsibility Principle at the function level.",
            files_list=list({e["file"] for e in top}),
            benefit="Easier unit testing, better readability, and reduced cognitive load for future developers.",
        ))

    if many_params:
        top = many_params[:4]
        desc = "; ".join(f"{e['file']} → {e['name']}() has {e['params']} parameters" for e in top)
        out.append(_s(
            title="Reduce excessive function parameters",
            category="maintainability",
            problem=f"Functions with too many parameters were found: {desc}. This indicates the function is doing too much or its inputs are not properly grouped.",
            why="High parameter counts make call sites hard to read, increase the chance of argument-order bugs, and signal that the function may have mixed responsibilities.",
            recommendation="Group related parameters into dataclasses, TypedDicts, or Pydantic models. Alternatively, split the function into smaller operations that each require fewer inputs.",
            files_list=list({e["file"] for e in top}),
            benefit="Cleaner function signatures, fewer bugs from incorrect argument ordering, and improved maintainability.",
        ))

    if crowded_files:
        top = crowded_files[:3]
        desc = "; ".join(f"{e['file']} has {e['count']} functions" for e in top)
        out.append(_s(
            title="Decompose files with too many functions",
            category="architecture",
            problem=f"Files with an excessive number of function definitions: {desc}. This usually means a file has grown organically without refactoring.",
            why="A file with many functions likely covers multiple domains. Navigating it is slow, and changes to unrelated functionality create unnecessary diffs.",
            recommendation="Group related functions by domain or responsibility and move them into dedicated modules. Create an __init__.py that re-exports public APIs if backward compatibility is needed.",
            files_list=[e["file"] for e in top],
            benefit="Clearer project structure, faster navigation, and isolation of concerns for safer changes.",
        ))


def _suggest_js_issues(files, out):
    large_components = []
    repeated_fetch = []

    for f in files:
        if f.language.lower() not in ("javascript", "typescript"):
            continue
        abs_path = Path(f.absolute_path)
        if not abs_path.exists():
            continue
        try:
            content = abs_path.read_text(errors="ignore")
        except Exception:
            continue

        if f.path.endswith((".jsx", ".tsx")) and f.line_count > 200:
            large_components.append({"file": f.path, "lines": f.line_count})

        fetch_count = len(re.findall(r'(?:fetch|axios\.\w+)\s*\(', content))
        if fetch_count > 5:
            repeated_fetch.append({"file": f.path, "count": fetch_count})

    if large_components:
        top = large_components[:4]
        desc = "; ".join(f"{e['file']} ({e['lines']} lines)" for e in top)
        out.append(_s(
            title="Break down large React components",
            category="architecture",
            problem=f"Oversized React components detected: {desc}. These combine layout, logic, and state in a single file.",
            why="Large components are difficult to test in isolation, increase re-render scope, and make the UI code harder for team members to modify independently.",
            recommendation="Extract presentational sub-components, move complex logic into custom hooks, and separate data-fetching from rendering. Follow the container/presentational pattern where appropriate.",
            files_list=[e["file"] for e in top],
            benefit="Faster development cycles, easier testing, and better separation of UI concerns.",
        ))

    if repeated_fetch:
        top = repeated_fetch[:3]
        desc = "; ".join(f"{e['file']} has {e['count']} API calls" for e in top)
        out.append(_s(
            title="Centralize repeated API call logic",
            category="maintainability",
            problem=f"Multiple direct HTTP calls scattered in components: {desc}. This duplicates error handling, headers, and base URL logic.",
            why="When API conventions change (e.g., auth headers, base URL, error format), every call site must be updated individually, increasing the risk of missed spots and inconsistent behavior.",
            recommendation="Create a shared API service module or custom hook that wraps axios/fetch with common configuration, error handling, and response normalization.",
            files_list=[e["file"] for e in top],
            benefit="Single point of change for API configuration, consistent error handling, and reduced code duplication.",
        ))


def _suggest_config_issues(files, root, out):
    has_env = (root / ".env").exists() or (root / ".env.example").exists()
    hardcoded_url_files = []
    hardcoded_secret_files = []

    for f in files:
        abs_path = Path(f.absolute_path)
        if not abs_path.exists():
            continue
        try:
            content = abs_path.read_text(errors="ignore")
        except Exception:
            continue
        if "config" in f.path.lower() or ".env" in f.path:
            continue
        if re.search(r'https?://(?:localhost|127\.0\.0\.1):\d+', content):
            hardcoded_url_files.append(f.path)
        if re.search(r'(?:api_key|apikey|secret|password|token)\s*=\s*["\'][^"\']{10,}["\']', content, re.IGNORECASE):
            hardcoded_secret_files.append(f.path)

    if hardcoded_url_files and not has_env:
        out.append(_s(
            title="Externalize hardcoded URLs and ports",
            category="configuration",
            problem=f"Hardcoded localhost URLs found in: {', '.join(hardcoded_url_files[:4])}. These will break in production or when services run on different ports.",
            why="Hardcoded URLs couple the application to a specific deployment topology. Changing a port or switching to a remote host requires editing source code instead of updating configuration.",
            recommendation="Move all service URLs into environment variables (e.g., via a .env file loaded by dotenv or pydantic-settings). Reference them through a centralized config module.",
            files_list=hardcoded_url_files[:4],
            benefit="Deploy the same code to development, staging, and production without modifications.",
        ))

    if hardcoded_secret_files:
        out.append(_s(
            title="Remove hardcoded secrets from source code",
            category="security",
            problem=f"Possible API keys or secrets are hardcoded in: {', '.join(hardcoded_secret_files[:4])}. These will be exposed if the repository is shared or made public.",
            why="Hardcoded secrets are a critical security risk. They can be extracted from version control history even after removal and may lead to unauthorized access to external services.",
            recommendation="Store all secrets in environment variables or a secrets manager. Add the .env file to .gitignore and provide a .env.example template with placeholder values.",
            files_list=hardcoded_secret_files[:4],
            benefit="Prevents credential leaks, follows security best practices, and simplifies secret rotation.",
        ))


def _suggest_error_handling(files, out):
    bare_except_files = {}
    pass_except_files = {}

    for f in files:
        if f.language.lower() != "python":
            continue
        abs_path = Path(f.absolute_path)
        if not abs_path.exists():
            continue
        try:
            content = abs_path.read_text(errors="ignore")
            tree = ast.parse(content)
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ExceptHandler):
                if node.type is None:
                    bare_except_files[f.path] = bare_except_files.get(f.path, 0) + 1
                if node.body and len(node.body) == 1 and isinstance(node.body[0], ast.Pass):
                    pass_except_files[f.path] = pass_except_files.get(f.path, 0) + 1

    if bare_except_files:
        total = sum(bare_except_files.values())
        affected = list(bare_except_files.keys())[:5]
        out.append(_s(
            title="Replace bare except clauses with specific exceptions",
            category="error-handling",
            problem=f"Found {total} bare 'except:' clause(s) across {len(bare_except_files)} file(s). Bare excepts catch everything including KeyboardInterrupt and SystemExit, hiding real bugs.",
            why="Catching all exceptions silently makes debugging extremely difficult. Unexpected errors are swallowed instead of surfacing, which can lead to corrupted state or data loss.",
            recommendation="Replace each bare 'except:' with the most specific exception type possible (e.g., ValueError, KeyError, requests.RequestException). At minimum use 'except Exception:' and add logging.",
            files_list=affected,
            benefit="Faster debugging, better error visibility, and prevention of silent failures in production.",
        ))

    if pass_except_files:
        total = sum(pass_except_files.values())
        affected = list(pass_except_files.keys())[:5]
        out.append(_s(
            title="Stop silently swallowing exceptions",
            category="error-handling",
            problem=f"Found {total} 'except: pass' pattern(s) across {len(pass_except_files)} file(s). These completely ignore errors without logging or re-raising.",
            why="Silent exception handling masks failures. A swallowed exception in data processing or API calls can produce incorrect results with no indication that something went wrong.",
            recommendation="At minimum, add logger.warning() or logger.exception() inside each except block. If the error is truly expected and safe to ignore, add a comment explaining why.",
            files_list=affected,
            benefit="Improved observability, faster incident response, and no more hidden bugs.",
        ))


def _suggest_organization(files, metadata, out):
    has_tests = any("test" in f.path.lower() for f in files)
    if not has_tests and metadata.total_files > 5:
        out.append(_s(
            title="Add a test suite for core modules",
            category="testing",
            problem="No test files were detected in the repository. Core business logic has no automated verification.",
            why="Without tests, every change carries the risk of silently breaking existing behavior. Refactoring becomes dangerous and regressions go unnoticed until production.",
            recommendation="Create a tests/ directory with pytest-based unit tests covering at least the core backend modules (ingestion, retrieval, generation). Start with the most critical paths and expand coverage incrementally.",
            files_list=["tests/"],
            benefit="Confidence in refactoring, faster development iterations, and automated regression detection.",
        ))

    py_dirs = set()
    for f in files:
        if f.language.lower() == "python":
            parent = str(Path(f.path).parent)
            if parent != ".":
                py_dirs.add(parent)
    missing_init = []
    for d in py_dirs:
        init_path = Path(metadata.root_path) / d / "__init__.py"
        if not init_path.exists():
            missing_init.append(d)
    if missing_init:
        out.append(_s(
            title="Add __init__.py to Python package directories",
            category="architecture",
            problem=f"Directories without __init__.py: {', '.join(missing_init[:4])}. Python may not recognize these as packages, causing import issues.",
            why="Missing __init__.py files can lead to ModuleNotFoundError at runtime and prevent proper package discovery by tools like pytest and mypy.",
            recommendation="Add an __init__.py file (can be empty) to each directory that contains Python modules. Use it to define the package's public API via __all__ if appropriate.",
            files_list=[f"{d}/__init__.py" for d in missing_init[:4]],
            benefit="Reliable imports, proper package structure, and compatibility with standard Python tooling.",
        ))

    root = Path(metadata.root_path)
    if not (root / "README.md").exists() and not (root / "readme.md").exists():
        out.append(_s(
            title="Add a project README",
            category="maintainability",
            problem="The repository has no README.md file. New developers have no entry point to understand the project.",
            why="A README is the first file anyone reads. Without it, onboarding takes longer and the project appears incomplete or unmaintained.",
            recommendation="Create a README.md covering: project purpose, quick start guide, architecture overview, environment setup, and contribution guidelines.",
            files_list=["README.md"],
            benefit="Faster onboarding, better first impressions, and self-documenting project entry point.",
        ))


def _suggest_hardcoded_values(files, out):
    magic_files = []
    for f in files:
        if f.language.lower() != "python":
            continue
        abs_path = Path(f.absolute_path)
        if not abs_path.exists():
            continue
        try:
            content = abs_path.read_text(errors="ignore")
        except Exception:
            continue
        numbers = re.findall(r'(?<!=\s)(?<!\w)\d{3,}(?!\w)', content)
        if len(numbers) > 5:
            magic_files.append(f.path)

    if magic_files:
        out.append(_s(
            title="Extract magic numbers into named constants",
            category="maintainability",
            problem=f"Files with many unexplained numeric literals: {', '.join(magic_files[:4])}. Magic numbers obscure the intent of the code.",
            why="When a reviewer sees '4096' or '300' in code, the purpose is unclear. If the value needs to change, every occurrence must be found manually, risking inconsistencies.",
            recommendation="Define meaningful constants at the module level (e.g., MAX_TOKENS = 4096, LARGE_FILE_THRESHOLD = 300) and reference them throughout the code.",
            files_list=magic_files[:4],
            benefit="Self-documenting code, single point of change for configuration values, and fewer bugs from inconsistent literals.",
        ))


# ═══════════════════════════════════════════════════════════════════════════════
#  MISSING DOCUMENTATION DETECTOR  (returns dict of lists of dicts)
# ═══════════════════════════════════════════════════════════════════════════════

def detect_missing_documentation(metadata) -> Dict[str, List[Dict[str, str]]]:
    """Detect missing documentation and return detailed structured results."""
    result: Dict[str, List[Dict[str, str]]] = {"functions": [], "classes": [], "modules": []}
    files = metadata.files

    for f in files:
        abs_path = Path(f.absolute_path)
        if not abs_path.exists():
            continue
        try:
            content = abs_path.read_text(errors="ignore")
        except Exception:
            continue

        rel = f.path
        lang = f.language.lower()

        if lang == "python":
            _check_python_docs(content, rel, result)
        elif lang in ("javascript", "typescript"):
            _check_js_docs(content, rel, result)
        elif lang == "java":
            _check_java_docs(content, rel, result)

    for key in result:
        result[key] = result[key][:25]
    return result


# ── Documentation helpers ────────────────────────────────────────────────────

def _is_important_file(rel_path: str, language: str) -> bool:
    name = Path(rel_path).stem
    lang_key = language.lower()
    patterns = IMPORTANT_FILE_PATTERNS.get(lang_key, [])
    return any(re.search(p, name) for p in patterns)


def _infer_purpose(name: str, file_path: str) -> str:
    """Infer a human-readable purpose hint from function/class name and file."""
    parts = re.sub(r'([A-Z])', r' \1', name).strip().lower().split()
    module = Path(file_path).stem
    if any(k in module for k in ("api", "route", "endpoint")):
        return "an API endpoint handler"
    if any(k in module for k in ("service", "generation", "retrieval")):
        return "a core backend service method"
    if any(k in module for k in ("util", "helper")):
        return "a shared utility function"
    if any(k in module for k in ("model", "schema")):
        return "a data model definition"
    if any(k in name.lower() for k in ("process", "generate", "build", "create", "parse")):
        return "a data processing/transformation function"
    if any(k in name.lower() for k in ("get", "fetch", "retrieve", "load", "read")):
        return "a data retrieval function"
    return "a function used in the project pipeline"


def _py_func_recommendation(node, file_path: str) -> str:
    args = [a.arg for a in node.args.args if a.arg != "self"]
    arg_text = f" Describe parameters: {', '.join(args)}." if args else ""
    returns_text = " Document the return value and its type." if not isinstance(node, ast.AsyncFunctionDef) or True else ""
    return f"Add a docstring explaining what this function does, when it should be called, and any side effects.{arg_text}{returns_text}"


def _check_python_docs(content: str, rel_path: str, result: Dict):
    try:
        tree = ast.parse(content)
    except SyntaxError:
        return

    module_doc = ast.get_docstring(tree)
    if not module_doc and _is_important_file(rel_path, "python"):
        module_name = Path(rel_path).stem
        result["modules"].append({
            "name": module_name,
            "file": rel_path,
            "missing": "Module-level docstring is missing.",
            "why_it_matters": f"This appears to be an important module ({rel_path}). Without a top-level description, developers must read through the entire file to understand its purpose and responsibilities.",
            "recommended_documentation": f"Add a module docstring at the top of {rel_path} summarizing: what the module does, its main classes/functions, and how it fits into the overall architecture.",
        })

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("_") and node.name != "__init__":
                continue
            if ast.get_docstring(node):
                continue
            purpose = _infer_purpose(node.name, rel_path)
            result["functions"].append({
                "name": node.name,
                "file": rel_path,
                "missing": "Function docstring is missing.",
                "why_it_matters": f"'{node.name}()' is {purpose} in {rel_path}. Its behavior, parameters, and return value are not documented, making it harder for other developers to use correctly.",
                "recommended_documentation": _py_func_recommendation(node, rel_path),
            })

        elif isinstance(node, ast.ClassDef):
            if ast.get_docstring(node):
                continue
            methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            method_text = f" Key methods: {', '.join(methods[:5])}." if methods else ""
            result["classes"].append({
                "name": node.name,
                "file": rel_path,
                "missing": "Class-level docstring is missing.",
                "why_it_matters": f"'{node.name}' in {rel_path} has no class description. Developers cannot quickly understand what this class represents or how to use it.{method_text}",
                "recommended_documentation": f"Add a class docstring explaining the purpose of {node.name}, its responsibilities, key public methods, and usage examples if applicable.",
            })


def _check_js_docs(content: str, rel_path: str, result: Dict):
    if _is_important_file(rel_path, "javascript"):
        first_lines = content[:500].strip()
        if not first_lines.startswith(("/**", "//", "/*")):
            name = Path(rel_path).stem
            result["modules"].append({
                "name": name,
                "file": rel_path,
                "missing": "Module-level documentation comment is missing.",
                "why_it_matters": f"'{rel_path}' is an important frontend module with no top-level doc comment. Its purpose and exported API are unclear at a glance.",
                "recommended_documentation": f"Add a JSDoc block or comment at the top of {rel_path} describing: what this module/component does, its props or exports, and any important behavior.",
            })

    lines = content.split("\n")
    for i, line in enumerate(lines):
        func_match = re.match(r'\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s+(\w+)', line)
        arrow_match = re.match(r'\s*(?:export\s+)?(?:const|let)\s+(\w+)\s*=\s*(?:async\s*)?\(', line)
        match = func_match or arrow_match
        if match:
            name = match.group(1)
            has_doc = i > 0 and (lines[i - 1].strip().endswith("*/") or lines[i - 1].strip().startswith("//"))
            if not has_doc:
                result["functions"].append({
                    "name": name,
                    "file": rel_path,
                    "missing": "JSDoc comment or description is missing.",
                    "why_it_matters": f"'{name}()' in {rel_path} has no documentation. Its parameters, return value, and purpose are unclear to other developers.",
                    "recommended_documentation": f"Add a JSDoc block above '{name}' describing what it does, its parameters (@param), and return value (@returns).",
                })

    for i, line in enumerate(lines):
        class_match = re.match(r'\s*(?:export\s+)?(?:default\s+)?class\s+(\w+)', line)
        if class_match:
            name = class_match.group(1)
            has_doc = i > 0 and (lines[i - 1].strip().endswith("*/") or lines[i - 1].strip().startswith("//"))
            if not has_doc:
                result["classes"].append({
                    "name": name,
                    "file": rel_path,
                    "missing": "Class-level JSDoc is missing.",
                    "why_it_matters": f"'{name}' in {rel_path} has no class description, making inheritance, usage, and responsibilities unclear.",
                    "recommended_documentation": f"Add a JSDoc block above the class describing its purpose, key methods, and usage pattern.",
                })


def _check_java_docs(content: str, rel_path: str, result: Dict):
    lines = content.split("\n")

    for i, line in enumerate(lines):
        class_match = re.match(r'\s*(?:public|private)?\s*(?:abstract)?\s*class\s+(\w+)', line)
        if class_match:
            name = class_match.group(1)
            has_doc = any(lines[j].strip().startswith("/**") for j in range(max(0, i - 5), i))
            if not has_doc:
                result["classes"].append({
                    "name": name,
                    "file": rel_path,
                    "missing": "Javadoc for class is missing.",
                    "why_it_matters": f"'{name}' in {rel_path} has no Javadoc. IDE tooltips and generated documentation will be empty for this class.",
                    "recommended_documentation": f"Add a Javadoc block (/** ... */) above the class describing its purpose, responsibilities, and key public methods.",
                })

    for i, line in enumerate(lines):
        method_match = re.match(r'\s*(?:public)\s+(?:static\s+)?(?:\w+)\s+(\w+)\s*\(', line)
        if method_match:
            name = method_match.group(1)
            has_doc = any(lines[j].strip().startswith("/**") for j in range(max(0, i - 5), i))
            if not has_doc:
                result["functions"].append({
                    "name": name,
                    "file": rel_path,
                    "missing": "Javadoc for public method is missing.",
                    "why_it_matters": f"Public method '{name}()' in {rel_path} has no Javadoc. Other developers and IDEs have no documentation for this method's contract.",
                    "recommended_documentation": f"Add a Javadoc block describing the method's purpose, @param tags for each parameter, @return tag, and @throws for checked exceptions.",
                })

    if _is_important_file(rel_path, "java"):
        first_lines = content[:300].strip()
        if not first_lines.startswith(("/**", "/*", "//")):
            result["modules"].append({
                "name": Path(rel_path).stem,
                "file": rel_path,
                "missing": "File-level Javadoc is missing.",
                "why_it_matters": f"'{rel_path}' is an important Java file with no top-level documentation. Its role in the project is unclear without reading the entire file.",
                "recommended_documentation": "Add a file-level Javadoc comment describing the purpose of this file, its main class, and how it relates to other components.",
            })
