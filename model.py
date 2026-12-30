"""Inference with exported logistic regression parameters. See train.py."""
import json
from math import exp
from pathlib import Path

params = json.loads(Path(__file__).with_name('weights.json').read_text())

def predict(values):
    if len(values) != len(params['weights']):
        raise ValueError('Expected four inputs')
    z = params['bias'] + sum(x*w for x,w in zip(values, params['weights']))
    return round(100 / (1 + exp(-z)), 1)
