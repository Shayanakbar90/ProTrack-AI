"""Reproducible teaching model. All outcomes are simulated."""
import random
from math import exp
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, roc_auc_score

def generate(n=5000):
    rng = random.Random(42)
    X, y = [], []
    for _ in range(n):
        screen = rng.uniform(0, 14)
        sleep = rng.uniform(4, 10)
        study = rng.uniform(0, 8)
        social = rng.uniform(0, screen)
        logit = .15*(screen-6) - .32*(sleep-6.5) - .44*(study-2) + .29*(social-3)
        X.append([screen, sleep, study, social])
        y.append(int(rng.random() < 1/(1+exp(-logit))))
    return X, y

X, y = generate()
model = LogisticRegression().fit(X[:4000], y[:4000])
def predict(values):
    return round(100*model.predict_proba([values])[0,1],1)

if __name__ == '__main__':
    print('Synthetic holdout only, 1000 examples')
    print('Accuracy', accuracy_score(y[4000:], model.predict(X[4000:])))
    print('ROC AUC', roc_auc_score(y[4000:], model.predict_proba(X[4000:])[:,1]))
    print('Coefficients', model.coef_, model.intercept_)
    import csv
    with open('synthetic.csv','w',newline='') as f:
        w=csv.writer(f)
        w.writerow(['screen','sleep','study','social','simulated_delay'])
        w.writerows([*a,b] for a,b in zip(X,y))
    from pathlib import Path
    import json
    Path(__file__).with_name('weights.json').write_text(json.dumps(
        {'bias':model.intercept_.item(),'weights':model.coef_[0].tolist()}))
