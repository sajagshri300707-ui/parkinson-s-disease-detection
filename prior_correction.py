"""
prior_correction.py
Bayesian prior correction wrapper for sklearn classifiers.
Corrects for class imbalance in the training set when deploying to a
general population.
"""
import numpy as np


class PriorCorrectedModel:
    """
    Wraps any sklearn classifier and corrects its probabilities for
    a different class prior at inference time.

    Training set: 74.6% Parkinson's
    Deployment:   50% (balanced screening prior)
    """
    def __init__(self, base_model, train_prior=0.746, target_prior=0.5):
        self.base_model   = base_model
        self.train_prior  = train_prior
        self.target_prior = target_prior

    def predict_proba(self, X):
        raw   = self.base_model.predict_proba(X)
        p1    = np.clip(raw[:, 1], 1e-9, 1 - 1e-9)
        p0    = np.clip(raw[:, 0], 1e-9, 1 - 1e-9)
        # Likelihood ratio under training prior
        lr    = (p1 / self.train_prior) / (p0 / (1 - self.train_prior))
        # Apply target prior
        tp         = self.target_prior
        p1_new     = tp * lr / (tp * lr + (1 - tp))
        p1_new     = np.clip(p1_new, 0, 1)
        return np.column_stack([1 - p1_new, p1_new])

    def predict(self, X):
        return (self.predict_proba(X)[:, 1] >= 0.5).astype(int)

    # Delegate everything else to the base model
    def __getattr__(self, name):
        # Prevent infinite recursion on pickle/copy special methods
        if name.startswith('__') and name.endswith('__'):
            raise AttributeError(name)
        return getattr(self.base_model, name)


import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.model_selection import LeaveOneOut


class LOOCalibratedModel:
    """
    Trains a classifier, computes LOO out-of-fold probabilities,
    fits isotonic regression on them, then applies Bayesian
    prior correction at inference.
    Works on pre-scaled, pre-selected feature arrays.
    """
    def __init__(self, base_model, scaler, selector,
                 train_prior, target_prior=0.5):
        self.base_model   = base_model
        self.scaler       = scaler
        self.selector     = selector
        self.train_prior  = train_prior
        self.target_prior = target_prior
        self.iso          = None

    def _transform(self, X_raw):
        return self.selector.transform(self.scaler.transform(X_raw))

    def fit(self, X_raw, y):
        X_sel = self._transform(X_raw)
        loo   = LeaveOneOut()
        oof   = np.zeros(len(y))
        mdl_cls = self.base_model.__class__
        mdl_par = self.base_model.get_params()
        for tr, te in loo.split(X_sel):
            m = mdl_cls(**mdl_par)
            m.fit(X_sel[tr], y[tr])
            oof[te] = m.predict_proba(X_sel[te])[0][1]
        self.iso = IsotonicRegression(out_of_bounds='clip')
        self.iso.fit(oof, y.astype(float))
        self.base_model.fit(X_sel, y)
        return self

    def predict_proba(self, X_raw):
        X_sel = self._transform(X_raw)
        raw   = self.base_model.predict_proba(X_sel)[:, 1]
        cal   = self.iso.predict(raw)
        tp, ep = self.target_prior, self.train_prior
        cal_c = np.clip(cal, 1e-6, 1-1e-6)
        lr    = (cal_c / ep) / ((1-cal_c) / (1-ep))
        p1    = np.clip(tp * lr / (tp * lr + (1-tp)), 0, 1)
        return np.column_stack([1-p1, p1])

    def predict(self, X_raw):
        return (self.predict_proba(X_raw)[:, 1] >= 0.5).astype(int)
