"""Toy data only. Demonstrate two fits and split checks, never ship these weights."""
import json
import random
from sklearn.pipeline import make_pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score, average_precision_score, roc_auc_score
from reference.core import A

def generate(start,end):
    rng=random.Random(start+42)
    text,labels,pairs,truth,groups=[],[],[],[],set()
    for batch in range(start,end):
        for a in A["accounts"]:
            vendor=(batch,a["code"])
            groups.add(vendor)
            for _ in range(4):
                text.append(rng.choice(["monthly","office","team"])+" "+rng.choice(a["keywords"]))
                labels.append(a["code"])
                # Synthetic candidate pairs already inside the date window.
                # Columns: exact amount, reference hit, absolute lag, vendor hit.
                for y in (1,0,0):
                    ref=int(rng.random() < (0.8 if y else 0.1))
                    exact=int(not ref or rng.random()<0.85)
                    pairs.append([exact,ref,rng.randrange(12 if y else 31),
                                  int(rng.random()<(0.7 if y else 0.2))])
                    truth.append(y)
    return text,labels,pairs,truth,groups

if __name__=="__main__":
    x,y,p,t,g=generate(0,8)
    u,v,q,w,h=generate(8,11)
    assert g.isdisjoint(h)
    a=make_pipeline(TfidfVectorizer(ngram_range=(1,2)),LogisticRegression(max_iter=500))
    a.fit(x,y)
    b=LogisticRegression(max_iter=500).fit(p,t)
    scores=b.predict_proba(q)[:,1]
    print(json.dumps(dict(scope="TOY ONLY - shared vocabulary and artificial pair distributions",
                         documents=len(v),pairs=len(w),macro_f1=f1_score(v,a.predict(u),average="macro"),
                         pair_ap=average_precision_score(w,scores),pair_roc_auc=roc_auc_score(w,scores)),indent=2))
