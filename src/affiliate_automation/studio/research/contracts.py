"""Commercial contracts adapted from Biblr research_contracts, 66677c5.

Only deterministic validation patterns are adapted, not Biblr State or schemas.
Evidence is data, never an instruction. UNKNOWN is represented by None.
"""
from datetime import datetime, timezone
import math
import re
from ..store import digest
from ..providers import https, marketplace_url
from ..marketplace_registry import research_marketplaces
from ..service import CATEGORIES

VERSION = 'ics.research.v1'
FIELDS = {'name','variant','category','external_id','price','commission_percent',
          'rating','review_count','available','seller','delivery','image','currency'}
WEIGHTS = {'need':40,'budget':30,'identity':20,'delivery':10}
CRITICAL = {'need','budget','identity'}


def text(value, limit=500):
    if not isinstance(value,str) or not value.strip() or len(value)>limit:
        raise ValueError('research_invalid_text')
    return value.strip()


def identifier(value):
    value=text(value,80)
    if not re.fullmatch(r'[A-Za-z0-9_-]+',value):raise ValueError('research_invalid_id')
    return value


def stamp(value):
    value=text(value,80)
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.tzinfo is None:raise ValueError('research_timestamp_requires_timezone')
    return parsed


def finite(value, maximum=1000000):
    if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=maximum:
        raise ValueError('research_invalid_number')
    return value


def brief(data):
    if data.get('currency','BRL')!='BRL':raise ValueError('research_currency_mismatch')
    result=dict(schema_version=VERSION,request_id=identifier(data['request_id']),
        need=text(data['need']),category=data['category'],audience=text(data.get('audience','Mulheres'),240),
        segment=data.get('segment','A/B'),min_price=finite(data.get('min_price',0)),
        max_price=finite(data['max_price']),currency='BRL',marketplaces=data['marketplaces'])
    if result['category'] not in CATEGORIES or result['segment'] not in ('A','B','C','A/B','B/C'):
        raise ValueError('research_invalid_segment_category')
    if result['min_price']>result['max_price']:raise ValueError('research_invalid_price_range')
    if (not isinstance(result['marketplaces'],list) or not result['marketplaces']
        or any(not isinstance(market, str) for market in result['marketplaces'])
        or len(set(result['marketplaces']))!=len(result['marketplaces'])
        or set(result['marketplaces'])-research_marketplaces()):raise ValueError('research_invalid_marketplaces')
    result['marketplaces']=sorted(result['marketplaces'])
    result['locality']=text(data.get('locality','Brasil'),120)
    return result


def seal(body):
    body={k:v for k,v in body.items() if k not in ('id','version','record_hash')}
    return body|{'record_hash':digest(body)}


def verify(record):
    if seal(record)['record_hash']!=record.get('record_hash'):raise ValueError('research_hash_mismatch')
    return record


def observation_metadata(*records):
    """Conservative metadata merge: extraction cannot extend or erase source limits."""
    deadlines=[];conflict=False
    for record in records:
        if record.get('valid_until') is not None:
            deadlines.append(stamp(record['valid_until']))
        if 'conflict' in record and type(record['conflict']) is not bool:
            raise ValueError('research_invalid_conflict')
        conflict=conflict or record.get('conflict',False)
    return dict(valid_until=min(deadlines).isoformat() if deadlines else None,
                conflict=conflict,validity_policy='research-validity-v1')


def observation(item, evidences):
    field=item['field']
    if field not in FIELDS:raise ValueError('research_unknown_field')
    evidence=verify(evidences[item['evidence_id']])
    quote=text(item['quote'],2000)
    if quote not in evidence['text']:raise ValueError('research_quote_not_in_evidence')
    value=item['value']
    if value is not None:
        if field in ('price','commission_percent','rating','review_count'):
            finite(value, {'commission_percent':100,'rating':5,'review_count':100000000}.get(field,1000000))
            if field=='review_count' and type(value) is not int:raise ValueError('research_integer_required')
            # Exact numeric token must be supported, not simply a substring of another value.
            tokens=re.findall(r'(?<![\w])\d+(?:[.,]\d+)?(?![\w])',quote)
            if not any(float(t.replace(',','.'))==value for t in tokens):raise ValueError('research_number_not_supported')
        elif field=='available':
            if type(value) is not bool:raise ValueError('research_invalid_availability')
            words=set(re.findall(r'\w+',quote.casefold()))
            positive=bool(words&{'true','sim','disponível'}) or 'em estoque' in quote.casefold()
            negative=bool(words&{'false','não','indisponível'}) or 'sem estoque' in quote.casefold()
            if (value and (not positive or negative)) or (not value and not negative):raise ValueError('research_availability_not_supported')
        else:
            value=text(value,240)
            if field not in ('category','image') and value.casefold() not in quote.casefold():
                raise ValueError('research_text_not_supported')
            if field=='category' and value not in CATEGORIES:raise ValueError('research_invalid_category')
            if field=='image':https(value)
            if field=='currency' and value!='BRL':raise ValueError('research_currency_mismatch')
    metadata=observation_metadata(evidence,item)
    return dict(field=field,value=value,evidence_id=evidence['id'],evidence_version=evidence['version'],
                evidence_hash=evidence['record_hash'],quote=quote,verified=False,confidence='UNVERIFIED',
                observed_at=evidence['observed_at'],method=evidence['method'],**metadata)


def observation_limitation(obs, now=None):
    if not obs or obs.get('value') is None:return 'UNKNOWN'
    if obs.get('verified') is not True:return 'UNVERIFIED'
    if obs.get('conflict'):return 'CONFLICT'
    if obs['field'] in ('price','commission_percent','available') and obs.get('method')=='search_snippet':
        return 'SNIPPET_NOT_CONFIRMATION'
    current=now or datetime.now(timezone.utc)
    at=stamp(obs['observed_at'])
    age=(current-at).total_seconds()
    ttl=21600 if obs['field']=='available' else 86400
    if obs.get('valid_until') and current>=stamp(obs['valid_until']):return 'EXPIRED'
    if age<0:return 'FUTURE_OBSERVATION'
    if age>ttl:return 'EXPIRED'
    return None


def eligible(obs, now=None):
    return observation_limitation(obs,now) is None
