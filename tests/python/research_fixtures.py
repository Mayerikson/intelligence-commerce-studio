"""Synthetic commercial material; never loaded into the operational catalog."""
from affiliate_automation.studio.store import now


def briefing(key='REQUEST-TEST'):
    return dict(request_id=key,need='Organização de cosméticos',category='Beleza e cuidados pessoais',
        audience='Mulheres — público fictício',segment='A/B',min_price=0,max_price=100,
        marketplaces=['Amazon','Mercado Livre'],locality='Brasil')


def material(key='REQUEST-TEST',count=2):
    sources=[];candidates=[]
    for i in range(count):
        market='Amazon' if i%2==0 else 'Mercado Livre'
        url='https://www.amazon.com.br/dp/TEST'+str(i) if market=='Amazon' else 'https://www.mercadolivre.com.br/p/TEST'+str(i)
        values={'name':'Organizador fictício','variant':'Variante teste',
            'external_id':'TEST'+str(i),'currency':'BRL','price':40+i*10,'commission_percent':10,
            'rating':4,'review_count':20,'available':True,'delivery':'Brasil'}
        body=' | '.join(k+'='+str(v) for k,v in values.items())
        sources.append(dict(marketplace=market,url=url,title='Fixture somente de homologação',excerpt=body,
                            observed_at=now(),limitation='Informações sintéticas sem validade comercial.'))
        obs=[dict(field=k,value=v,source_index=i,quote=k+'='+str(v)) for k,v in values.items()]
        candidates.append(dict(observations=obs))
    return dict(request_id=key,authorized=True,sources=sources,extraction=dict(candidates=candidates))


def review(candidate,**changes):
    result=dict(id=candidate['id'],version=candidate['version'],sources_checked=True,
        verified_fields=[o['field'] for o in candidate['observations']],note='Conferência sintética de cada campo e notas justificadas.',
        need_checked=True,identity_checked=True,need_score=90,identity_score=90,
        delivery_checked=True,delivery_score=80,eligibility_checked=True,channel_checked=True,channel='Instagram')
    return result|changes
