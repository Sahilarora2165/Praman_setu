from tree_sitter import Language, Parser
import tree_sitter_python as tspython


PY_LANGUAGE = Language(tspython.language())


def get_error_context(code: str, start_line: int, radius: int = 10) -> str:
    lines = code.splitlines()
    left = max(0, start_line - radius - 1)
    right = min(len(lines), start_line + radius)
    return "\n".join(lines[left:right])


def has_syntax_error(code: str) -> bool:
    parser = Parser(PY_LANGUAGE)
    tree = parser.parse(bytes(code, "utf-8"))
    return tree.root_node.has_error
