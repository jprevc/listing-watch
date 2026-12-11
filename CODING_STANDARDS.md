# Coding standards

`code-review` reads this file. Each standard is a finding when broken.

- **Docstrings are reST:** parameters, returns and raises use field lists (`:param name:`, `:returns:`, `:raises Type:`), not Google or NumPy sections.
- **A data class's docstring describes the class:** it opens with what the class is and lists its fields, such as "One results page, as read by a page reader: its Items, reported count and blocked flag." An opener like "What a page reader makes of one page" is a finding.
