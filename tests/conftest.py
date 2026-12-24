import os

# DeepEval sends telemetry by default. Turn it off for every test run, before any test imports DeepEval.
os.environ.setdefault('DEEPEVAL_TELEMETRY_OPT_OUT', 'YES')
