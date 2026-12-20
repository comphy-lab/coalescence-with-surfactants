# testCases/

Software tests. From the repository root:

```bash
python -m unittest discover -s testCases -t .
```

`testCases/__init__.py` puts `src/` on the import path. The case, layout, runner and
provenance tests need only the standard library; a test that needs the pinned pyoomph
environment skips without it.
