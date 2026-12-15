(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  let config = null;
  let accessToken = null;
  let tokenExpiresAt = 0;
  const scopes = ["ics:campaigns:read"];
  const b64url = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replace(/\\+/g,"-").replace(/\\//g,"_").replace(/=+$/,"");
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
    const data=await api("/api/campaign-sources");
    $("source-count").textContent=data.product_sources.length;
    $("unresolved-count").textContent=data.identity_unresolved;
    $("catalog-count").textContent=data.catalog_promotions;
    $("schedule-count").textContent=data.schedule_sources.length;
    const body=$("sources"); body.replaceChildren();
    if(!data.product_sources.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="Nenhuma fonte importada ainda.";tr.append(td);body.append(tr);return;}
    for(const item of data.product_sources){
      const tr=document.createElement("tr");
      const values=[item.source_record_id||item.id||"—",item.marketplace||"—",item.product_name||"Identidade não confirmada",item.identity_status||"UNKNOWN",item.source_url||item.destination_url||"Planilha original"];
      values.forEach((value,index)=>{const td=document.createElement("td");td.textContent=String(value);if(index===3){const tag=document.createElement("span");tag.className="tag"+(value==="VERIFIED"?" verified":"");tag.textContent=value;td.replaceChildren(tag);}tr.append(td);});
      body.append(tr);
    }
  };
  const login = async () => {
    const discovery=await fetch(config.issuer.replace(/\\/$/,"")+"/.well-known/openid-configuration",{cache:"no-store"});
    if(!discovery.ok) throw new Error("Não foi possível obter a configuração do provedor de identidade.");
    const oidc=await discovery.json();
    if(oidc.issuer.replace(/\\/$/,"")!==config.issuer.replace(/\\/$/,"") || !oidc.authorization_endpoint || !oidc.token_endpoint) throw new Error("Metadados OIDC inválidos.");
    const verifier=random(48),state=random(24),nonce=random(24);
    sessionStorage.setItem("ics.pkce.verifier",verifier);
    sessionStorage.setItem("ics.pkce.state",state);
    sessionStorage.setItem("ics.pkce.nonce",nonce);
    sessionStorage.setItem("ics.pkce.token_endpoint",oidc.token_endpoint);
    sessionStorage.setItem("ics.pkce.issuer",config.issuer);
    const url=new URL(oidc.authorization_endpoint);
    url.search=new URLSearchParams({response_type:"code",client_id:config.client_id,redirect_uri:config.redirect_uri,scope:"openid profile "+scopes.join(" "),state,nonce,code_challenge:await digest(verifier),code_challenge_method:"S256"}).toString();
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
    ["ics.pkce.verifier","ics.pkce.state","ics.pkce.nonce","ics.pkce.token_endpoint","ics.pkce.issuer"].forEach(k=>sessionStorage.removeItem(k));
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