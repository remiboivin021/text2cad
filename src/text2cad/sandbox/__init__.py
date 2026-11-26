"""Isolated execution of generated CAD code (milestone v0.3.0).

Generated scripts are untrusted code: run them only through this package,
never with ``exec()`` in the caller process. Changes here need a security
review.

Issues: #85.
"""
