# Figures

* The four figures of the panel section (protocol, agreement, disagreement, completeness) are drawn by `llm_panel/figures/*.py`; PDF and PNG output is in `llm_panel/figures/out/`
  and PNG copies are in `docs/images/` for the documentation. `make figures` redraws them.
* `paper/fig_threat_model_overview.pdf` and `.png`: the threat-model diagram the paper links to, with all 27 assets, their threats, STRIDE-tau categories and PA-DREAD bands.
* The other figures of the paper (architecture, layered asset diagram, trust boundaries, attack graphs, reach charts) are TikZ and pgfplots sources inside the manuscript and are published with it.
