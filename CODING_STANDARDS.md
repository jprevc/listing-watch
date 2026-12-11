# Coding standards

- **Type hints are as specific as the code allows:** a parameter or return type names what the code accepts or returns, not a wider supertype. Prefer `list[Item]` to `list` or `Sequence[Item]` when only lists arrive, a `TypedDict` or dataclass to `dict[str, Any]`, a `Literal` or enum to `str` for a fixed set of values, and a concrete class to `object` or `Any`. A hint wider than the code needs is a finding.
