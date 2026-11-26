"""Dataset pipeline (milestone v0.1.0).

Download the Text2CAD dataset, convert DeepCAD command sequences into Python
CAD scripts, filter invalid samples, format chat pairs and build the
train / val / test splits.

Issues: #59, #63, #68.
"""
