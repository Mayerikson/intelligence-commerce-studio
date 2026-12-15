(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  let config = null;
  let accessToken = null;
  let tokenExpiresAt = 0;
  let selectedSource = null;
  const scopes = ["ics:campaigns:read","ics:campaigns:verify","ics:products:write","ics:products:read","ics:offers:read","ics:profitability:read","ics:profitability:write"];
  const b64url = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
  const random = (size=32) => { const bytes=new Uint8Array(size); crypto.getRandomValues(bytes); return b64url(bytes); };
  const digest = async (value) => b64url(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(value)));
  const showError = (message) => { $("error").hidden=false; $("error").textContent=message; };
  const api = async (path) => {
    if(!accessToken || Date.now() >= tokenExpiresAt) throw new Error("Sessão expirada. Entre novamente.");
    const response=await fetch(path,{headers:{Authorization:"Bearer "+accessToken,Accept:"application/json"},cache:"no-store"});
    if(!response.ok) throw new Error(response.status===401?"Sessão inválida. Entre novamente.":response.status===403?"Acesso não autorizado para este recurso.":"Falha ao consultar o ICS ("+response.status+").");
    return response.json();
  };
  const render = async () => {
    $("error").hidden=true;
    $("connection").textContent="Conectado";
    const [data,products,offers,profitability]=await Promise.all([
      api("/api/campaign-sources"),api("/api/products"),api("/api/offers"),api("/api/profitability")
    ]);
    const productNames=new Map(products.items.map(item=>[item.id,item.name]));
    const ranking=$("ranking");ranking.replaceChildren();
    const ranked=offers.items.map(item=>({offer:item,score:item.score||{}}))
      .sort((a,b)=>(b.score.points??-1)-(a.score.points??-1));
    if(!ranked.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="Nenhuma oferta cadastrada para avaliação.";tr.append(td);ranking.append(tr);
    }else{
      for(const row of ranked){
        const tr=document.createElement("tr"),score=row.score;
        const values=[
          productNames.get(row.offer.product_id)||row.offer.product_id||"Produto sem identificação",
          row.offer.marketplace||"—",
          score.points===null||score.points===undefined?"Dados insuficientes":Number(score.points).toFixed(1)+"/100",
          Number.isFinite(score.coverage)?Math.round(score.coverage*100)+"%":"—",
          score.classification||"Sem classificação"
        ];
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
        ranking.append(tr);
      }
    }
    const offerSelect=$("profit-offer"),previousOffer=offerSelect.value;
    offerSelect.replaceChildren();
    const emptyOption=document.createElement("option");emptyOption.value="";emptyOption.textContent="Selecione uma oferta";offerSelect.append(emptyOption);
    for(const offer of offers.items){
      const option=document.createElement("option");option.value=offer.id;
      option.textContent=(productNames.get(offer.product_id)||offer.product_id)+" · "+offer.marketplace+" · v"+offer.version;
      option.dataset.version=String(offer.version);offerSelect.append(option);
    }
    if(offers.items.some(item=>item.id===previousOffer))offerSelect.value=previousOffer;
    const history=$("profitability-history");history.replaceChildren();
    if(!profitability.items.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="Nenhuma simulação registrada.";tr.append(td);history.append(tr);
    }else{
      for(const item of profitability.items.slice().reverse()){
        const estimate=item.estimate||{},money=value=>new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format((value||0)/100);
        const tr=document.createElement("tr");
        const vals=[item.offer_id,money(estimate.estimated_gross_commission_cents),money(estimate.estimated_operating_costs_cents),money(estimate.estimated_net_contribution_cents),estimate.estimated_contribution_margin_percent===null?"—":estimate.estimated_contribution_margin_percent+"%"];
        vals.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});history.append(tr);
      }
    }
    $("source-count").textContent=data.product_sources.length;
    $("unresolved-count").textContent=data.identity_unresolved;
    $("catalog-count").textContent=data.catalog_promotions;
    $("schedule-count").textContent=data.schedule_sources.length;
    const body=$("sources"); body.replaceChildren();
    if(!data.product_sources.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhuma fonte importada ainda.";tr.append(td);body.append(tr);return;}
    for(const item of data.product_sources){
      const tr=document.createElement("tr");
      const sourceId=item.id||item.source_record_id||"";
      const values=[sourceId||"—",item.marketplace||"—",item.verified_product_name||item.product_name||item.title||"Identidade não confirmada",item.identity_status||"UNRESOLVED",item.source_url||item.destination_url||item.affiliate_url||"Planilha original"];
      values.forEach((value,index)=>{const td=document.createElement("td");td.textContent=String(value);if(index===3){const tag=document.createElement("span");tag.className="tag"+(value==="VERIFIED"?" verified":"");tag.textContent=value;td.replaceChildren(tag);}tr.append(td);});
      const action=document.createElement("td");
      if(sourceId && item.identity_status!=="VERIFIED"){
        const button=document.createElement("button");button.type="button";button.className="button secondary";button.textContent="Conferir anúncio";
        button.addEventListener("click",()=>openVerification(item));action.append(button);
      }else if(item.identity_status==="VERIFIED" && !item.catalog_candidate_created){
        const button=document.createElement("button");button.type="button";button.className="button secondary";button.textContent="Criar candidato";
        button.addEventListener("click",()=>openCandidate(item));action.append(button);
      }else if(item.catalog_candidate_created){action.textContent="Candidato criado · não aprovado";}
      else{action.textContent="ID indisponível";}
      tr.append(action);body.append(tr);
    }
  };
  const openVerification = (item) => {
    selectedSource=item;
    $("selected-source").textContent="Registro: "+(item.id||item.source_record_id)+" · "+(item.marketplace||"Marketplace não identificado");
    const form=$("verify-form");
    form.elements.product_name.value=item.verified_product_name||item.product_name||item.title||"";
    form.elements.destination_url.value=item.destination_url||item.source_url||"";
    form.elements.observed_at.value=new Date().toISOString().slice(0,19)+"Z";
    form.elements.fact.value="";
    form.elements.limitation.value="";
    $("source-dialog").showModal();
  };
  const openCandidate = (item) => {
    selectedSource=item;
    $("candidate-source").textContent="Produto verificado: "+(item.verified_product_name||item.product_name||item.id);
    $("candidate-form").elements.audience.value="";
    $("candidate-dialog").showModal();
  };
  $("close-candidate").addEventListener("click",()=>$("candidate-dialog").close());
  $("candidate-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    if(!selectedSource)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    button.disabled=true;
    try{
      const payload=Object.fromEntries(new FormData(form).entries());
      payload.version=selectedSource.version;
      const sourceId=selectedSource.id||selectedSource.source_record_id;
      const response=await fetch("/api/campaign-sources/"+encodeURIComponent(sourceId)+"/candidate",{method:"POST",headers:{Authorization:"Bearer "+accessToken,"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(payload),cache:"no-store"});
      if(!response.ok){const result=await response.json().catch(()=>({}));throw new Error(response.status===409?"O registro foi alterado. Atualize a lista antes de tentar novamente.":result.error||"Não foi possível criar o candidato ("+response.status+").");}
      $("candidate-dialog").close();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("profitability-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const selected=form.elements.offer_id.selectedOptions[0];
    if(!selected||!selected.value)return;
    const toCents=name=>{const value=Number(form.elements[name].value);if(!Number.isFinite(value)||value<0)throw new Error("Informe custos válidos e não negativos.");return Math.round(value*100);};
    button.disabled=true;
    try{
      const payload={offer_id:selected.value,offer_version:Number(selected.dataset.version),production_cost_cents:toCents("production_cost"),promotion_cost_cents:toCents("promotion_cost"),other_operating_cost_cents:toCents("other_cost")};
      const response=await fetch("/api/profitability",{method:"POST",headers:{Authorization:"Bearer "+accessToken,"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(payload),cache:"no-store"});
      const result=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(result.error||"Não foi possível calcular o cenário ("+response.status+").");
      const estimate=result.analysis.estimate;
      const money=value=>new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format(value/100);
      const panel=$("profitability-result");panel.hidden=false;panel.textContent="Contribuição estimada: "+money(estimate.estimated_net_contribution_cents)+" · Margem sobre a comissão: "+(estimate.estimated_contribution_margin_percent===null?"não definida":estimate.estimated_contribution_margin_percent+"%")+". Não é pagamento confirmado.";
      await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("close-dialog").addEventListener("click",()=>$("source-dialog").close());
  $("verify-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    if(!selectedSource)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    button.disabled=true;
    try{
      const payload=Object.fromEntries(new FormData(form).entries());
      payload.version=selectedSource.version;
      const sourceId=selectedSource.id||selectedSource.source_record_id;
      const response=await fetch("/api/campaign-sources/"+encodeURIComponent(sourceId)+"/verify",{method:"POST",headers:{Authorization:"Bearer "+accessToken,"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(payload),cache:"no-store"});
      if(!response.ok){const result=await response.json().catch(()=>({}));throw new Error(response.status===409?"O registro foi alterado. Atualize a lista antes de tentar novamente.":result.error||"Não foi possível registrar a verificação ("+response.status+").");}
      $("source-dialog").close();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  const login = async () => {
    const discovery=await fetch((config.issuer.endsWith("/")?config.issuer.slice(0,-1):config.issuer)+"/.well-known/openid-configuration",{cache:"no-store"});
    if(!discovery.ok) throw new Error("Não foi possível obter a configuração do provedor de identidade.");
    const oidc=await discovery.json();
    if(oidc.issuer.replace(/\\/$/,"")!==config.issuer.replace(/\\/$/,"") || !oidc.authorization_endpoint || !oidc.token_endpoint) throw new Error("Metadados OIDC inválidos.");
    const verifier=random(48),state=random(24);
    sessionStorage.setItem("ics.pkce.verifier",verifier);
    sessionStorage.setItem("ics.pkce.state",state);
    sessionStorage.setItem("ics.pkce.token_endpoint",oidc.token_endpoint);
    sessionStorage.setItem("ics.pkce.issuer",config.issuer);
    const url=new URL(oidc.authorization_endpoint);
    url.search=new URLSearchParams({response_type:"code",client_id:config.client_id,redirect_uri:config.redirect_uri,scope:scopes.join(" "),state,code_challenge:await digest(verifier),code_challenge_method:"S256"}).toString();
    location.assign(url.toString());
  };
  const callback = async () => {
    const params=new URLSearchParams(location.search),code=params.get("code"),state=params.get("state");
    if(!code) return false;
    const expected=sessionStorage.getItem("ics.pkce.state"),verifier=sessionStorage.getItem("ics.pkce.verifier"),endpoint=sessionStorage.getItem("ics.pkce.token_endpoint");
    if(!expected || state!==expected || !verifier || !endpoint) throw new Error("Resposta de autenticação inválida. Tente entrar novamente.");
    const response=await fetch(endpoint,{method:"POST",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:new URLSearchParams({grant_type:"authorization_code",client_id:config.client_id,code,redirect_uri:config.redirect_uri,code_verifier:verifier})});
    if(!response.ok) throw new Error("O provedor recusou a autenticação. Verifique a configuração do aplicativo OIDC.");
    const token=await response.json();
    if(typeof token.access_token!=="string" || !Number.isFinite(token.expires_in)) throw new Error("Resposta de token inválida.");
    accessToken=token.access_token; tokenExpiresAt=Date.now()+Math.max(0,token.expires_in-30)*1000;
    ["ics.pkce.verifier","ics.pkce.state","ics.pkce.token_endpoint","ics.pkce.issuer"].forEach(k=>sessionStorage.removeItem(k));
    history.replaceState(null,"",config.redirect_uri);
    return true;
  };
  const start = async () => {
    const response=await fetch("/app-config",{cache:"no-store"});
    if(!response.ok) throw new Error("Aplicativo não configurado para autenticação OIDC.");
    config=await response.json();
    if(!config.issuer || !config.client_id || !config.redirect_uri) throw new Error("Configuração OIDC incompleta. O administrador precisa configurar o cliente público.");
    $("signin").disabled=false; $("signin").textContent="Entrar com acesso seguro";
    $("login-status").textContent="Identidade configurada. Acesso restrito ao proprietário.";
    if(await callback()){
      $("login").hidden=true; $("workspace").hidden=false; $("signout").hidden=false;
      await render();
    }
  };
  $("signin").addEventListener("click",()=>login().catch(e=>$("login-status").textContent=e.message));
  $("refresh").addEventListener("click",()=>render().catch(e=>showError(e.message)));
  $("signout").addEventListener("click",()=>{accessToken=null;tokenExpiresAt=0;location.replace("/app");});
  start().catch(e=>{$("signin").disabled=true;$("login-status").textContent=e.message;});
})();