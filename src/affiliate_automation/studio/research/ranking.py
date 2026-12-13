"""Independent fit and affiliate economics. Never rewrite historical scoring."""
from decimal import Decimal, ROUND_HALF_UP
from .contracts import eligible, WEIGHTS, CRITICAL, finite,observation_limitation
from ..store import digest


def indicators(candidate,brief,now=None):
    observations={o['field']:o for o in candidate['observations']}
    known={k:o['value'] for k,o in observations.items() if eligible(o,now)}
    review=candidate.get('review',{})
    identity='name' in known and 'variant' in known and review.get('identity_checked') is True
    need=identity and review.get('need_checked') is True
    budget='price' in known and known.get('currency')=='BRL'
    scores={'need':review.get('need_score') if need else None,
            'identity':review.get('identity_score') if identity else None,
            'budget':100 if budget and brief['min_price']<=known['price']<=brief['max_price'] else 0 if budget else None,
            'delivery':review.get('delivery_score') if 'delivery' in known and review.get('delivery_checked') else None}
    for v in scores.values():
        if v is not None:finite(v,100)
    mask=[k for k,v in scores.items() if v is not None]
    coverage=sum(WEIGHTS[k] for k in mask)/100
    enough=coverage>=.9 and CRITICAL.issubset(mask)
    fit=dict(version='consumer-fit-v1',state='COMPARABLE' if enough else 'INSUFFICIENT_DATA',
             coverage=coverage,criteria=scores,mask=mask,
             missing=[k for k in WEIGHTS if k not in mask],
             score=round(sum(WEIGHTS[k]*scores[k] for k in mask)/sum(WEIGHTS[k] for k in mask),2) if enough else None,
             rank=None)
    if budget and not brief['min_price']<=known['price']<=brief['max_price']:
        fit.update(state='NOT_COMPARABLE',score=None,reason='OUTSIDE_PRICE_RANGE')
    if known.get('category') is not None and known['category']!=brief['category']:
        fit.update(state='NOT_COMPARABLE',score=None,reason='OUTSIDE_CATEGORY')
    econ_fields={'price':budget,'commission_percent':'commission_percent' in known,
                 'eligibility':review.get('eligibility_checked') is True,
                 'channel':review.get('channel_checked') is True}
    econ_ok=all(econ_fields.values())
    gross=int((Decimal(str(known['price']))*Decimal(str(known['commission_percent']))).quantize(Decimal('1'),rounding=ROUND_HALF_UP)) if econ_ok else None
    economics=dict(version='affiliate-economics-v1',state='COMPARABLE' if econ_ok else 'INSUFFICIENT_DATA',
        coverage=sum(econ_fields.values())/4,fields=econ_fields,gross_commission_cents=gross,
        net_contribution_cents=None,channel=review.get('channel') if econ_ok else None,
        note='Comissão bruta estimada condicional; não é lucro ou previsão de conversão.')
    if candidate.get('decision',{}).get('status')=='REJECTED':
        fit.update(state='NOT_COMPARABLE',score=None,rank=None,reason='CANDIDATE_REJECTED')
    return dict(fit=fit,economics=economics,effective_values={o['field']:known.get(o['field']) for o in candidate['observations']},coverage_version='evidence-coverage-v1',
        limitations=[o['field']+': '+str(observation_limitation(o,now)) for o in candidate['observations'] if not eligible(o,now)])


def compare(items,brief):
    evaluated=[(c,indicators(c,brief)) for c in items]
    for c,i in evaluated:
        if c['brief_hash']!=digest(brief):
            i['fit'].update(state='NOT_COMPARABLE',score=None,rank=None)
    good=[(c,i) for c,i in evaluated if i['fit']['state']=='COMPARABLE']
    common=set.intersection(*(set(i['fit']['mask']) for c,i in good)) if good else set()
    valid=CRITICAL.issubset(common) and sum(WEIGHTS[k] for k in common)>=90
    if valid:
        for c,i in good:
            i['fit']['comparison_mask']=sorted(common)
            i['fit']['comparison_coverage']=sum(WEIGHTS[k] for k in common)/100
            i['fit']['comparison_score']=round(sum(WEIGHTS[k]*i['fit']['criteria'][k] for k in common)/sum(WEIGHTS[k] for k in common),2)
        good.sort(key=lambda x:(-x[1]['fit']['comparison_score'],x[0]['id']))
        last=None;rank=0
        for pos,(c,i) in enumerate(good,1):
            value=i['fit']['comparison_score']
            if value!=last:rank=pos
            i['fit']['rank']=rank;last=value
    return [dict(candidate=c,indicators=i) for c,i in evaluated]
