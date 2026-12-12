# Coding standards

`code-review` reads this file. Each standard is a finding when broken.

- **Docstrings are reST:** parameters, returns and raises use field lists (`:param name:`, `:returns:`, `:raises Type:`), not Google or NumPy sections.
- **A data class's docstring describes the class:** it opens with what the class is and lists its fields, such as "One results page, as read by a page reader: its Items, reported count and blocked flag." An opener like "What a page reader makes of one page" is a finding.
- **Type hints are as specific as the code allows:** a parameter or return type names what the code accepts or returns, not a wider supertype. Prefer `list[Item]` to `list` or `Sequence[Item]` when only lists arrive, a `TypedDict` or dataclass to `dict[str, Any]`, a `Literal` or enum to `str` for a fixed set of values, and a concrete class to `object` or `Any`. A hint wider than the code needs is a finding.
- **Before/after screenshots come from `scripts/compare`, documented in `docs/agents/screenshots.md`.** Run it; extend it when a page it doesn't cover changes. Write no one-off screenshot script.
