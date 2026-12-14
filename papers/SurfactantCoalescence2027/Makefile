# Render the figure panels regenerated from the reduced rerun data; CATALOGUE.md gives the
# scope of each figure (rerun, generated subset, archived reference, not rerunnable).
#   make figures                 # from data/rerun (committed)
#   make reduce RUN_ROOT=<dir>   # rebuild data/rerun from the run folders first
#                                # (EXCLUDE='RUN_ID=REASON' leaves out one check run)
#   make check                   # campaign case files are up to date
#   make published-check         # the same estimators applied to data/published
#   make render-check            # LaTeX rendering works here (run before the campaign)
PY ?= python
RUN_ROOT ?=
EXCLUDE ?=
FIGURES := fig_earlyTime fig_earlyTimeCollapse fig_lowPe fig_xfVSPe fig_Pe1000_snapshots \
           fig_Pe1000 fig_chi_analysis fig_shock fig_tbl fig_vorticity fig_travelling

.PHONY: all figures results published-check reduce check render-check $(FIGURES)

all: results figures

figures: $(FIGURES)

$(FIGURES):
	cd figure-scripts && $(PY) $@.py

results:
	cd figure-scripts && $(PY) results.py

published-check:
	cd figure-scripts && $(PY) results.py --published

# The exclusion reason reaches the reducer verbatim: Make exports its unexpanded text and the
# shell passes it as one argument.
reduce: export EXCLUDE_RAW = $(value EXCLUDE)
reduce: export RUN_ROOT_RAW = $(value RUN_ROOT)
reduce:
	@test -n "$$RUN_ROOT_RAW" || { echo "set RUN_ROOT=<folder holding the run folders>"; exit 2; }
	$(PY) reduce_campaign.py "$$RUN_ROOT_RAW" $${EXCLUDE_RAW:+--exclude "$$EXCLUDE_RAW"}

check:
	$(PY) campaign.py --check

render-check:
	cd figure-scripts && $(PY) render_check.py
