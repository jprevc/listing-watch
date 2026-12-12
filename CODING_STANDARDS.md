# Coding standards

`code-review` reads this file. Each standard is a finding when broken.

- **Docstrings are reST:** parameters, returns and raises use field lists (`:param name:`, `:returns:`, `:raises Type:`), not Google or NumPy sections.
- **A data class's docstring describes the class:** it opens with what the class is and lists its fields, such as "One results page, as read by a page reader: its Items, reported count and blocked flag." An opener like "What a page reader makes of one page" is a finding.
- **Type hints are as specific as the code allows:** a parameter or return type names what the code accepts or returns, not a wider supertype. Prefer `list[Item]` to `list` or `Sequence[Item]` when only lists arrive, a `TypedDict` or dataclass to `dict[str, Any]`, a `Literal` or enum to `str` for a fixed set of values, and a concrete class to `object` or `Any`. A hint wider than the code needs is a finding.
- **Before/after screenshots come from `scripts/compare`, documented in `docs/agents/screenshots.md`.** Run it; extend it when a page it doesn't cover changes. Write no one-off screenshot script.
- **A docstring opens with the result:** its first line says what the function returns (or does) in plain words, such as "Returns the time as "14:05", or "Tue 9 Dec 14:05" for another day." A line that only gestures at the shape (`repo -> app`, `HH:MM today, else ...`) or names an implementation detail instead of the result is a finding. Say what `None` or an empty value means when the function can return one.
- **Clear function names:** a function is named for what it does or returns, in full words, private functions (`_name`) too: `format_time_of_day`, not `clock`; `build_run_entry`, not `_run`. A short or cryptic name (`when`, `_kind_of`) that the reader must look up is a finding.
