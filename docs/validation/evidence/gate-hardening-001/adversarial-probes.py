import sys,pathlib,tempfile,json,os,io
from unittest.mock import patch
root=pathlib.Path(sys.argv[1]);sys.path.insert(0,str(root/'src'))
from affiliate_automation.studio.providers import Settings,BraveSearch,OpenRouter
from affiliate_automation.studio.service import Studio
from affiliate_automation.studio.store import Store
from affiliate_automation.studio.research.workflow import Research
def offline(event,args):
 if event in ('socket.connect','socket.sendto','socket.getaddrinfo','urllib.Request'):raise RuntimeError('Real network forbidden in probes')
sys.addaudithook(offline)
results=[]
with patch.dict(os.environ,{'ICS_SEARCH_KEY':'SYNTHETIC_ONLY','ICS_SEARCH_ZERO_COST_CONFIRMED':'1','ICS_OPENROUTER_KEY':'SYNTHETIC_ONLY'}):
 with tempfile.TemporaryDirectory() as tmp:
  def store(name):return Store(pathlib.Path(tmp)/(name+'.sqlite3'))
  def response(req,**kw):
   body={'web':{'results':[]}} if 'brave.com' in req.full_url else dict(model='fixture/model:free',choices=[dict(message=dict(content='Public bounded output'))])
   r=io.BytesIO(json.dumps(body).encode());r.status=200;return r
  cfg=Settings(search_provider='brave',external_enabled=True)
  with patch('urllib.request.build_opener') as transport:
   transport.return_value.open.side_effect=response
   try:BraveSearch(cfg).search('probe');blocked=False
   except ValueError:blocked=True
   results.append(dict(case='Brave without research authorization',blocked=blocked,http_calls=transport.return_value.open.call_count))
  st=store('facade')
  try:
   with patch('urllib.request.build_opener') as transport:
    transport.return_value.open.side_effect=response
    try:OpenRouter(Settings(model='fixture/model:free',external_enabled=True),st).complete([dict(role='user',content='probe')]);blocked=False
    except ValueError:blocked=True
    results.append(dict(case='OpenRouter without inference authorization',blocked=blocked,http_calls=transport.return_value.open.call_count,quota_rows=len(st.db.execute('SELECT * FROM quota').fetchall())))
  finally:st.db.close()
  st=store('agent')
  class Search:
   name='injected_port';calls=0
   def search(self,q):self.calls+=1;return []
  try:
   search=Search();r=Studio(st,Settings(),search=search).research(dict(query='probe'))
   results.append(dict(case='Injected port with external_enabled=False',port_calls=search.calls,quota_rows=len(st.db.execute('SELECT * FROM quota').fetchall())))
  finally:st.db.close()
  st=store('cache')
  try:
   args=dict(model='fixture/model:free',external_enabled=True,cache_enabled=True)
   if 'inference_external_authorized' in Settings.__dataclass_fields__:args['inference_external_authorized']=True
   cfg=Settings(**args)
   with patch('urllib.request.build_opener') as transport:
    transport.return_value.open.side_effect=response;client=OpenRouter(cfg,st)
    for op in ('one','two'):client.complete([dict(role='user',content='private probe')],operation_id=op)
    results.append(dict(case='Inference cache with only global opt-in',http_calls=transport.return_value.open.call_count,cache_rows=st.db.execute('SELECT COUNT(*) FROM runtime_cache').fetchone()[0]))
  finally:st.db.close()
print(json.dumps(results,indent=2))
