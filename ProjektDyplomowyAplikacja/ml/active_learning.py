
def select_uncertain_samples(model, X):

    probs = model.predict_proba(X)

    uncertainty = 1 - probs.max(axis=1)

    return uncertainty.argsort()[-10:]
