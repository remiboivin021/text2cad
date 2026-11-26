"""text2cad: generate parametric 3D CAD models from natural language.

Subpackages, in pipeline order:

- ``data``: dataset download, conversion of CAD sequences to Python, filtering, split.
- ``training``: LoRA / QLoRA fine-tuning and adapter export.
- ``inference``: prompt-to-code generation with a fine-tuned model.
- ``sandbox``: isolated, headless execution and geometry validation of generated code.
- ``orchestration``: self-correction loop and STEP / STL export.
- ``evaluation``: metrics, multi-view rendering and VLM judge.
- ``app``: web interface.
"""

__version__ = "0.0.0"
