"""Library code for the coalescence simulations.

- ``coalescence_surfactants.cases``: validation of ``pyoomph-case-v1`` case files, run before any output.
- ``coalescence_surfactants.provenance``: the component commit, the installed pyoomph revision and the
  exclusive run manifest.

Solver modules belong here as well. Runners in ``simulationCases/`` and in the evidence
folders parse options, validate the case and call this package; they hold no solver code.
"""
