(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  let config = null;
  let accessToken = null;
  let tokenExpiresAt = 0;
  let selectedSource = null;
  let selectedContent = null;
  let selectedPiAssessment = null;
  let selectedProduct = null;
  let selectedPackage = null;
  let selectedCampaign = null;
  let pendingProductImport = null;
  let ownerProducts = [];
  let ownerOffers = [];
  let ownerContents = [];
  let ownerPackages = [];
  let ownerAssessments = [];
  let ownerCampaigns = [];
  let ownerResults = [];
  let ownerReconciliations = [];
  let ownerPublications = [];
  let ownerOpenPostDrafts = [];
  let ownerVoices = [];
  let ownerVoiceAssignments = [];
  let productEvidenceIntake = null;
  let selectedVoiceId = null;
  const voiceExecutionBoundary = "provider_dispatch: NOT_PERFORMED; generation: DISABLED";
  const scopes = ["openid","ics:read","ics:campaigns:read","ics:campaigns:verify","ics:campaigns:write","ics:campaigns:approve","ics:campaigns:export","ics:campaigns:import","ics:products:write","ics:products:approve","ics:products:read","ics:offers:read","ics:offers:write","ics:profitability:read","ics:profitability:write","ics:product-intelligence:read","ics:product-intelligence:write","ics:product-intelligence:approve","ics:research:run","ics:market-intelligence:read","ics:market-intelligence:import","ics:content:read","ics:content:write","ics:content:generate","ics:content:approve","ics:results:read","ics:results:import","ics:reconciliation:read","ics:reconciliation:write","ics:publications:read","ics:publications:write","ics:dashboard:read","ics:audit:read","ics:voices:read","ics:voices:write","ics:voices:evaluate","ics:voices:approve","ics:voices:activate"];
  const b64url = (bytes) => btoa(String.fromCharCode(...new Uint8Array(bytes))).replaceAll("+","-").replaceAll("/","_").replace(/=+$/,"");
  const random = (size=32) => { const bytes=new Uint8Array(size); crypto.getRandomValues(bytes); return b64url(bytes); };
  const digest = async (value) => b64url(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(value)));
  const showError = (message) => { $("error").hidden=false; $("error").textContent=message; };
  let piProducts = [];
  let piOffers = [];
  const selectedValues = (select) => Array.from(select.selectedOptions).map(option=>option.value).filter(Boolean);
  const evidenceForOffer = (offerId) => {
    const offer=piOffers.find(item=>item.id===offerId);
    if(!offer)return {offer:null,product:null,records:[],byId:new Map()};
    const product=piProducts.find(item=>item.id===offer.product_id);
    if(!product)return {offer,product:null,records:[],byId:new Map()};
    const records=[];
    for(const [scope,entity] of [["P",product],["O",offer]]){
      (entity.evidence||[]).forEach((item,index)=>{
        const id=scope+"-"+entity.id+"-"+(index+1);
        records.push({id,item});
      });
    }
    return {offer,product,records,byId:new Map(records.map(row=>[row.id,row.item]))};
  };
  const setEvidenceOptions = (selectId, records, multiple=false) => {
    const select=$(selectId),previous=multiple?selectedValues(select):select.value;
    select.replaceChildren();
    if(!multiple){
      const option=document.createElement("option");option.value="";option.textContent="UNKNOWN / não selecionado";select.append(option);
    }
    for(const row of records){
      const option=document.createElement("option");option.value=row.id;
      option.textContent=row.id+" · "+(row.item.observed_at||"data UNKNOWN")+" · "+String(row.item.fact||"").slice(0,100);
      select.append(option);
    }
    if(multiple && previous.length){
      for(const option of select.options)option.selected=previous.includes(option.value);
    }else if(!multiple && previous)select.value=previous;
  };
  const updatePiAudienceEvidenceControls = () => {
    const form=$("pi-form");
    const documented=form.elements.audience_fit_status.value==="documented";
    for(const name of ["audience_target_segment","audience_main_customer_problem","audience_purchase_context","audience_demo_concept","audience_differentiation","audience_note"]){
      const field=form.elements[name];
      field.disabled=!documented;
      if(!documented)field.value="";
    }
    const evidence=$("pi-audience-evidence");
    evidence.disabled=!documented;
    if(!documented)for(const option of evidence.options)option.selected=false;
  };
  const piRiskFields=[
    ["seller_identity","seller"],["fulfillment_shipping","fulfillment"],
    ["return_policy","returns"],["product_quality","quality"],["marketplace_fees","fees"]
  ];
  const updatePiRiskEvidenceControls = () => {
    for(const [factor,prefix] of piRiskFields){
      const status=$("pi-form").elements["risk_"+prefix+"_status"].value;
      const select=$("pi-risk-"+prefix+"-evidence");
      select.disabled=status!=="documented";
      if(status!=="documented")for(const option of select.options)option.selected=false;
    }
  };
  const populatePiEvidence = () => {
    const offerId=$("pi-offer").value,context=evidenceForOffer(offerId),records=context.records;
    for(const id of [
      "pi-eligibility-evidence","pi-commission-evidence","pi-media-evidence",
      "pi-criterion-evidence-1","pi-criterion-evidence-2","pi-criterion-evidence-3",
      "pi-risk-seller-evidence","pi-risk-fulfillment-evidence","pi-risk-returns-evidence",
      "pi-risk-quality-evidence","pi-risk-fees-evidence","pi-audience-evidence"
    ])setEvidenceOptions(id,records,true);
    setEvidenceOptions("pi-price-evidence",context.offer&&context.offer.price!=null?records:[]);
    setEvidenceOptions("pi-review-evidence",context.offer&&context.offer.rating!=null?records:[]);
    updatePiAudienceEvidenceControls();
    updatePiRiskEvidenceControls();
  };
  const renderPiHistory = (items) => {
    const body=$("pi-history");body.replaceChildren();
    if(!items.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=7;td.className="empty";td.textContent="Nenhuma avaliação Product Intelligence registrada.";tr.append(td);body.append(tr);return;}
    for(const item of items){
      const assessment=item.assessment||{},tr=document.createElement("tr");
      const status=item.stale?"OBSOLETA":item.approval_current?"APROVADA":"AGUARDA APROVAÇÃO";
      const values=[item.product_id,item.offer_id,String(assessment.decision||"UNKNOWN").toUpperCase(),assessment.score??"UNKNOWN",assessment.coverage??"UNKNOWN",status];
      values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
      const action=document.createElement("td");
      if(!item.stale && assessment.decision==="shortlist" && !item.approval_current){
        const button=document.createElement("button");button.type="button";button.className="button primary";button.textContent="Aprovar";
        button.addEventListener("click",()=>openPiApproval(item));action.append(button);
      }else if(item.approval_current){action.textContent="Aprovação vinculada à versão";}
      else{action.textContent="Sem aprovação disponível";}
      tr.append(action);body.append(tr);
    }
  };
  const renderPiComparison = (groups) => {
    const body=$("pi-comparison");body.replaceChildren();
    const rows=groups.flatMap(group=>group.offers.map(offer=>({group,offer})));
    if(!rows.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=11;td.className="empty";td.textContent="Nenhuma oferta cadastrada para comparação.";tr.append(td);body.append(tr);return;}
    const money=value=>value===null||value===undefined?"UNKNOWN":new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format(value);
    const moneyCents=value=>value===null||value===undefined?"UNKNOWN":new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format(value/100);
    for(const {group,offer} of rows){
      const tr=document.createElement("tr");
      const scenario=offer.contribution_scenario;
      const coverage=group.contribution_comparison_status==="SCENARIO_COMPARABLE"?"Completa":group.contribution_comparison_status==="SCENARIO_SINGLE_OFFER"?"Oferta única":"Incompleta — sem ranking";
      const values=[group.product_name,offer.marketplace||"UNKNOWN",money(offer.price_brl),offer.price_rank===null?"UNKNOWN":"#"+offer.price_rank,offer.commission_percent===null||offer.commission_percent===undefined?"UNKNOWN":String(offer.commission_percent)+"%",offer.commission_rank===null?"UNKNOWN":"#"+offer.commission_rank,offer.available===true?"Disponível":offer.available===false?"Indisponível":"UNKNOWN",offer.affiliate_link_validated?"Validado":"Pendente",scenario?moneyCents(scenario.estimated_net_contribution_cents):"Sem cenário atual",offer.contribution_rank===null||offer.contribution_rank===undefined?"UNKNOWN":"#"+offer.contribution_rank,coverage];
      values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
      body.append(tr);
    }
  };
  const renderPiReadiness = (items) => {
    const body=$("pi-readiness");body.replaceChildren();
    if(!items.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhum produto/oferta cadastrado para Product Intelligence.";tr.append(td);body.append(tr);return;}
    const gapLabels={
      AUDIENCE_FIT_EVIDENCE_UNKNOWN:"Público/problema sem evidência",
      SELLER_IDENTITY_EVIDENCE_UNKNOWN:"Identidade do vendedor sem evidência",
      FULFILLMENT_SHIPPING_EVIDENCE_UNKNOWN:"Entrega/frete sem evidência",
      RETURN_POLICY_EVIDENCE_UNKNOWN:"Devolução sem evidência",
      PRODUCT_QUALITY_EVIDENCE_UNKNOWN:"Qualidade sem evidência",
      MARKETPLACE_FEES_EVIDENCE_UNKNOWN:"Taxas do marketplace sem evidência"
    };
    for(const item of items){
      const tr=document.createElement("tr");
      const next=item.readiness==="READY_FOR_CONTENT_REVIEW"?"Pronto para revisão de conteúdo":item.gaps.includes("PI_ASSESSMENT_NOT_CREATED")?"Criar avaliação Product Intelligence":item.gaps.includes("PI_ASSESSMENT_STALE")?"Reavaliar após alteração":item.audience_fit_status==="UNKNOWN"?"Documentar público e problema com fonte":item.risk_review_status==="INCOMPLETE"?"Documentar vendedor, entrega, devoluções, qualidade e taxas":item.gaps.includes("PRODUCT_OWNER_APPROVAL_REQUIRED")?"Revisar e aprovar cadastro do produto":"Completar evidências e dados";
      const evidenceSummary=String(item.evidence_count)+" ("+item.product_evidence_count+" produto / "+item.offer_evidence_count+" oferta) · última observação: "+(item.latest_evidence_observed_at||"UNKNOWN");
      const assessmentSummary=(item.assessment_decision||"Ainda não avaliado")+" · avaliações: "+String(item.assessment_count||0)+" · público: "+(item.audience_fit_status||"NOT_REVIEWED")+" · riscos: "+(item.risk_review_status||"NOT_REVIEWED");
      const gaps=item.gaps.map(value=>gapLabels[value]||value);
      const values=[item.product_name,item.marketplace||"Marketplace UNKNOWN",evidenceSummary,assessmentSummary,gaps.length?gaps.join(", "):"Nenhuma",next];
      values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
      body.append(tr);
    }
  };
  const api = async (path) => {
    if(!accessToken || Date.now() >= tokenExpiresAt) throw new Error("Sessão expirada. Entre novamente.");
    const response=await fetch(path,{headers:{Authorization:"Bearer "+accessToken,Accept:"application/json"},cache:"no-store"});
    if(!response.ok) throw new Error(response.status===401?"Sessão inválida. Entre novamente.":response.status===403?"Acesso não autorizado para este recurso.":"Falha ao consultar o ICS ("+response.status+").");
    return response.json();
  };
  const apiWrite = async (path, method, payload, extraHeaders={}) => {
    if(!accessToken || Date.now() >= tokenExpiresAt) throw new Error("Sessão expirada. Entre novamente.");
    const headers={Authorization:"Bearer "+accessToken,"Content-Type":"application/json",Accept:"application/json",...extraHeaders};
    const response=await fetch(path,{method,headers,body:JSON.stringify(payload),cache:"no-store"});
    const result=await response.json().catch(()=>({}));
    if(!response.ok) throw new Error(result.detail|| (result.error==="invalid_request"?"Dados inválidos ou incompatíveis com as regras do ICS. Revise os campos e as evidências.":result.error)||"Falha ao salvar no ICS ("+response.status+").");
    return result;
  };
  const renderProductEvidenceObservations = async (sourceId) => {
    const body=$("product-evidence-observations");
    body.replaceChildren();
    if(!sourceId){
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=7;td.className="empty";td.textContent="Selecione uma oferta para consultar evidências.";tr.append(td);body.append(tr);return;
    }
    try{
      const result=await api("/api/product-evidence-intake/"+encodeURIComponent(sourceId)+"/evidence");
      if(!result.observations?.length){
        const tr=document.createElement("tr"),td=document.createElement("td");
        td.colSpan=7;td.className="empty";td.textContent="Nenhuma evidência registrada para esta oferta.";tr.append(td);body.append(tr);
      }else{
        for(const item of result.observations){
          const tr=document.createElement("tr");
          const values=[item.field_name,item.source_type,item.observed_at,item.valid_until,item.verification_status,item.conflict_status];
          values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value??"UNKNOWN");tr.append(td);});
          const reviewCell=document.createElement("td");
          if(item.review){
            const decisionLine=document.createElement("strong");
            decisionLine.textContent=item.review.decision+" · "+String(item.review.reviewed_at||"");
            const reviewerNote=document.createElement("p");
            reviewerNote.textContent=String(item.review.reviewer_note||"Sem justificativa registrada.");
            const reviewerRef=document.createElement("small");
            reviewerRef.textContent=String(item.review.reviewer_ref||"Revisor não identificado");
            reviewCell.append(decisionLine,reviewerNote,reviewerRef);
          }else{
            const evidenceDetails=document.createElement("details");
            const evidenceSummary=document.createElement("summary");
            evidenceSummary.textContent="Conferir evidência original";
            const evidenceContent=document.createElement("pre");
            evidenceContent.textContent=[
              "Evidência: "+String(item.evidence_id||"UNKNOWN"),
              "Campo: "+String(item.field_name||"UNKNOWN"),
              "Fonte: "+String(item.source_url||"UNKNOWN"),
              "Fato observado: "+String(item.fact||"UNKNOWN"),
              "Limitação: "+String(item.limitation||"UNKNOWN"),
              "Observado em: "+String(item.observed_at||"UNKNOWN"),
              "Válido até: "+String(item.valid_until||"UNKNOWN"),
              "SHA-256: "+String(item.payload_sha256||"UNKNOWN")
            ].join("\n");
            evidenceDetails.append(evidenceSummary,evidenceContent);
            reviewCell.append(evidenceDetails);
            const decision=document.createElement("select");
            const canVerify=item.verification_status==="SUBMITTED_UNVERIFIED"
              && item.freshness_status==="CURRENT"
              && item.conflict_status==="NO_CONFLICT_DETECTED";
            const choices=canVerify
              ?[["VERIFIED","Verificar"],["REJECTED","Rejeitar"]]
              :[["REJECTED","Rejeitar"]];
            choices.forEach(([value,label])=>{
              const option=document.createElement("option");option.value=value;option.textContent=label;decision.append(option);
            });
            const note=document.createElement("textarea");
            note.maxLength=1000;note.required=true;note.placeholder="Justificativa da revisão humana";note.setAttribute("aria-label","Justificativa da revisão humana");
            const confirmLabel=document.createElement("label");
            const confirm=document.createElement("input");confirm.type="checkbox";confirm.setAttribute("aria-label","Confirmo que revisei a fonte e o conteúdo");
            confirmLabel.append(confirm,document.createTextNode(" Confirmo que revisei a fonte e o conteúdo."));
            const reviewButton=document.createElement("button");
            reviewButton.type="button";reviewButton.className="button secondary";reviewButton.textContent="Registrar decisão";
            reviewButton.addEventListener("click",async()=>{
              if(!confirm.checked||!note.value.trim()){
                $("product-evidence-action-status").textContent="Marque a confirmação e informe a justificativa da revisão.";
                return;
              }
              reviewButton.disabled=true;
              try{
                await apiWrite("/api/product-evidence-intake/"+encodeURIComponent(sourceId)+"/evidence/"+encodeURIComponent(item.evidence_id)+"/review","POST",{
                  decision:decision.value,evidence_sha256:item.payload_sha256,
                  reviewer_note:note.value.trim(),confirm:true
                });
                $("product-evidence-action-status").textContent="Decisão humana registrada. O catálogo não foi promovido.";
                await renderProductEvidenceObservations(sourceId);
                await render();
              }catch(error){
                $("product-evidence-action-status").textContent="Revisão não registrada: "+error.message;
                reviewButton.disabled=false;
              }
            });
            decision.setAttribute("aria-label","Decisão da revisão humana");
            reviewCell.append(decision,note,confirmLabel,reviewButton);
          }
          tr.append(reviewCell);
          body.append(tr);
        }
      }
      const pending=result.observations.filter(item=>!item.review).length;
      $("product-evidence-action-status").textContent=result.count+" evidência(s): "+pending+" aguardando decisão humana; nenhuma promoção de catálogo foi realizada.";
    }catch(error){
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=7;td.className="empty";td.textContent="Consulta indisponível: "+error.message;tr.append(td);body.append(tr);
    }
  };
  const renderVoices = (items) => {
    ownerVoices=Array.isArray(items)?items:[];
    const body=$("voice-profile-list");body.replaceChildren();
    const select=$("voice-selected"),previous=selectedVoiceId||select.value;
    select.replaceChildren();
    const empty=document.createElement("option");empty.value="";empty.textContent="Selecione um perfil";select.append(empty);
    for(const item of ownerVoices){
      const tr=document.createElement("tr");
      [item.id,item.provider_id,item.model_id+" / "+item.voice_id,item.intended_role,item.status].forEach(value=>{const td=document.createElement("td");td.textContent=String(value??"");tr.append(td);});
      body.append(tr);
      const option=document.createElement("option");option.value=item.id;option.textContent=item.id+" · "+item.provider_id+" · "+item.status;select.append(option);
    }
    if(!ownerVoices.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="Nenhum perfil cadastrado.";tr.append(td);body.append(tr);}
    for(const id of ["voice-compare-a","voice-compare-b"]){
      const compare=$(id),chosen=compare.value;compare.replaceChildren();
      const placeholder=document.createElement("option");placeholder.value="";placeholder.textContent="Selecione";compare.append(placeholder);
      for(const item of ownerVoices){const option=document.createElement("option");option.value=item.id;option.textContent=item.id+" · "+item.status;compare.append(option);}
      if(ownerVoices.some(item=>item.id===chosen))compare.value=chosen;
    }
    if(ownerVoices.some(item=>item.id===previous))select.value=previous;
    selectedVoiceId=select.value||null;
    const profile=ownerVoices.find(item=>item.id===selectedVoiceId);
    $("voice-profile-status").textContent=profile
      ? "Estado: "+profile.status+" · "+profile.provider_id+" · "+profile.model_id+" · "+profile.intended_role+
        " · direitos: "+(profile.rights?.confirmed?"confirmados":"pendentes")+
        " · avaliação: "+(profile.evaluation?"registrada":"pendente")+
        " · geração: DESATIVADA"
      : "Selecione um perfil para consultar seu estado e registrar evidências.";
    for(const id of ["voice-evaluation-form","voice-rights-form","voice-provenance-form","voice-data-form","voice-approve","voice-activate","voice-revoke"])$(id).disabled=!profile;
    renderVoiceComparison();
  };
  const renderVoiceComparison = () => {
    const left=$("voice-compare-a").value,right=$("voice-compare-b").value;
    const a=ownerVoices.find(item=>item.id===left),b=ownerVoices.find(item=>item.id===right);
    const body=$("voice-compare-results");body.replaceChildren();
    const addRow=(label,av,bv)=>{
      const tr=document.createElement("tr");
      [label,av??"Não informado",bv??"Não informado"].forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
      body.append(tr);
    };
    if(!a||!b||a.id===b.id){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=3;td.className="empty";td.textContent=a&&b?"Escolha dois candidatos diferentes.":"Aguardando seleção de dois candidatos.";tr.append(td);body.append(tr);
      $("voice-compare-status").textContent=a&&b?"A comparação exige dois perfis distintos.":"Selecione dois candidatos distintos para comparar.";
      $("voice-compare-title-a").textContent="Candidato A";$("voice-compare-title-b").textContent="Candidato B";return;
    }
    $("voice-compare-title-a").textContent=a.id;$("voice-compare-title-b").textContent=b.id;
    const scores=["pronunciation","naturalness","prosody","clarity","warmth","brand_fit"];
    const labels={pronunciation:"Pronúncia",naturalness:"Naturalidade",prosody:"Prosódia",clarity:"Clareza",warmth:"Acolhimento",brand_fit:"Aderência à marca"};
    const av=a.evaluation?.scores||{},bv=b.evaluation?.scores||{};
    const joined=(...values)=>values.filter(value=>typeof value==="string"&&value.trim()).join(" / ")||"Não informado";
    addRow("Provedor / modelo / voz",joined(a.provider_id,a.model_id,a.voice_id),joined(b.provider_id,b.model_id,b.voice_id));
    addRow("Idioma / função",joined(a.language,a.intended_role),joined(b.language,b.intended_role));
    const rightsState=(profile)=>profile.rights?.confirmed===true?"confirmados":profile.rights?.confirmed===false?"não confirmado":"não informado";
    addRow("Estado / direitos",joined(a.status,rightsState(a)),joined(b.status,rightsState(b)));
    const rightsReviewer=(profile)=>joined(profile.rights?.reviewer,profile.rights?.reviewed_at);
    const processing=(profile)=>!profile.data_processing?.required?"não aplicável":profile.data_processing.accepted?joined("aceito",profile.data_processing.service_tier):"pendente";
    const license=(profile)=>profile.provider_kind!=="local"?"não aplicável a provedor remoto":profile.model_provenance?joined(profile.model_provenance.license_evidence_ref,profile.model_provenance.commercial_use_confirmed?"uso comercial confirmado":"uso comercial pendente"):"proveniência/licença pendente";
    addRow("Evidência de direitos",a.rights?.evidence_ref,b.rights?.evidence_ref);
    addRow("Revisor de direitos / data",rightsReviewer(a),rightsReviewer(b));
    addRow("Processamento remoto",processing(a),processing(b));
    addRow("Proveniência do modelo",a.model_provenance?.source_ref,b.model_provenance?.source_ref);
    addRow("Licença / uso comercial",license(a),license(b));
    addRow("SHA-256 do modelo",a.model_provenance?.model_sha256,b.model_provenance?.model_sha256);
    addRow("SHA-256 da configuração",a.model_provenance?.config_sha256,b.model_provenance?.config_sha256);
    for(const key of scores)addRow(labels[key],av[key]===undefined?"Sem avaliação":av[key]+"/5",bv[key]===undefined?"Sem avaliação":bv[key]+"/5");
    const avg=(obj)=>scores.every(key=>Number.isInteger(obj[key]))?(scores.reduce((sum,key)=>sum+obj[key],0)/scores.length).toFixed(2)+"/5":"Não calculável";
    addRow("Média descritiva das notas",avg(av),avg(bv));
    addRow("Revisor",a.evaluation?.reviewer,b.evaluation?.reviewer);
    addRow("SHA-256 da amostra",a.evaluation?.sample_sha256,b.evaluation?.sample_sha256);
    addRow("SHA-256 do texto",a.evaluation?.text_sha256,b.evaluation?.text_sha256);
    addRow("Data da avaliação",a.evaluation?.reviewed_at,b.evaluation?.reviewed_at);
    $("voice-compare-status").textContent="Comparação de metadados concluída. A média é apenas descritiva; não substitui escuta humana nem decisão do proprietário.";
  };
  const renderVoiceAssignments = (items) => {
    ownerVoiceAssignments=Array.isArray(items)?items:[];
    const body=$("voice-assignment-list");body.replaceChildren();
    if(!ownerVoiceAssignments.length){const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="Nenhuma voz atribuída.";tr.append(td);body.append(tr);}
    for(const item of ownerVoiceAssignments){
      const tr=document.createElement("tr");
      [item.role,item.profile_id,item.provider_id||"UNKNOWN",item.assignment_state,item.selected_at||"UNKNOWN"].forEach(value=>{const td=document.createElement("td");td.textContent=String(value??"");tr.append(td);});
      body.append(tr);
    }
    $("voice-assign").disabled=!selectedVoiceId;
  };
  const selectedVoicePath = (action) => {
    if(!selectedVoiceId)throw new Error("Selecione um perfil de voz.");
    return "/api/voices/"+encodeURIComponent(selectedVoiceId)+"/"+action;
  };
  const fileToBase64 = async (file) => {
    const bytes=new Uint8Array(await file.arrayBuffer());let binary="";
    for(let offset=0;offset<bytes.length;offset+=0x8000)binary+=String.fromCharCode(...bytes.subarray(offset,offset+0x8000));
    return btoa(binary);
  };
  const downloadProductTemplate = async (format) => {
    const result=await api("/api/products/template?format="+encodeURIComponent(format));
    const binary=atob(result.content_base64),bytes=new Uint8Array(binary.length);
    for(let i=0;i<binary.length;i++)bytes[i]=binary.charCodeAt(i);
    const mime=format==="xlsx"?"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet":"text/csv;charset=utf-8";
    const url=URL.createObjectURL(new Blob([bytes],{type:mime}));
    const link=document.createElement("a");link.href=url;link.download=result.filename;document.body.append(link);link.click();link.remove();
    window.setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  const formatMoneyCents = (value) => value===null||value===undefined?"UNKNOWN":
    new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format(Number(value)/100);
  const formatCount = (value) => value===null||value===undefined?"UNKNOWN":
    new Intl.NumberFormat("pt-BR",{maximumFractionDigits:0}).format(Number(value));
  const renderDashboard = (dashboard) => {
    $("dashboard-period").textContent=dashboard.period==="all_imported_reports"?"Todos os relatórios importados":"Período não identificado";
    $("dashboard-status").textContent=dashboard.data_status==="NO_REPORTS"
      ?"NO_REPORTS — nenhum relatório foi importado. Nenhuma venda ou comissão é presumida."
      :"Dados reportados; atribuição não verificada independentemente. Linhas consideradas: "+dashboard.rows+".";
    const excluded=dashboard.rows_excluded||{},overlapping=dashboard.overlapping_marketplaces||[];
    if(excluded.replaced||excluded.synthetic)$("dashboard-status").textContent+=" Fora da soma: "+(excluded.replaced||0)+" substituída(s) e "+(excluded.synthetic||0)+" sintética(s).";
    if(overlapping.length)$("dashboard-status").textContent+=" Relatórios de "+overlapping.join(", ")+" podem cobrir os mesmos dias; o total fica UNKNOWN até você informar qual substitui qual.";
    const fields=[
      ["dashboard-clicks","clicks","dashboard-clicks-unknown",false],
      ["dashboard-orders","orders_attributed","dashboard-orders-unknown",false],
      ["dashboard-approved-orders","orders_approved","dashboard-approved-orders-unknown",false],
      ["dashboard-cancelled","cancelled","dashboard-cancelled-unknown",false],
      ["dashboard-pending","commission_pending_cents","dashboard-pending-unknown",true],
      ["dashboard-approved","commission_approved_cents","dashboard-approved-unknown",true],
      ["dashboard-paid","commission_paid_cents","dashboard-paid-unknown",true]
    ];
    for(const [element,key,unknownElement,money] of fields){
      const value=dashboard.totals[key],unknown=dashboard.unknown_counts[key]||0;
      $(element).textContent=money?formatMoneyCents(value):formatCount(value);
      $(unknownElement).textContent=dashboard.data_status==="NO_REPORTS"?"Sem relatórios importados":
        (unknown?unknown+" linha(s) sem dado":"Campos preenchidos nos relatórios");
    }
    const body=$("dashboard-marketplaces");body.replaceChildren();
    const markets=Object.entries(dashboard.by_marketplace||{});
    if(!markets.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=8;td.className="empty";
      td.textContent="Nenhum relatório importado.";tr.append(td);body.append(tr);
    }else{
      for(const [market,metrics] of markets){
        const tr=document.createElement("tr");
        const values=[market,formatCount(metrics.clicks),formatCount(metrics.orders_attributed),
          formatCount(metrics.orders_approved),formatCount(metrics.cancelled),
          formatMoneyCents(metrics.commission_pending_cents),formatMoneyCents(metrics.commission_approved_cents),
          formatMoneyCents(metrics.commission_paid_cents)];
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
        body.append(tr);
      }
    }
    const publicationBody=$("dashboard-publications"),linked=dashboard.by_publication||[];publicationBody.replaceChildren();
    if(!linked.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=9;td.className="empty";
      td.textContent="Nenhum resultado ligado a uma publicação.";tr.append(td);publicationBody.append(tr);
    }
    for(const item of linked){
      const tr=document.createElement("tr"),metrics=item.metrics;
      for(const value of [item.publication_id,item.channel,item.campaign??"UNKNOWN",item.product??"UNKNOWN",item.affiliate_url??"UNKNOWN",
        formatCount(metrics.clicks),formatCount(metrics.orders_attributed),formatCount(metrics.orders_approved),formatMoneyCents(metrics.commission_approved_cents)]){
        const td=document.createElement("td");td.textContent=String(value);tr.append(td);
      }
      publicationBody.append(tr);
    }
    const reconciled=dashboard.reconciliation?.amounts_cents_by_status||{};
    const counts=dashboard.reconciliation?.observations_by_status||{};
    $("dashboard-reconciliation").textContent="Conciliação baseada em evidência do operador — não verificada independentemente. "+
      ["PENDING","APPROVED","PAID","RECEIVED"].map(status=>status+": "+formatMoneyCents(reconciled[status])+
        " ("+(counts[status]||0)+" registro(s))").join(" · ");
  };
  const renderLlmOverview = overview => {
    const providerBody=$("llm-provider-list"),taskBody=$("llm-task-list");
    providerBody.replaceChildren();taskBody.replaceChildren();
    if(overview.unavailable){
      $("llm-overview-status").textContent="Dados indisponíveis";
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=7;td.className="empty";td.textContent="Não foi possível consultar a governança de provedores.";
      tr.append(td);providerBody.append(tr);
    }else{
      const providers=overview.providers||[];
      $("llm-overview-status").textContent=providers.length+" provedores configurados · "+
        (overview.deferred_count||0)+" tarefas adiadas";
      if(!providers.length){
        const tr=document.createElement("tr"),td=document.createElement("td");
        td.colSpan=7;td.className="empty";td.textContent="Nenhum provedor gratuito com evidência cadastrado. Inferência permanece bloqueada.";
        tr.append(td);providerBody.append(tr);
      }else{
        for(const item of providers){
          const tr=document.createElement("tr");
          const values=[
            item.provider||"UNKNOWN",item.model||"UNKNOWN",item.status||"UNKNOWN",
            item.verified_on||"UNKNOWN",
            (item.calls_used??"UNKNOWN")+" / "+(item.internal_call_ceiling??"UNKNOWN"),
            (item.tokens_est_used===null?"UNKNOWN":item.tokens_est_used??"UNKNOWN")+" / "+
              (item.internal_token_ceiling??"UNKNOWN")
          ];
          values.forEach((value,index)=>{
            const td=document.createElement("td");td.textContent=String(value);
            if(index===2){const tag=document.createElement("span");tag.className="tag"+(value==="READY"?" verified":"");tag.textContent=String(value);td.replaceChildren(tag);}
            tr.append(td);
          });
          const evidence=document.createElement("td");
          try{
            const url=new URL(item.evidence_url);
            if(url.protocol==="https:"){
              const link=document.createElement("a");link.href=url.href;link.target="_blank";
              link.rel="noopener noreferrer";link.textContent="Abrir fonte declarada";evidence.append(link);
            }else{evidence.textContent="Não verificada";}
          }catch{evidence.textContent="Não cadastrada";}
          tr.append(evidence);providerBody.append(tr);
        }
      }
    }
    const tasks=overview.deferred_tasks||[];
    if(!tasks.length){
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=6;td.className="empty";td.textContent="Nenhuma tarefa adiada.";
      tr.append(td);taskBody.append(tr);
    }else{
      for(const item of tasks){
        const tr=document.createElement("tr");
        const values=[item.id||"UNKNOWN",item.purpose||"UNKNOWN",item.status||"UNKNOWN",
          item.attempt_count??0,item.created_at||"UNKNOWN",item.reason||"—"];
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
        taskBody.append(tr);
      }
    }
  };
  const renderMarketSignals = (response) => {
    const body=$("market-signals-list"),status=$("market-signals-status");
    body.replaceChildren();
    if(response?.unavailable){
      status.textContent="Sinais indisponíveis nesta sessão: "+String(response.reason||"recurso não autorizado ou ainda não disponível")+".";
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=6;td.className="empty";td.textContent="Nenhum dado foi presumido.";
      tr.append(td);body.append(tr);return;
    }
    const rows=Array.isArray(response?.signals)?response.signals:[];
    status.textContent="Registros: "+String(response?.count??rows.length)+" de "+String(response?.total??rows.length)+
      " · coleta automática: NÃO REALIZADA · aprovação comercial: NÃO REALIZADA.";
    if(!rows.length){
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=6;td.className="empty";td.textContent="Nenhum sinal importado. Nenhuma demanda é presumida.";
      tr.append(td);body.append(tr);return;
    }
    for(const signal of rows){
      const tr=document.createElement("tr");
      const observed=signal.observed_at||"UNKNOWN";
      const kind=signal.signal_kind==="trend"?"Tendência":signal.signal_kind==="alert"?"Alerta":"UNKNOWN";
      const title=document.createElement("td");
      const heading=document.createElement("strong");heading.textContent=signal.title||"Sem título";
      const summary=document.createElement("p");summary.className="footnote";summary.textContent=signal.summary||"Descrição não fornecida.";
      title.append(heading,summary);
      const source=document.createElement("td"),anchor=document.createElement("a");
      anchor.href=signal.source_url||"#";anchor.target="_blank";anchor.rel="noopener noreferrer";
      anchor.textContent=signal.provider||"Origem desconhecida";source.append(anchor);
      const values=[observed,kind,null,null,
        [signal.geo||"UNKNOWN",signal.locale||"UNKNOWN"].join(" · "),
        signal.verification_status||"UNKNOWN"];
      values.forEach((value,index)=>{
        const td=document.createElement("td");
        if(index===2)td.append(title);
        else if(index===3)td.append(source);
        else td.textContent=String(value);
        tr.append(td);
      });
      body.append(tr);
    }
  };
  const render = async () => {
    $("error").hidden=true;
    $("connection").textContent="Conectado";
    const [data,evidenceIntake,products,offers,profitability,pi,piReadiness,piComparison,contents,packages,campaigns,results,reconciliations,dashboard,publications,openpostDrafts,llmOverview,marketSignals,voices,voiceAssignments]=await Promise.all([
      api("/api/campaign-sources"),api("/api/product-evidence-intake").catch(error=>({unavailable:true,reason:error.message,offers:[]})),api("/api/products"),api("/api/offers"),api("/api/profitability"),api("/api/product-intelligence"),api("/api/product-intelligence/readiness"),api("/api/product-intelligence/comparison"),
      api("/api/content"),api("/api/content-packages"),api("/api/campaigns"),api("/api/results"),api("/api/reconciliation"),api("/api/dashboard"),api("/api/publications"),api("/api/openpost/drafts"),
      api("/api/llm/overview").catch(()=>({unavailable:true,providers:[],deferred_tasks:[]})),
      api("/api/market-signals?limit=100").catch(error=>({unavailable:true,reason:error.message})),
      api("/api/voices"),api("/api/voice-assignments")
    ]);
    renderDashboard(dashboard);
    renderLlmOverview(llmOverview);
    renderMarketSignals(marketSignals);
    renderVoices(voices.items);
    renderVoiceAssignments(voiceAssignments.items);
    piProducts=products.items;
    piOffers=offers.items;
    ownerProducts=products.items;
    ownerOffers=offers.items;
    ownerContents=contents.items;
    ownerPackages=packages.items;
    ownerAssessments=pi.items;
    ownerCampaigns=campaigns.items;
    ownerResults=results.items;
    ownerReconciliations=reconciliations.items;
    ownerPublications=publications.items;
    ownerOpenPostDrafts=openpostDrafts.items;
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
    const piSelect=$("pi-offer"),previousPiOffer=piSelect.value;
    piSelect.replaceChildren();
    const piEmpty=document.createElement("option");piEmpty.value="";piEmpty.textContent="Selecione uma oferta";piSelect.append(piEmpty);
    for(const offer of offers.items){
      const option=document.createElement("option");option.value=offer.id;
      option.textContent=(productNames.get(offer.product_id)||offer.product_id)+" · "+offer.marketplace+" · v"+offer.version;
      piSelect.append(option);
    }
    if(offers.items.some(item=>item.id===previousPiOffer))piSelect.value=previousPiOffer;
    populatePiEvidence();
    renderPiHistory(pi.items);
    renderPiReadiness(piReadiness.items);
    renderPiComparison(piComparison.items);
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
    const intakeRows=$("product-evidence-intake-rows");intakeRows.replaceChildren();
    productEvidenceIntake=evidenceIntake;
    const intakeOffers=Array.isArray(evidenceIntake.offers)?evidenceIntake.offers:[];
    const evidenceSourceSelect=$("product-evidence-source");
    const previousEvidenceSource=evidenceSourceSelect.value;
    evidenceSourceSelect.replaceChildren();
    const evidencePlaceholder=document.createElement("option");
    evidencePlaceholder.value="";evidencePlaceholder.textContent="Selecione uma oferta";evidenceSourceSelect.append(evidencePlaceholder);
    for(const item of intakeOffers){
      const option=document.createElement("option");
      option.value=item.source_id;option.textContent=item.source_id+" · "+(item.marketplace||"Marketplace UNKNOWN")+" · linha "+String(item.source_row??"UNKNOWN");
      evidenceSourceSelect.append(option);
    }
    if(intakeOffers.some(item=>item.source_id===previousEvidenceSource))evidenceSourceSelect.value=previousEvidenceSource;
    const productBindingSelect=$("product-evidence-binding");
    if(productBindingSelect){
      const previousBinding=productBindingSelect.value;
      productBindingSelect.replaceChildren();
      const unbound=document.createElement("option");
      unbound.value="";unbound.textContent="Cadastro comum — sem vínculo com intake";
      productBindingSelect.append(unbound);
      for(const item of intakeOffers){
        const option=document.createElement("option");
        option.value=item.source_id;
        option.textContent=item.source_id+" · "+(item.marketplace||"Marketplace UNKNOWN")+" · "+String(item.record_status||"UNKNOWN");
        productBindingSelect.append(option);
      }
      if(intakeOffers.some(item=>item.source_id===previousBinding))productBindingSelect.value=previousBinding;
    }
    const criticalFields=[
      ["product_identity","Identidade do produto"],
      ["variant","Variante"],
      ["resolved_listing_url","URL direta do anúncio"],
      ["price_brl","Preço atual"],
      ["seller","Vendedor"],
      ["commission_percent","Comissão"],
      ["affiliate_program_eligibility","Elegibilidade do programa"],
      ["channel_eligibility","Elegibilidade do canal"],
      ["media_rights","Direitos de mídia"],
    ];
    const evidenceReadiness = new Map(await Promise.all(intakeOffers.map(async offer=>{
      try{
        const result=await api("/api/product-evidence-intake/"+encodeURIComponent(offer.source_id)+"/readiness");
        return [offer.source_id,result.readiness||null];
      }catch(error){
        return [offer.source_id,null];
      }
    })));
    const missingCriticalFields=offer=>criticalFields
      .filter(([key])=>offer[key]===null||offer[key]===undefined||offer[key]===""||offer[key]==="UNKNOWN")
      .map(([,label])=>label);
    const criticalUnknown=offer=>missingCriticalFields(offer).length;
    if(!intakeOffers.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";
      td.colSpan=6;td.className="empty";td.textContent=evidenceIntake.unavailable?"Intake indisponível; nenhum dado foi presumido.":"Nenhum registro de evidência disponível.";tr.append(td);intakeRows.append(tr);
    }else{
      for(const offer of intakeOffers){
        const tr=document.createElement("tr");
        const intakeCampaignId="CAMP-"+String(evidenceIntake.source?.sha256||"").slice(0,20);
        const sourceRecord=(data.product_sources||[]).find(item=>
          item.campaign_id===intakeCampaignId && item.source_id===offer.source_id
        );
        const identityVerified=sourceRecord?.identity_status==="VERIFIED";
        const readiness=evidenceReadiness.get(offer.source_id);
        const readinessLabel=readiness
          ?readiness.status+" · "+readiness.verified_field_count+"/"+readiness.required_field_count+" verificadas"
          :"PRONTIDÃO INDISPONÍVEL";
        const displayedStatus=readiness
          ?readinessLabel
          :(identityVerified
            ?"IDENTIDADE_VERIFICADA · EVIDÊNCIAS_COMERCIAIS_PENDENTES"
            :offer.record_status);
        const values=[offer.source_id,offer.marketplace,offer.source_row,displayedStatus,criticalUnknown(offer)+" de 9"];
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value??"UNKNOWN");tr.append(td);});
        const action=document.createElement("td");
        if(!sourceRecord){
          action.textContent="Importe o workbook original para habilitar a conferência.";
        }else if(sourceRecord.identity_status==="VERIFIED"){
          action.textContent="Identidade já conferida · demais campos exigem evidência própria.";
        }else{
          const button=document.createElement("button");button.type="button";button.className="button secondary";
          button.textContent="Conferir anúncio";
          button.addEventListener("click",()=>openVerification(sourceRecord));
          action.append(button);
        }
        const missing=missingCriticalFields(offer);
        const pending=document.createElement("details");
        pending.className="intake-pending-fields";
        const pendingSummary=document.createElement("summary");
        pendingSummary.textContent=missing.length
          ?"Ver "+missing.length+" pendências"
          :"Campos críticos preenchidos; aprovação ainda depende de evidências e revisão.";
        pending.append(pendingSummary);
        if(missing.length || readiness?.blockers?.length){
          const list=document.createElement("ul");
          for(const label of missing){
            const item=document.createElement("li");
            item.textContent=label+" · dado comercial ainda ausente no intake original";
            list.append(item);
          }
          for(const blocker of (readiness?.blockers||[])){
            const item=document.createElement("li");
            item.textContent=blocker;
            list.append(item);
          }
          pending.append(list);
        }
        action.append(pending);
        tr.append(action);
        intakeRows.append(tr);
      }
    }
    $("product-evidence-intake-summary").textContent=evidenceIntake.unavailable
      ?"Intake indisponível · "+(evidenceIntake.reason||"falha de leitura")+" · nenhum dado foi presumido."
      :intakeOffers.length+" registros · "+intakeOffers.filter(item=>item.record_status==="UNRESOLVED").length+
        " não resolvidos · "+(evidenceIntake.status||"UNKNOWN")+
        " · intake versionado; nenhuma promoção automática; evidências submetidas exigem revisão humana.";
    await renderProductEvidenceObservations(evidenceSourceSelect.value);
    const scheduleBody=$("schedule-list");scheduleBody.replaceChildren();
    const scheduleRows=(data.schedule_sources||[]).slice().sort((a,b)=>
      String(a["Data"]||"").localeCompare(String(b["Data"]||""),"pt-BR")||
      String(a["Horário teste"]||"").localeCompare(String(b["Horário teste"]||"")));
    $("schedule-status").textContent=scheduleRows.length
      ?scheduleRows.length+" registros preservados":"Calendário não importado";
    if(!scheduleRows.length){
      const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=11;td.className="empty";td.textContent="Nenhum calendário importado.";tr.append(td);scheduleBody.append(tr);
    }else{
      for(const item of scheduleRows){
        const tr=document.createElement("tr");
        const values=[
          item.source_row||"UNKNOWN",item["Data"]||"UNKNOWN",
          item["Responsável principal"]||"UNKNOWN",item["Perfil"]||"UNKNOWN",
          item["Produto ID"]||"UNKNOWN",item["Marketplace"]||"UNKNOWN",
          item["Formato"]||"UNKNOWN",item["Horário teste"]||"UNKNOWN",
          item["Tarefa principal"]||"UNKNOWN",item["Ação das outras duas"]||"UNKNOWN",
          item["Status"]||"UNKNOWN"
        ];
        values.forEach((value,index)=>{
          const td=document.createElement("td");td.textContent=String(value);
          if(index===9){const tag=document.createElement("span");tag.className="tag";tag.textContent=String(value);td.replaceChildren(tag);}
          tr.append(td);
        });
        scheduleBody.append(tr);
      }
    }
    const body=$("sources"); body.replaceChildren();
    const sourceManifests=new Map((data.campaigns||[]).map(item=>[item.id,item]));
    const addSourceField=(host,label,value)=>{
      const row=document.createElement("div");row.className="source-provenance-field";
      const heading=document.createElement("strong");heading.textContent=label;
      const content=document.createElement("span");content.textContent=value===null||value===undefined||value===""?"UNKNOWN":String(value);
      row.append(heading,content);host.append(row);
    };
    const addSourceLink=(host,label,value,marketplace,kind)=>{
      const row=document.createElement("div");row.className="source-provenance-field";
      const heading=document.createElement("strong");heading.textContent=label;
      const content=document.createElement("span");
      let safeUrl=null;
      try{
        const parsed=new URL(value);
        const originalAllowed=kind==="original"&&parsed.protocol==="https:"&&(
          marketplace==="Mercado Livre"&&parsed.hostname==="meli.la"||
          marketplace==="Amazon"&&parsed.hostname==="link.amazon"
        );
        const destinationAllowed=kind==="destination"&&parsed.protocol==="https:"&&(
          marketplace==="Mercado Livre"&&(parsed.hostname==="mercadolivre.com.br"||parsed.hostname.endsWith(".mercadolivre.com.br"))||
          marketplace==="Amazon"&&(parsed.hostname==="amazon.com.br"||parsed.hostname.endsWith(".amazon.com.br"))
        );
        if(originalAllowed||destinationAllowed)safeUrl=parsed.href;
      }catch(_error){safeUrl=null;}
      if(safeUrl){
        const anchor=document.createElement("a");anchor.href=safeUrl;anchor.target="_blank";
        anchor.rel="noopener noreferrer";anchor.textContent=safeUrl;
        content.append(anchor);
      }else content.textContent=value||"UNKNOWN";
      row.append(heading,content);host.append(row);
    };
    if(!data.product_sources.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhuma fonte importada ainda.";tr.append(td);body.append(tr);
    }else{
      for(const item of data.product_sources){
        const tr=document.createElement("tr");
        const sourceId=item.id||item.source_record_id||"";
        const originalUrl=item.original_affiliate_url||"UNKNOWN";
        const values=[sourceId||"—",item.marketplace||"—",item.verified_product_name||item.product_name||item.title||"Identidade não confirmada",item.identity_status||"UNRESOLVED",originalUrl];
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
        const provenance=document.createElement("details");provenance.className="source-provenance";
        const summary=document.createElement("summary");summary.textContent="Ver proveniência e campos UNKNOWN";
        const panel=document.createElement("div");panel.className="source-provenance-panel";
        const manifest=sourceManifests.get(item.campaign_id)||{};
        const verification=item.identity_verification||{};
        addSourceField(panel,"Arquivo de origem",manifest.source_filename);
        addSourceField(panel,"Aba de origem",item.source_sheet||"Produtos e links");
        addSourceField(panel,"Linha de origem (1-based)",item.source_row);
        addSourceField(panel,"Campanha",item.campaign_id);
        addSourceField(panel,"SHA-256 do workbook",item.source_sha256||manifest.source_sha256);
        addSourceField(panel,"Tamanho original (bytes)",manifest.source_size_bytes);
        addSourceLink(panel,"Link afiliado original (abrir manualmente)",item.original_affiliate_url,item.marketplace,"original");
        addSourceLink(panel,"Destino direto conferido",item.destination_url,item.marketplace,"destination");
        addSourceField(panel,"Categoria informada na planilha (não verificada)",item.category_raw);
        addSourceField(panel,"Nome verificado",item.verified_product_name);
        addSourceField(panel,"Categoria verificada",item.verified_category);
        addSourceField(panel,"Preço informado (R$)",item.price_brl);
        addSourceField(panel,"Comissão informada (%)",item.commission_percent);
        addSourceField(panel,"Vendedor/loja",item.seller);
        addSourceField(panel,"Estado da verificação",item.identity_status||"UNRESOLVED");
        addSourceField(panel,"Método de verificação",verification.method);
        addSourceField(panel,"Responsável pela verificação",verification.actor);
        addSourceField(panel,"Observado em (UTC)",verification.observed_at);
        addSourceField(panel,"Fato observado",verification.fact);
        addSourceField(panel,"Limitação declarada",verification.limitation);
        addSourceField(panel,"Registro de catálogo",item.catalog_product_id||"Nenhum");
        addSourceField(panel,"Promoção bloqueada",item.promotion_blocked===false?"Não": "Sim");
        const note=document.createElement("p");note.className="footnote";
        note.textContent="O link afiliado original é exibido para abertura manual. O ICS não resolve redirecionamentos nem coleta dados externos automaticamente. Campos sem evidência permanecem UNKNOWN.";
        panel.append(note);provenance.append(summary,panel);action.append(provenance);
        tr.append(action);body.append(tr);
      }
    }
    const sourceSummary=$("campaign-source-summary");
    if(sourceSummary){
      const manifests=(data.campaigns||[]).length,sourceCount=(data.product_sources||[]).length;
      const scheduleCount=(data.schedule_sources||[]).length;
      sourceSummary.textContent=manifests+" workbook(s) preservado(s) · "+sourceCount+" links de origem · "+
        scheduleCount+" linhas de calendário · "+(data.catalog_promotions||0)+" promoções no catálogo. "+
        "Identidade, preço, comissão e vendedor não comprovados permanecem UNKNOWN.";
    }
    renderOwnerWorkflows(productNames);
  };
  const fillOptions = (select, items, label, previous="") => {
    select.replaceChildren();
    const empty=document.createElement("option");empty.value="";empty.textContent="Selecione";select.append(empty);
    for(const item of items){const option=document.createElement("option");option.value=item.id;option.textContent=label(item);select.append(option);}
    if(items.some(item=>item.id===previous))select.value=previous;
  };
  const updateContentOffers = () => {
    const productId=$("content-product").value,previous=$("content-offer").value;
    const items=ownerOffers.filter(item=>item.product_id===productId);
    fillOptions($("content-offer"),items,item=>item.marketplace+" · "+item.id+" · v"+item.version,previous);
  };
  const updateLinkChannels = () => {
    const offer=ownerOffers.find(item=>item.id===$("link-offer").value);
    const whatsapp=$("offer-link-form").querySelector('input[name="link_channels"][value="WhatsApp"]');
    if(whatsapp){
      whatsapp.disabled=Boolean(offer&&offer.marketplace==="Mercado Livre");
      if(whatsapp.disabled)whatsapp.checked=false;
    }
  };
  const currentPiForPackage = (productId, offerId) => {
    const latest=ownerAssessments.find(item=>item.product_id===productId&&item.offer_id===offerId);
    return latest&&!latest.stale&&latest.approval_current===true&&latest.owner_approved===true&&
      (latest.assessment||{}).decision==="shortlist"?latest:null;
  };
  const packageIsStale = (item) => {
    const product=ownerProducts.find(value=>value.id===item.product_id);
    const offer=ownerOffers.find(value=>value.id===item.offer_id);
    const pi=ownerAssessments.find(value=>value.product_id===item.product_id&&value.offer_id===item.offer_id);
    const channel=item.package?.brief?.channel;
    return !product||product.status!=="approved"||product.version!==item.product_version||
      !offer||offer.version!==item.offer_version||offer.available!==true||
      offer.affiliate_url!==item.package?.brief?.affiliate_url||
      !offer.link_validation||!(offer.link_validation.channels||[]).includes(channel)||
      !pi||pi.id!==item.product_intelligence_id||pi.stale||pi.approval_current!==true||pi.owner_approved!==true||
      pi.version!==item.product_intelligence_version||(pi.assessment||{}).decision!=="shortlist";
  };
  const updatePackageOffers = () => {
    const productId=$("package-product").value,previous=$("package-offer").value;
    const items=ownerOffers.filter(item=>item.product_id===productId&&item.available===true&&
      Boolean(item.affiliate_url)&&Boolean(item.link_validation)&&Boolean(currentPiForPackage(productId,item.id)));
    fillOptions($("package-offer"),items,item=>item.marketplace+" · "+item.id+" · v"+item.version,previous);
  };
  const campaignHasStaleContent = (campaign) => (campaign.contents||[]).some(ref=>{
    if(ref.kind==="content_package"){
      const item=ownerPackages.find(value=>value.id===ref.id);
      return !item||item.version!==ref.version||item.status!=="approved_for_manual_export"||packageIsStale(item);
    }
    const item=ownerContents.find(value=>value.id===ref.id);
    if(!item||item.version!==ref.version||!item.approval)return true;
    const product=ownerProducts.find(value=>value.id===item.product_id),offer=ownerOffers.find(value=>value.id===item.offer_id);
    return !product||!offer||product.version!==item.product_version||offer.version!==item.offer_version;
  });
  const updateOpenPostPackageOptions = () => {
    const campaign=ownerCampaigns.find(item=>item.id===$("openpost-campaign").value);
    const select=$("openpost-content-package"),previous=select.value;
    select.replaceChildren();
    const empty=document.createElement("option");empty.value="";empty.textContent="Selecione um pacote aprovado da campanha";select.append(empty);
    if(!campaign||!campaign.approval||campaign.status!=="approved_for_manual_export"||campaignHasStaleContent(campaign))return;
    for(const ref of campaign.contents||[]){
      if(ref.kind!=="content_package")continue;
      const item=ownerPackages.find(value=>value.id===ref.id);
      if(!item||item.version!==ref.version||item.status!=="approved_for_manual_export"||packageIsStale(item))continue;
      const option=document.createElement("option");option.value=item.id;
      option.textContent=item.id+" · "+(item.package?.brief?.channel||"destino")+" · v"+item.version;
      select.append(option);
    }
    if(Array.from(select.options).some(option=>option.value===previous))select.value=previous;
  };
  const updatePublicationContentOptions = () => {
    const campaign=ownerCampaigns.find(item=>item.id===$("publication-campaign").value);
    const contentSelect=$("publication-content"),channelSelect=$("publication-channel");
    const previousContent=contentSelect.value,previousChannel=channelSelect.value;
    contentSelect.replaceChildren();channelSelect.replaceChildren();
    const emptyContent=document.createElement("option");emptyContent.value="";emptyContent.textContent="Selecione um conteúdo";contentSelect.append(emptyContent);
    const emptyChannel=document.createElement("option");emptyChannel.value="";emptyChannel.textContent="Selecione um canal";channelSelect.append(emptyChannel);
    if(!campaign||!campaign.approval||campaignHasStaleContent(campaign))return;
    for(const ref of campaign.contents||[]){
      let label=ref.id,channels=[];
      if(ref.kind==="content_package"){
        const item=ownerPackages.find(value=>value.id===ref.id);
        if(!item||item.version!==ref.version||item.status!=="approved_for_manual_export"||packageIsStale(item))continue;
        channels=[item.package?.brief?.channel].filter(Boolean);label+=" · Content Engine";
      }else{
        const item=ownerContents.find(value=>value.id===ref.id);
        if(!item||item.version!==ref.version||!item.approval)continue;
        channels=Object.entries(item.channels||{}).filter(([,variant])=>!variant.blocked).map(([name])=>name);
      }
      const option=document.createElement("option");option.value=ref.id;option.textContent=label;contentSelect.append(option);
      option.dataset.channels=JSON.stringify(channels);
    }
    if(Array.from(contentSelect.options).some(option=>option.value===previousContent))contentSelect.value=previousContent;
    const selected=contentSelect.selectedOptions[0];
    const channels=selected?JSON.parse(selected.dataset.channels||"[]"):[];
    for(const channel of channels){const option=document.createElement("option");option.value=channel;option.textContent=channel;channelSelect.append(option);}
    if(channels.includes(previousChannel))channelSelect.value=previousChannel;
  };
  const renderOwnerWorkflows = (productNames) => {
    const productBody=$("product-list");productBody.replaceChildren();
    if(!ownerProducts.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhum produto cadastrado.";tr.append(td);productBody.append(tr);
    }else{
      for(const item of ownerProducts.slice().reverse()){
        const tr=document.createElement("tr");
        const values=[item.name||item.id,item.category||"UNKNOWN","v"+item.version,String((item.evidence||[]).length),item.status||"UNKNOWN"];
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
        const action=document.createElement("td");
        if(item.status==="candidate"&&(item.evidence||[]).length){
          const button=document.createElement("button");button.type="button";button.className="button primary";button.textContent="Revisar e aprovar";
          button.addEventListener("click",()=>openProductApproval(item));action.append(button);
        }else if(item.status==="candidate"){action.textContent="Aguardando evidência";}
        else if(item.status==="approved"){action.textContent="Aprovado · v"+item.version;}
        else{action.textContent="Sem ação disponível";}
        tr.append(action);productBody.append(tr);
      }
    }
    const previousOfferProduct=$("offer-product").value;
    fillOptions($("offer-product"),ownerProducts.filter(item=>item.status!=="rejected"),item=>(item.name||item.id)+" · "+item.status+" · v"+item.version,previousOfferProduct);
    const offerBody=$("offer-list");offerBody.replaceChildren();
    if(!ownerOffers.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhuma oferta cadastrada.";tr.append(td);offerBody.append(tr);
    }else{
      for(const item of ownerOffers.slice().reverse()){
        const tr=document.createElement("tr");
        const product=ownerProducts.find(value=>value.id===item.product_id);
        const money=value=>value===null||value===undefined?"UNKNOWN":new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format(Number(value));
        const values=[item.id,(product?.name||item.product_id||"UNKNOWN")+" · "+item.marketplace,money(item.price),item.commission_percent===null||item.commission_percent===undefined?"UNKNOWN":String(item.commission_percent)+"%",item.available===true?"Disponível":item.available===false?"Indisponível":"UNKNOWN",item.link_validation&&item.affiliate_url?"Link validado":"Link pendente"];
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
        offerBody.append(tr);
      }
    }
    const previousLinkOffer=$("link-offer").value;
    fillOptions($("link-offer"),ownerOffers,item=>(item.marketplace||"Marketplace")+" · "+(productNames.get(item.product_id)||item.product_id)+" · v"+item.version,previousLinkOffer);
    updateLinkChannels();

    const approvedProducts=ownerProducts.filter(item=>item.status==="approved");
    const previousProduct=$("content-product").value;
    fillOptions($("content-product"),approvedProducts,item=>item.name+" · v"+item.version,previousProduct);
    updateContentOffers();
    const piProductIds=new Set(ownerOffers.filter(item=>Boolean(currentPiForPackage(item.product_id,item.id)))
      .map(item=>item.product_id));
    const packageProducts=approvedProducts.filter(item=>piProductIds.has(item.id));
    const previousPackageProduct=$("package-product").value;
    fillOptions($("package-product"),packageProducts,item=>item.name+" · shortlist aprovada · v"+item.version,previousPackageProduct);
    updatePackageOffers();

    const packageBody=$("package-history");packageBody.replaceChildren();
    if(!ownerPackages.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=7;td.className="empty";td.textContent="Nenhum pacote Content Engine registrado.";tr.append(td);packageBody.append(tr);
    }else{
      for(const item of ownerPackages.slice().reverse()){
        const stale=packageIsStale(item),brief=item.package?.brief||{};
        const status=stale?"Fontes ou aprovação alteradas":item.status==="approved_for_manual_export"?"Aprovado para exportação manual":"Rascunho";
        const productName=productNames.get(item.product_id)||item.product_id;
        const values=[item.id,productName+" / "+item.offer_id,"v"+item.version,brief.channel||"UNKNOWN",status,String(item.content_hash||"").slice(0,12)];
        const tr=document.createElement("tr");
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
        const actions=document.createElement("td");
        if(stale){actions.textContent="Gere nova versão após atualizar as fontes";}
        else if(item.status!=="approved_for_manual_export"){
          const button=document.createElement("button");button.type="button";button.className="button primary";button.textContent="Revisar e aprovar";
          button.addEventListener("click",()=>openPackageApproval(item));actions.append(button);
        }else{actions.textContent="Aprovado · exportação manual";}
        tr.append(actions);packageBody.append(tr);
      }
    }

    const contentBody=$("content-list");contentBody.replaceChildren();
    if(!ownerContents.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="Nenhum conteúdo gerado.";tr.append(td);contentBody.append(tr);
    }else{
      for(const item of ownerContents.slice().reverse()){
        const tr=document.createElement("tr");
        const product=ownerProducts.find(value=>value.id===item.product_id);
        const offer=ownerOffers.find(value=>value.id===item.offer_id);
        const sourceStale=!product||!offer||product.version!==item.product_version||offer.version!==item.offer_version;
        const status=sourceStale?"Fontes alteradas":item.approval?"Aprovado":"Rascunho";
        const values=[item.id,productNames.get(item.product_id)||item.product_id,"v"+item.version,status];
        values.forEach(value=>{const td=document.createElement("td");td.textContent=String(value);tr.append(td);});
        const actions=document.createElement("td");
        if(sourceStale){
          actions.textContent="Gere novo conteúdo com as fontes atuais";
        }else{
          const edit=document.createElement("button");edit.type="button";edit.className="button secondary";edit.textContent="Editar";
          edit.addEventListener("click",()=>openContentEdit(item));actions.append(edit);
          if(!item.approval){
            const approve=document.createElement("button");approve.type="button";approve.className="button primary";approve.textContent="Revisar";
            approve.addEventListener("click",()=>openContentApproval(item));actions.append(approve);
          }
        }
        tr.append(actions);contentBody.append(tr);
      }
    }

    const approvedContents=ownerContents.filter(item=>{
      const product=ownerProducts.find(value=>value.id===item.product_id);
      const offer=ownerOffers.find(value=>value.id===item.offer_id);
      return Boolean(item.approval)&&Boolean(product)&&Boolean(offer)&&product.version===item.product_version&&offer.version===item.offer_version;
    });
    const campaignSelect=$("campaign-contents"),previousContents=selectedValues(campaignSelect);
    campaignSelect.replaceChildren();
    for(const item of approvedContents){
      const option=document.createElement("option");option.value=item.id;
      option.textContent=item.id+" · "+(productNames.get(item.product_id)||item.product_id)+" · v"+item.version;
      option.selected=previousContents.includes(item.id);campaignSelect.append(option);
    }
    const approvedPackages=ownerPackages.filter(item=>item.status==="approved_for_manual_export"&&!packageIsStale(item));
    for(const item of approvedPackages){
      const option=document.createElement("option");option.value=item.id;
      option.textContent=item.id+" · Content Engine · "+(item.package?.brief?.channel||"canal")+" · v"+item.version;
      option.selected=previousContents.includes(item.id);campaignSelect.append(option);
    }
    const campaignBody=$("campaign-list");campaignBody.replaceChildren();
    if(!ownerCampaigns.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=4;td.className="empty";td.textContent="Nenhuma campanha criada.";tr.append(td);campaignBody.append(tr);
    }else{
      for(const item of ownerCampaigns.slice().reverse()){
        const staleContent=(item.contents||[]).some(ref=>{
          if(ref.kind==="content_package"){
            const packageRecord=ownerPackages.find(value=>value.id===ref.id);
            return !packageRecord||packageRecord.version!==ref.version||
              packageRecord.status!=="approved_for_manual_export"||packageIsStale(packageRecord);
          }
          const content=ownerContents.find(value=>value.id===ref.id);
          if(!content||content.version!==ref.version||!content.approval)return true;
          const product=ownerProducts.find(value=>value.id===content.product_id);
          const offer=ownerOffers.find(value=>value.id===content.offer_id);
          return !product||!offer||product.version!==content.product_version||offer.version!==content.offer_version;
        });
        const tr=document.createElement("tr");
        const approval=item.approval||null;
        const approvalLabel=approval
          ? "Aprovada · destinos: "+((approval.destinations||[]).join(", ")||"não registrados")+
            (approval.campaign_hash?" · snapshot vinculado":" · aprovação legada")
          : (item.status||"preparando");
        const state=staleContent?"Conteúdo desatualizado":approvalLabel;
        for(const value of [item.name,"v"+item.version,state]){const td=document.createElement("td");td.textContent=String(value);tr.append(td);}
        const actions=document.createElement("td");
        if(staleContent){
          actions.textContent="Recrie após revisar o conteúdo";
        }else if(!item.approval){
          const approve=document.createElement("button");approve.type="button";approve.className="button secondary";approve.textContent="Aprovar";
          approve.addEventListener("click",()=>openCampaignApproval(item));actions.append(approve);
        }else{
          const exportButton=document.createElement("button");exportButton.type="button";exportButton.className="button primary";exportButton.textContent="Exportar ZIP";
          exportButton.addEventListener("click",()=>exportCampaign(item).catch(error=>showError(error.message)));actions.append(exportButton);
        }
        tr.append(actions);campaignBody.append(tr);
      }
    }

    const openpostCampaignSelect=$("openpost-campaign"),previousOpenPostCampaign=openpostCampaignSelect.value;
    openpostCampaignSelect.replaceChildren();
    const openpostCampaignEmpty=document.createElement("option");openpostCampaignEmpty.value="";openpostCampaignEmpty.textContent="Selecione uma campanha com pacote aprovado";openpostCampaignSelect.append(openpostCampaignEmpty);
    for(const campaign of ownerCampaigns.filter(item=>item.approval&&item.status==="approved_for_manual_export"&&!campaignHasStaleContent(item)&&(item.contents||[]).some(ref=>ref.kind==="content_package"))){
      const option=document.createElement("option");option.value=campaign.id;option.textContent=campaign.name+" · v"+campaign.version;openpostCampaignSelect.append(option);
    }
    if(ownerCampaigns.some(item=>item.id===previousOpenPostCampaign&&item.approval&&item.status==="approved_for_manual_export"&&!campaignHasStaleContent(item)))openpostCampaignSelect.value=previousOpenPostCampaign;
    updateOpenPostPackageOptions();
    const publicationCampaignSelect=$("publication-campaign"),previousPublicationCampaign=publicationCampaignSelect.value;
    publicationCampaignSelect.replaceChildren();
    const publicationCampaignEmpty=document.createElement("option");publicationCampaignEmpty.value="";publicationCampaignEmpty.textContent="Selecione uma campanha aprovada";publicationCampaignSelect.append(publicationCampaignEmpty);
    for(const campaign of ownerCampaigns.filter(item=>item.approval&&item.status==="approved_for_manual_export"&&!campaignHasStaleContent(item))){
      const option=document.createElement("option");option.value=campaign.id;option.textContent=campaign.name+" · v"+campaign.version;
      publicationCampaignSelect.append(option);
    }
    if(ownerCampaigns.some(item=>item.id===previousPublicationCampaign&&item.approval&&item.status==="approved_for_manual_export"&&!campaignHasStaleContent(item)))publicationCampaignSelect.value=previousPublicationCampaign;
    updatePublicationContentOptions();
    const publicationBody=$("publication-list");publicationBody.replaceChildren();
    if(!ownerPublications.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhuma publicação manual registrada.";tr.append(td);publicationBody.append(tr);
    }else{
      for(const item of ownerPublications.slice().reverse()){
        const campaign=ownerCampaigns.find(value=>value.id===item.campaign_id);
        const tr=document.createElement("tr");
        const date=Number.isNaN(Date.parse(item.published_at))?item.published_at:new Date(item.published_at).toLocaleString("pt-BR");
        for(const value of [date,item.channel,campaign?.name||item.campaign_id,item.content_id,item.responsible,item.url]){
          const td=document.createElement("td");td.textContent=String(value);tr.append(td);
        }
        publicationBody.append(tr);
      }
    }

    const openpostBody=$("openpost-draft-list");openpostBody.replaceChildren();
    if(!ownerOpenPostDrafts.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhum rascunho OpenPost registrado.";tr.append(td);openpostBody.append(tr);
    }else{
      for(const item of ownerOpenPostDrafts.slice().reverse()){
        const campaign=ownerCampaigns.find(value=>value.id===item.campaign_id);
        const tr=document.createElement("tr");
        for(const value of [campaign?.name||item.campaign_id,item.content_package_id,item.destination,item.status,item.external_publication_id||"—"]){
          const td=document.createElement("td");td.textContent=String(value);tr.append(td);
        }
        const action=document.createElement("td");
        if(item.status==="OUTCOME_UNKNOWN"||item.status==="SUBMITTING"){
          const retry=document.createElement("button");retry.type="button";retry.className="button secondary";retry.textContent="Reconciliar / tentar novamente";
          retry.dataset.openpostRetry=item.id;retry.dataset.version=String(item.version);action.append(retry);
        }else if(item.status==="DRAFT_CREATED")action.textContent="Rascunho criado · não publicado";
        else action.textContent="Sem repetição automática";
        tr.append(action);openpostBody.append(tr);
      }
    }
    const resultBody=$("result-list");resultBody.replaceChildren();
    if(!ownerResults.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=6;td.className="empty";td.textContent="Nenhum relatório importado.";tr.append(td);resultBody.append(tr);
    }else{
      for(const item of ownerResults.slice().reverse()){
        const metrics=item.metrics||{},tr=document.createElement("tr");
        for(const value of [item.marketplace,item.report_id,item.period,metrics.clicks??"UNKNOWN",metrics.orders_attributed??"UNKNOWN",metrics.commission_pending_cents??"UNKNOWN"]){
          const td=document.createElement("td");td.textContent=String(value);tr.append(td);
        }
        resultBody.append(tr);
      }
    }
    const reconciliationSelect=$("reconciliation-result"),previousResult=reconciliationSelect.value;
    reconciliationSelect.replaceChildren();
    const emptyResult=document.createElement("option");emptyResult.value="";emptyResult.textContent="Selecione uma linha importada";reconciliationSelect.append(emptyResult);
    for(const item of ownerResults){
      const option=document.createElement("option");option.value=item.id;
      option.textContent=item.marketplace+" · "+item.report_id+" · "+item.row_id+" · "+item.period;
      reconciliationSelect.append(option);
    }
    if(ownerResults.some(item=>item.id===previousResult))reconciliationSelect.value=previousResult;

    const reconciliationBody=$("reconciliation-list");reconciliationBody.replaceChildren();
    if(!ownerReconciliations.length){
      const tr=document.createElement("tr"),td=document.createElement("td");td.colSpan=5;td.className="empty";td.textContent="Nenhuma conciliação registrada.";tr.append(td);reconciliationBody.append(tr);
    }else{
      for(const item of ownerReconciliations.slice().reverse()){
        const tr=document.createElement("tr");
        for(const value of [item.marketplace,item.report_id,item.external_reference,item.status,item.amount_cents]){
          const td=document.createElement("td");td.textContent=String(value);tr.append(td);
        }
        reconciliationBody.append(tr);
      }
    }
  };
  const openProductApproval = (item) => {
    selectedProduct=item;
    const evidenceItems=item.evidence||[];
    $("product-approve-label").textContent=item.name+" · "+item.id+" · versão "+item.version+" · "+evidenceItems.length+" evidência(s)";
    const evidenceList=$("product-approve-evidence");evidenceList.replaceChildren();
    evidenceItems.forEach((evidence,index)=>{
      const section=document.createElement("section");
      const heading=document.createElement("strong");heading.textContent="Evidência "+(index+1);section.append(heading);
      const source=document.createElement("a");source.href=evidence.url;source.target="_blank";source.rel="noopener noreferrer";source.textContent=evidence.url;section.append(source);
      const observed=document.createElement("p");observed.textContent="Observado em: "+(evidence.observed_at||"UNKNOWN");section.append(observed);
      const fact=document.createElement("p");fact.textContent="Fato: "+(evidence.fact||"UNKNOWN");section.append(fact);
      const limitation=document.createElement("p");limitation.textContent="Limitação: "+(evidence.limitation||"UNKNOWN");section.append(limitation);
      evidenceList.append(section);
    });
    $("product-approve-dialog").showModal();
  };
  const openPiApproval = (item) => {
    selectedPiAssessment=item;
    $("pi-approve-label").textContent=item.product_id+" · "+item.offer_id+" · versão "+item.version;
    const assessment=item.assessment||{},policy=item.policy||{};
    const criteria=(policy.criteria||[]).map(value=>value.name+" (peso "+value.weight+")").join(", ")||"Não informado";
    const observations=(assessment.observations||[]).map(value=>value.criterion_name+": nota "+(value.score??"UNKNOWN")+"; evidências "+(value.evidence_ids||[]).join(", ")).join("\n");
    const evidence=(item.evidence||[]).map(value=>value.evidence_id+" · "+value.source+" · "+value.observed_at+"\n"+value.excerpt_or_value+"\nLimitação: "+(value.limitation||"UNKNOWN")).join("\n\n");
    $("pi-approve-preview").textContent=[
      "Decisão: "+(assessment.decision||"UNKNOWN")+" · nota "+(assessment.score??"UNKNOWN")+" · cobertura "+(assessment.coverage??"UNKNOWN"),
      "Critérios: "+criteria,
      "Bloqueios: "+((assessment.blocking_gates||[]).join(", ")||"Nenhum registrado"),
      "Observações:\n"+observations,
      "Evidências:\n"+(evidence||"Nenhuma evidência registrada"),
      "Entradas: "+JSON.stringify(item.inputs||{})
    ].join("\n\n");
    $("pi-approve-form").reset();
    $("pi-approve-dialog").showModal();
  };
  const syncPackageDemonstrationReference = () => {
    const form=$("package-approve-form");
    const required=form.elements.demonstration_basis.value==="owner_tested";
    const reference=form.elements.demonstration_reference;
    reference.required=required;
    reference.disabled=!required;
    reference.placeholder=required?"Informe a referência verificável do teste próprio":"Disponível somente para teste próprio documentado";
    if(!required)reference.value="";
  };
  const openPackageApproval = (item) => {
    selectedPackage=item;
    const packageData=item.package||{},brief=packageData.brief||{};
    $("package-approve-label").textContent=item.id+" · "+brief.channel+" · versão "+item.version;
    const scenes=(packageData.scenes||[]).map(scene=>"Cena "+scene.order+" — "+scene.visual_direction+"\n"+scene.voice_over+"\nTexto: "+scene.on_screen_text).join("\n\n");
    const evidence=(brief.evidence||[]).map(value=>value.evidence_id+" · "+value.source+" · "+value.observed_at+"\n"+value.excerpt_or_value+"\nLimitação: "+(value.limitation||"UNKNOWN")).join("\n\n");
    $("package-preview").textContent=[
      "Problema: "+brief.problem,
      "Objetivo: "+brief.objective,
      "Ganchos:\n"+(packageData.hooks||[]).join("\n"),
      "Roteiro:\n"+(packageData.script||""),
      "Cenas:\n"+scenes,
      "Legenda:\n"+(packageData.caption||""),
      "CTA:\n"+(packageData.call_to_action||""),
      "Divulgação: "+(packageData.affiliate_disclosure||""),
      "Link: "+(brief.affiliate_url||"UNKNOWN"),
      "Quality gates: "+(packageData.quality_gates||[]).join(", "),
      "Avaliação determinística: "+(item.quality_evaluation?.status||"NOT_RUN"),
      "Bloqueios: "+(((item.quality_evaluation?.blockers)||[]).join(", ")||"Nenhum"),
      "Avisos: "+(((item.quality_evaluation?.warnings)||[]).join(", ")||"Nenhum"),
      "Verificações: "+((item.quality_evaluation?.checks)||[]).map(([name,status])=>name+"="+status).join(" · "),
      "Evidências:\n"+(evidence||"Nenhuma evidência registrada")
    ].join("\n\n");
    const form=$("package-approve-form");form.reset();
    form.elements.destination.value=brief.channel||"Instagram";
    syncPackageDemonstrationReference();
    $("package-approve-dialog").showModal();
  };
  const openContentEdit = (item) => {
    selectedContent=item;
    const form=$("content-edit-form"),channel=$("content-edit-channel");
    channel.replaceChildren();
    for(const name of Object.keys(item.channels||{})){const option=document.createElement("option");option.value=name;option.textContent=name;channel.append(option);}
    channel.value=Object.keys(item.channels||{})[0]||"";
    $("content-edit-label").textContent=item.id+" · versão "+item.version;
    const variant=item.channels[channel.value]||{};
    for(const key of ["title","description","script","caption","cta","visual","disclosure"])form.elements[key].value=variant[key]||"";
    $("content-edit-dialog").showModal();
  };
  const openContentApproval = (item) => {
    selectedContent=item;
    $("content-approve-label").textContent=item.id+" · versão "+item.version;
    const form=$("content-approve-form");form.reset();
    $("content-approve-dialog").showModal();
  };
  const openCampaignApproval = (item) => {
    selectedCampaign=item;
    $("campaign-approve-label").textContent=item.name+" · versão "+item.version;
    const form=$("campaign-approve-form");form.reset();
    $("campaign-approve-dialog").showModal();
  };
  const exportCampaign = async (item) => {
    const result=await api("/api/campaigns/"+encodeURIComponent(item.id)+"/export");
    const bytes=Uint8Array.from(atob(result.content_base64),character=>character.charCodeAt(0));
    const blob=new Blob([bytes],{type:"application/zip"});
    const url=URL.createObjectURL(blob),anchor=document.createElement("a");
    anchor.href=url;anchor.download=result.filename;document.body.append(anchor);anchor.click();anchor.remove();URL.revokeObjectURL(url);
  };
  const parseCsv = (source) => {
    const input=source.replace(/^\uFEFF/,""),rows=[];let row=[],field="",quoted=false;
    for(let i=0;i<input.length;i++){
      const char=input[i];
      if(quoted){
        if(char==="\"" && input[i+1]==="\""){field+="\"";i++;}
        else if(char==="\"")quoted=false;
        else field+=char;
      }else if(char==="\"" && field===""){quoted=true;}
      else if(char===","){row.push(field);field="";}
      else if(char==="\n" || char==="\r"){
        if(char==="\r" && input[i+1]==="\n")i++;
        row.push(field);field="";if(row.some(value=>value.trim()!==""))rows.push(row);row=[];
      }else field+=char;
    }
    if(quoted)throw new Error("CSV inválido: aspas não fechadas.");
    row.push(field);if(row.some(value=>value.trim()!==""))rows.push(row);
    if(rows.length<2)throw new Error("O CSV precisa conter cabeçalho e ao menos uma linha.");
    const headers=rows.shift().map(value=>value.trim());
    const required=["marketplace","report_id","row_id","period","source","clicks","orders_attributed","orders_approved","cancelled","commission_pending_cents","commission_approved_cents","commission_paid_cents"];
    if(new Set(headers).size!==headers.length || required.some(key=>!headers.includes(key)) || headers.some(key=>!required.includes(key)&&!["origin","native_origin_evidence","data_class","replaces_report_id","publication_id"].includes(key)))throw new Error("Cabeçalho CSV incompatível com o contrato ICS.");
    if(rows.length>200)throw new Error("Importe no máximo 200 linhas por lote.");
    return rows.map((values,index)=>{
      if(values.length!==headers.length)throw new Error("Quantidade de colunas inválida na linha "+(index+2)+".");
      const item=Object.fromEntries(headers.map((key,column)=>[key,values[column].trim()]));
      for(const key of ["clicks","orders_attributed","orders_approved","cancelled","commission_pending_cents","commission_approved_cents","commission_paid_cents"]){
        if(item[key]===""){item[key]=null;continue;}
        if(!/^\d+$/.test(item[key]))throw new Error("Campo "+key+" inválido na linha "+(index+2)+".");
        item[key]=Number(item[key]);if(!Number.isSafeInteger(item[key]))throw new Error("Valor fora do limite na linha "+(index+2)+".");
      }
      if(!item.origin)item.origin="UNKNOWN";
      if(!item.native_origin_evidence)item.native_origin_evidence=null;
      for(const key of ["data_class","replaces_report_id","publication_id"])if(!item[key])delete item[key];
      return item;
    });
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
  $("download-product-csv").addEventListener("click",()=>downloadProductTemplate("csv").catch(error=>showError(error.message)));
  $("download-product-xlsx").addEventListener("click",()=>downloadProductTemplate("xlsx").catch(error=>showError(error.message)));
  $("product-import-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const file=$("product-import-file").files[0];
    if(!file){showError("Selecione um arquivo CSV ou XLSX.");return;}
    const button=event.currentTarget.querySelector('button[type="submit"]');button.disabled=true;
    try{
      const content_base64=await fileToBase64(file);
      const preview=await apiWrite("/api/products/import","POST",{filename:file.name,content_base64,confirm:false});
      pendingProductImport={filename:file.name,content_base64};
      const body=$("product-import-preview-list");body.replaceChildren();
      for(const item of preview.items||[]){
        const tr=document.createElement("tr");
        [item.id,item.name,item.category,item.audience,String(item.evidence_count),item.status].forEach(value=>{
          const td=document.createElement("td");td.textContent=String(value);tr.append(td);
        });
        body.append(tr);
      }
      $("product-import-summary").textContent=preview.count+" candidato(s) validados em "+preview.filename+". Nenhum registro foi gravado.";
      $("product-import-preview").hidden=false;
      $("product-import-confirm").closest("label").hidden=false;
      $("confirm-product-import").hidden=false;$("cancel-product-import").hidden=false;
      $("product-import-confirm").checked=false;
      $("confirm-product-import").disabled=true;
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("product-import-confirm").addEventListener("change",event=>{
    $("confirm-product-import").disabled=!event.currentTarget.checked||!pendingProductImport;
  });
  $("confirm-product-import").addEventListener("click",async()=>{
    if(!pendingProductImport||!$("product-import-confirm").checked)return;
    const button=$("confirm-product-import");button.disabled=true;
    try{
      const result=await apiWrite("/api/products/import","POST",{
        filename:pendingProductImport.filename,content_base64:pendingProductImport.content_base64,confirm:true
      });
      $("product-import-summary").textContent=result.imported+" registro(s) processados. Todos permanecem como candidatos; nenhuma aprovação foi concedida.";
      pendingProductImport=null;$("product-import-form").reset();$("product-import-confirm").checked=false;
      $("product-import-confirm").closest("label").hidden=true;button.hidden=true;$("cancel-product-import").hidden=true;
      await render();
    }catch(error){showError(error.message);button.disabled=false;}
  });
  $("cancel-product-import").addEventListener("click",()=>{
    pendingProductImport=null;$("product-import-form").reset();$("product-import-preview").hidden=true;
    $("product-import-confirm").checked=false;$("confirm-product-import").disabled=true;
    $("product-import-confirm").closest("label").hidden=false;$("confirm-product-import").hidden=false;
    $("cancel-product-import").hidden=false;
  });
  $("campaign-source-import-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,file=$("campaign-source-file").files[0],button=form.querySelector('button[type="submit"]');
    if(!file){showError("Selecione o workbook original.");return;}
    if(file.name!=="ICS_Campanha_Afiliados_15-31_Dez_2026.xlsx"){
      showError("O nome do arquivo não corresponde ao workbook original esperado.");return;
    }
    if(file.size<1||file.size>2_000_000){
      showError("O workbook original deve ter entre 1 byte e 2 MB.");return;
    }
    if(!form.elements.source_import_confirm.checked){
      showError("Confirme que deseja preservar os registros-fonte no Store cloud.");return;
    }
    button.disabled=true;
    try{
      const result=await apiWrite("/api/campaign-import","POST",{
        filename:file.name,content_base64:await fileToBase64(file)
      });
      const imported=result.campaign_import||{},reconciliation=imported.reconciliation||{};
      const prefix=imported.idempotent?"Workbook já importado; nenhum duplicado foi criado. ":"Importação concluída. ";
      $("campaign-source-import-status").textContent=prefix+
        (reconciliation.selected_affiliate_links??imported.products??"UNKNOWN")+" links preservados · "+
        (reconciliation.schedule_rows??imported.schedule_rows??"UNKNOWN")+" linhas do calendário · "+
        (result.catalog_promotions??imported.catalog_promotions??0)+" promoções no catálogo · "+
        (reconciliation.product_identity_resolved??0)+" identidades verificadas. Dados comerciais ausentes permanecem UNKNOWN.";
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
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
  $("product-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    try{
      const payload={
        name:form.elements.name.value,category:form.elements.category.value,audience:form.elements.audience.value,
        image:form.elements.image.value.trim()||null,status:"candidate",
        evidence:[{url:form.elements.evidence_url.value,observed_at:form.elements.observed_at.value,
          fact:form.elements.fact.value,limitation:form.elements.limitation.value}]
      };
      const evidenceSourceId=form.elements.commercial_evidence_source_id?.value||"";
      if(evidenceSourceId){
        await apiWrite("/api/product-evidence-intake/"+encodeURIComponent(evidenceSourceId)+"/candidate","POST",{
          name:payload.name,category:payload.category,audience:payload.audience,confirm:true
        });
      }else{
        await apiWrite("/api/products","POST",payload);
      }
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("offer-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    const numericOrNull=value=>String(value||"").trim()===""?null:Number(value);
    const availableValue=form.elements.available.value;
    try{
      const payload={
        product_id:$("offer-product").value,marketplace:form.elements.marketplace.value,
        external_id:form.elements.external_id.value,url:form.elements.url.value,
        seller:form.elements.seller.value.trim()||null,price:numericOrNull(form.elements.price.value),
        commission_percent:numericOrNull(form.elements.commission_percent.value),
        available:availableValue===""?null:availableValue==="true",
        delivery:form.elements.delivery.value.trim()||null,criteria:{},
        evidence:[{url:form.elements.evidence_url.value,observed_at:form.elements.observed_at.value,
          fact:form.elements.fact.value,limitation:form.elements.limitation.value}]
      };
      await apiWrite("/api/offers","POST",payload);form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("link-offer").addEventListener("change",updateLinkChannels);
  $("offer-link-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const offer=ownerOffers.find(item=>item.id===$("link-offer").value);
    const channels=Array.from(form.querySelectorAll('input[name="link_channels"]:checked')).map(input=>input.value);
    if(!offer){showError("Selecione uma oferta.");return;}
    if(!channels.length){showError("Selecione ao menos um canal autorizado.");return;}
    button.disabled=true;
    try{
      await apiWrite("/api/offers/"+encodeURIComponent(offer.id)+"/link","PUT",{
        version:offer.version,affiliate_url:form.elements.affiliate_url.value,resolved_url:form.elements.resolved_url.value,
        note:form.elements.note.value,destination_matches:form.elements.destination_matches.checked,
        official_generator:form.elements.official_generator.checked,tag_preserved:form.elements.tag_preserved.checked,
        channel_allowed:form.elements.channel_allowed.checked,channels
      });
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("close-product-approve").addEventListener("click",()=>$("product-approve-dialog").close());
  $("product-approve-form").addEventListener("submit",async(event)=>{
    event.preventDefault();if(!selectedProduct)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    try{
      await apiWrite("/api/products/"+encodeURIComponent(selectedProduct.id)+"/approve","POST",{
        version:selectedProduct.version,identity_checked:form.elements.identity_checked.checked,
        evidence_checked:form.elements.evidence_checked.checked,category_checked:form.elements.category_checked.checked,
        rights_checked:form.elements.rights_checked.checked,owner_note:form.elements.owner_note.value
      });
      $("product-approve-dialog").close();selectedProduct=null;await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("pi-offer").addEventListener("change",()=>{
    const selectedOffer=$("pi-offer").value;
    $("pi-form").reset();
    $("pi-offer").value=selectedOffer;
    populatePiEvidence();
  });
  $("pi-form").elements.audience_fit_status.addEventListener("change",updatePiAudienceEvidenceControls);
  for(const [factor,prefix] of [
    ["seller_identity","seller"],["fulfillment_shipping","fulfillment"],
    ["return_policy","returns"],["product_quality","quality"],["marketplace_fees","fees"]
  ]){
    $("pi-form").elements["risk_"+prefix+"_status"].addEventListener("change",updatePiRiskEvidenceControls);
  }
  $("pi-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const offerId=$("pi-offer").value,context=evidenceForOffer(offerId);
    if(!context.offer||!context.product){showError("Selecione uma oferta vinculada a um produto.");return;}
    const decimal=(value,label,required=false)=>{
      const raw=String(value||"").trim().replace(",",".");
      if(!raw){if(required)throw new Error(label+" é obrigatório.");return null;}
      const parsed=Number(raw);if(!Number.isFinite(parsed))throw new Error(label+" deve ser numérico.");
      return raw;
    };
    try{
      const criteria=[];
      for(let index=1;index<=3;index++){
        const name=form.elements["criterion_name_"+index].value.trim();
        const weight=form.elements["criterion_weight_"+index].value;
        const score=form.elements["criterion_score_"+index].value;
        const refs=selectedValues($("pi-criterion-evidence-"+index));
        if(name||String(weight).trim()||String(score).trim()||refs.length){
          if(!name)throw new Error("Informe o nome do critério "+index+".");
          criteria.push({name,weight:decimal(weight,"Peso do critério "+index,true),score:decimal(score,"Nota do critério "+index),evidence_ids:refs,rationale:""});
        }
      }
      if(!criteria.length)throw new Error("Informe ao menos um critério.");
      const priceRef=$("pi-price-evidence").value,reviewRef=$("pi-review-evidence").value;
      const audience_fit={
        status:form.elements.audience_fit_status.value,
        target_segment:form.elements.audience_target_segment.value.trim(),
        main_customer_problem:form.elements.audience_main_customer_problem.value.trim(),
        purchase_context:form.elements.audience_purchase_context.value.trim(),
        demo_concept:form.elements.audience_demo_concept.value.trim(),
        differentiation:form.elements.audience_differentiation.value.trim(),
        evidence_ids:selectedValues($("pi-audience-evidence")),
        note:form.elements.audience_note.value.trim()
      };
      if(audience_fit.status==="documented"&&(!audience_fit.target_segment||!audience_fit.main_customer_problem||!audience_fit.evidence_ids.length||!audience_fit.note))throw new Error("Documente público e problema com segmento, fonte e nota.");
      if(audience_fit.status==="unknown"&&(audience_fit.target_segment||audience_fit.main_customer_problem||audience_fit.purchase_context||audience_fit.demo_concept||audience_fit.differentiation||audience_fit.evidence_ids.length||audience_fit.note))throw new Error("Limpe os campos de público enquanto permanecer UNKNOWN.");
      const risk_review={};
      for(const [factor,prefix] of [
        ["seller_identity","seller"],["fulfillment_shipping","fulfillment"],
        ["return_policy","returns"],["product_quality","quality"],["marketplace_fees","fees"]
      ]){
        const status=form.elements["risk_"+prefix+"_status"].value;
        const evidence_ids=selectedValues($("pi-risk-"+prefix+"-evidence"));
        const note=form.elements["risk_"+prefix+"_note"].value.trim();
        if(status==="documented"&&(!evidence_ids.length||!note))throw new Error("Documente "+factor+" com ao menos uma evidência e uma nota.");
        if(status==="not_applicable"&&(!note||evidence_ids.length))throw new Error("Justifique "+factor+" como não aplicável, sem anexar evidência.");
        if(status==="unknown"&&evidence_ids.length)throw new Error("Remova evidências de "+factor+" enquanto permanecer UNKNOWN.");
        risk_review[factor]={status,evidence_ids,note};
      }
      const payload={
        product_id:context.product.id,product_version:context.product.version,
        offer_id:context.offer.id,offer_version:context.offer.version,
        eligibility:form.elements.eligibility.value,
        eligibility_evidence_ids:form.elements.eligibility.value==="unknown"?[]:selectedValues($("pi-eligibility-evidence")),
        commission_source:form.elements.commission_source.value.trim()||null,
        commission_evidence_ids:context.offer.commission_percent==null?[]:selectedValues($("pi-commission-evidence")),
        media_rights_notes:form.elements.media_rights_notes.value.trim()||null,
        media_rights_evidence_ids:form.elements.media_rights_notes.value.trim()?selectedValues($("pi-media-evidence")):[],
        price_observed_at:priceRef?context.byId.get(priceRef)?.observed_at:null,
        price_evidence_ids:priceRef?[priceRef]:[],
        review_observed_at:reviewRef?context.byId.get(reviewRef)?.observed_at:null,
        review_evidence_ids:reviewRef?[reviewRef]:[],
        audience_fit,
        risk_review,
        criteria,shortlist_threshold:decimal(form.elements.shortlist_threshold.value,"Nota mínima",true)
      };
      button.disabled=true;
      const response=await fetch("/api/product-intelligence",{method:"POST",headers:{Authorization:"Bearer "+accessToken,"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(payload),cache:"no-store"});
      const result=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(result.error||"Não foi possível registrar a avaliação ("+response.status+").");
      const assessment=result.assessment.assessment||{};
      const panel=$("pi-result");panel.hidden=false;
      panel.textContent="Avaliação registrada: "+String(assessment.decision||"UNKNOWN").toUpperCase()+" · nota "+(assessment.score??"UNKNOWN")+" · cobertura "+(assessment.coverage??"UNKNOWN")+" · público: "+(result.assessment.inputs?.audience_fit?.status||"unknown")+" · revisão de riscos: "+(result.assessment.inputs?.risk_review_status||"INCOMPLETE")+(assessment.blocking_gates?.length?" · bloqueios: "+assessment.blocking_gates.join(", "):"");
      await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("pilot-economics-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]'),status=$("pilot-economics-result");
    const data=new FormData(form),get=key=>String(data.get(key)||"").trim();
    button.disabled=true;status.textContent="Calculando…";
    try{
      const payload={result_id:get("result_id"),result_version:Number(get("result_version")),
        fixed_cost_cents:Number(get("fixed_cost_cents")),variable_cost_cents:Number(get("variable_cost_cents")),
        production_minutes:Number(get("production_minutes"))};
      if(Object.values(payload).some(value=>!Number.isSafeInteger(value)||value<0))throw new Error("Informe números inteiros não negativos.");
      if(!payload.result_id||payload.result_version<1)throw new Error("Identificador e versão são obrigatórios.");
      const response=await apiWrite("/api/results/pilot-economics","POST",payload);
      const result=response.economics;
      if(!result||result.ranking_eligible!==false||result.independently_verified!==false)throw new Error("Resposta inesperada.");
      const brl=value=>value===null?"Desconhecido":(value/100).toLocaleString("pt-BR",{style:"currency",currency:"BRL"});
      status.textContent="Contribuição de caixa reportada: "+brl(result.reported_cash_contribution_cents)+". Custos: "+brl(result.total_cost_cents)+". Resultado não verificado; ranking inalterado.";
    }catch(error){status.textContent="Cálculo bloqueado: "+error.message;}
    finally{button.disabled=false;}
  });
  const conditionalRules=$("conditional-rules");
  const addConditionalRule=()=>{
    if(conditionalRules.children.length>=20)return;
    const row=document.createElement("fieldset");
    const legend=document.createElement("legend");legend.textContent="Regra hipotética";row.append(legend);
    for(const [key,label,type] of [["rule_id","Identificador","text"],["marketplace","Marketplace (nome cadastrado)","text"],["category","Categoria (vazio = qualquer)","text"],["buyer_profile","Perfil exigido (vazio = qualquer)","text"],["campaign","Campanha exigida (vazio = qualquer)","text"],["rate","Comissão (%)","number"],["valid_from","Início UTC","datetime-local"],["valid_until","Fim UTC","datetime-local"],["evidence_id","ID da evidência","text"],["evidence_version","Versão da evidência","number"],["evidence_hash","Hash da evidência","text"]]){
      const wrapper=document.createElement("label"),input=document.createElement("input");
      wrapper.textContent=label;input.type=type;input.dataset.key=key;
      if(key==="rate"){input.min="0";input.max="100";input.step="0.01";}
      if(key==="evidence_version"){input.min="1";input.step="1";}
      wrapper.append(input);row.append(wrapper);
    }
    const picker=document.createElement("select"),load=document.createElement("button"),status=document.createElement("p");
    load.type="button";load.textContent="Consultar evidências";status.setAttribute("role","status");
    let options=[];
    load.addEventListener("click",async()=>{
      load.disabled=true;picker.replaceChildren();options=[];
      try{
        const result=await api("/api/profitability/evidence-options");
        options=result.options||[];
        const empty=document.createElement("option");empty.value="";empty.textContent="Selecione uma evidência";picker.append(empty);
        options.forEach((item,index)=>{const option=document.createElement("option");option.value=String(index);option.textContent=item.marketplace+" · "+item.title+" · "+(item.valid_until||"validade desconhecida")+(item.conflict?" · conflito":"");picker.append(option);});
        status.textContent=options.length+" referência(s). A taxa não está verificada.";
      }catch(error){status.textContent="Consulta bloqueada: "+error.message;}
      finally{load.disabled=false;}
    });
    picker.addEventListener("change",()=>{
      if(picker.value==="")return;
      const item=options[Number(picker.value)];if(!item)return;
      for(const [key,value] of Object.entries({marketplace:item.marketplace,evidence_id:item.reference.id,evidence_version:item.reference.version,evidence_hash:item.reference.hash}))row.querySelector('[data-key="'+key+'"]').value=value;
    });
    row.append(load,picker,status);
    const remove=document.createElement("button");remove.type="button";remove.textContent="Remover regra";remove.addEventListener("click",()=>row.remove());row.append(remove);conditionalRules.append(row);
  };
  $("conditional-add-rule").addEventListener("click",addConditionalRule);
  addConditionalRule();
  $("conditional-profitability-run").addEventListener("click",async event=>{
    const button=event.currentTarget,form=$("profitability-form"),output=$("conditional-profitability-result");
    output.replaceChildren();
    if(!form.reportValidity())return;
    button.disabled=true;
    try{
      const utc=value=>{if(!value)throw new Error("Informe todas as datas UTC.");return new Date(value+"Z").toISOString();};
      const optional=value=>value.trim()||null;
      const data={as_of:utc($("conditional-as-of").value),buyer_profile:optional($("conditional-buyer").value),campaign:optional($("conditional-campaign").value),rules:[],references:Object.create(null)};
      for(const row of conditionalRules.children){
        const v=key=>row.querySelector('[data-key="'+key+'"]').value.trim();
        const rate=Number(v("rate")),version=Number(v("evidence_version")),id=v("rule_id");
        if(!id||!v("marketplace")||!v("rate")||!Number.isFinite(rate)||rate<0||rate>100||!v("evidence_id")||!Number.isSafeInteger(version)||version<1||!v("evidence_hash"))throw new Error("Preencha os campos obrigatórios da regra e evidência.");
        if(Object.hasOwn(data.references,id))throw new Error("Identificador de regra duplicado.");
        data.rules.push({rule_id:id,conditions:{marketplace:v("marketplace"),category:optional(v("category")),buyer_profile:optional(v("buyer_profile")),campaign:optional(v("campaign"))},commission_rate_bps:Math.round(rate*100),valid_from:utc(v("valid_from")),valid_until:utc(v("valid_until")),source_ref:id});
        data.references[id]={kind:"research_evidence",id:v("evidence_id"),version,hash:v("evidence_hash")};
      }
      if(!data.rules.length)throw new Error("Adicione pelo menos uma regra.");
      const selected=form.elements.offer_id.selectedOptions[0];
      const payload={...data,offer_id:selected.value,offer_version:Number(selected.dataset.version)};
      for(const [key,name] of Object.entries({production_cost_cents:"production_cost",promotion_cost_cents:"promotion_cost",marketplace_fee_cents:"marketplace_fee",payment_processing_cost_cents:"payment_processing_cost",shipping_cost_cents:"shipping_cost",return_reserve_cents:"return_reserve",tax_cost_cents:"tax_cost",other_operating_cost_cents:"other_cost"})){
        const raw=form.elements[name].value,value=Number(raw);
        if(!raw.trim()||!Number.isFinite(value)||value<0)throw new Error("Informe todos os custos.");
        payload[key]=Math.round(value*100);
      }
      const result=await apiWrite("/api/profitability/conditional","POST",payload),analysis=result.analysis;
      const money=value=>new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format(value/100);
      const line=value=>{const p=document.createElement("p");p.textContent=value;output.append(p);};
      line("Cenários hipotéticos — sem aprovação comercial ou alteração do ranking.");
      for(const scenario of analysis.comparison?.scenarios||[])line(scenario.label+" · Comissão bruta: "+money(scenario.estimate.estimated_gross_commission_cents)+" · Contribuição líquida: "+money(scenario.estimate.estimated_net_contribution_cents));
      for(const item of [...(analysis.blocked||[]),...(analysis.matching?.excluded||[])])line(item.rule_id+" · "+item.reason);
      for(const id of analysis.matching?.unresolved||[])line(id+" · Contexto desconhecido");
      if(!analysis.comparison)line("Nenhum cenário com evidência vinculada.");
    }catch(error){output.textContent="Comparação bloqueada: "+error.message;}
    finally{button.disabled=false;}
  });
  $("profitability-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const selected=form.elements.offer_id.selectedOptions[0];
    if(!selected||!selected.value)return;
    const toCents=name=>{const value=Number(form.elements[name].value);if(!Number.isFinite(value)||value<0)throw new Error("Informe custos válidos e não negativos.");return Math.round(value*100);};
    button.disabled=true;
    try{
      const payload={offer_id:selected.value,offer_version:Number(selected.dataset.version),production_cost_cents:toCents("production_cost"),promotion_cost_cents:toCents("promotion_cost"),marketplace_fee_cents:toCents("marketplace_fee"),payment_processing_cost_cents:toCents("payment_processing_cost"),shipping_cost_cents:toCents("shipping_cost"),return_reserve_cents:toCents("return_reserve"),tax_cost_cents:toCents("tax_cost"),other_operating_cost_cents:toCents("other_cost")};
      const response=await fetch("/api/profitability",{method:"POST",headers:{Authorization:"Bearer "+accessToken,"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify(payload),cache:"no-store"});
      const result=await response.json().catch(()=>({}));
      if(!response.ok)throw new Error(result.error||"Não foi possível calcular o cenário ("+response.status+").");
      const estimate=result.analysis.estimate;
      const money=value=>new Intl.NumberFormat("pt-BR",{style:"currency",currency:"BRL"}).format(value/100);
      const panel=$("profitability-result");panel.hidden=false;panel.textContent="Comissão bruta estimada: "+money(estimate.estimated_gross_commission_cents)+" · Deduções informadas: "+money(estimate.estimated_operating_costs_cents)+" · Contribuição estimada: "+money(estimate.estimated_net_contribution_cents)+" · Margem sobre a comissão: "+(estimate.estimated_contribution_margin_percent===null?"não definida":estimate.estimated_contribution_margin_percent+"%")+". Cenário com valores informados pelo operador; não é pagamento confirmado.";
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
  $("close-pi-approve").addEventListener("click",()=>$("pi-approve-dialog").close());
  $("pi-approve-form").addEventListener("submit",async(event)=>{
    event.preventDefault();if(!selectedPiAssessment)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    try{
      await apiWrite("/api/product-intelligence/"+encodeURIComponent(selectedPiAssessment.id)+"/approve","POST",{
        version:selectedPiAssessment.version,evidence_checked:form.elements.evidence_checked.checked,
        eligibility_checked:form.elements.eligibility_checked.checked,commission_checked:form.elements.commission_checked.checked,
        media_rights_checked:form.elements.media_rights_checked.checked,scoring_checked:form.elements.scoring_checked.checked,
        unknowns_acknowledged:form.elements.unknowns_acknowledged.checked,owner_note:form.elements.owner_note.value
      });
      $("pi-approve-dialog").close();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("package-product").addEventListener("change",updatePackageOffers);
  $("package-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const product=ownerProducts.find(item=>item.id===$("package-product").value);
    const offer=ownerOffers.find(item=>item.id===$("package-offer").value);
    if(!product||!offer){showError("Selecione produto e oferta com shortlist Product Intelligence aprovada.");return;}
    button.disabled=true;
    try{
      await apiWrite("/api/content-packages","POST",{
        product_id:product.id,product_version:product.version,offer_id:offer.id,offer_version:offer.version,
        problem:form.elements.problem.value,objective:form.elements.objective.value,
        channel:form.elements.channel.value,duration_seconds:Number(form.elements.duration_seconds.value)
      });
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("package-approve-form").elements.demonstration_basis.addEventListener("change",syncPackageDemonstrationReference);
  $("close-package-approve").addEventListener("click",()=>$("package-approve-dialog").close());
  $("package-approve-form").addEventListener("submit",async(event)=>{
    event.preventDefault();if(!selectedPackage)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    try{
      await apiWrite("/api/content-packages/"+encodeURIComponent(selectedPackage.id)+"/approve","POST",{
        version:selectedPackage.version,destination:form.elements.destination.value,
        claims_checked:form.elements.claims_checked.checked,rights_checked:form.elements.rights_checked.checked,
        disclosure_checked:form.elements.disclosure_checked.checked,destination_checked:form.elements.destination_checked.checked,
        rights_note:form.elements.rights_note.value,
        editorial_review:{
          point_of_view:form.elements.point_of_view.value,
          original_value:form.elements.original_value.value,
          editorial_identity:form.elements.editorial_identity.value,
          series_context:form.elements.series_context.value,
          demonstration_basis:form.elements.demonstration_basis.value,
          demonstration_note:form.elements.demonstration_note.value,
          demonstration_reference:form.elements.demonstration_reference.value.trim()||null,
          point_of_view_checked:form.elements.point_of_view_checked.checked,
          original_value_checked:form.elements.original_value_checked.checked,
          editorial_identity_checked:form.elements.editorial_identity_checked.checked,
          series_context_checked:form.elements.series_context_checked.checked,
          claim_proportionality_checked:form.elements.claim_proportionality_checked.checked,
          no_fabricated_experience_checked:form.elements.no_fabricated_experience_checked.checked,
          no_fabricated_social_proof_checked:form.elements.no_fabricated_social_proof_checked.checked,
          no_mass_template_checked:form.elements.no_mass_template_checked.checked
        }
      });
      $("package-approve-dialog").close();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("content-product").addEventListener("change",updateContentOffers);
  $("content-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const channels=Array.from(form.querySelectorAll('input[name="content_channels"]:checked')).map(input=>input.value);
    if(!channels.length){showError("Selecione ao menos um canal.");return;}
    button.disabled=true;
    try{
      await apiWrite("/api/content","POST",{product_id:$("content-product").value,offer_id:$("content-offer").value,channels});
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("close-content-edit").addEventListener("click",()=>$("content-edit-dialog").close());
  $("content-edit-channel").addEventListener("change",()=>{
    if(!selectedContent)return;const variant=selectedContent.channels[$("content-edit-channel").value]||{},form=$("content-edit-form");
    for(const key of ["title","description","script","caption","cta","visual","disclosure"])form.elements[key].value=variant[key]||"";
  });
  $("content-edit-form").addEventListener("submit",async(event)=>{
    event.preventDefault();if(!selectedContent)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]'),channel=form.elements.channel.value,old=selectedContent.channels[channel]||{},changes={};
    for(const key of ["title","description","script","caption","cta","visual","disclosure"]){
      const value=form.elements[key].value;
      if(value!==old[key] && value.trim()!=="")changes[key]=value;
    }
    if(!Object.keys(changes).length){showError("Nenhuma alteração válida foi informada.");return;}
    button.disabled=true;
    try{
      await apiWrite("/api/content/"+encodeURIComponent(selectedContent.id),"PUT",{version:selectedContent.version,channel,changes});
      $("content-edit-dialog").close();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("close-content-approve").addEventListener("click",()=>$("content-approve-dialog").close());
  $("content-approve-form").addEventListener("submit",async(event)=>{
    event.preventDefault();if(!selectedContent)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    button.disabled=true;
    try{
      await apiWrite("/api/content/"+encodeURIComponent(selectedContent.id)+"/approve","POST",{
        version:selectedContent.version,claims_checked:form.elements.claims_checked.checked,
        rights_checked:form.elements.rights_checked.checked,disclosure_checked:form.elements.disclosure_checked.checked,
        link_checked:form.elements.link_checked.checked,rights_note:form.elements.rights_note.value
      });
      $("content-approve-dialog").close();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("campaign-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const content_ids=selectedValues($("campaign-contents"));
    const partners=Array.from(form.querySelectorAll('input[name="partners"]:checked')).map(input=>input.value);
    if(!content_ids.length||!partners.length){showError("Selecione conteúdos aprovados e ao menos uma parceira.");return;}
    button.disabled=true;
    try{await apiWrite("/api/campaigns","POST",{name:form.elements.name.value,content_ids,partners});form.reset();await render();}
    catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("close-campaign-approve").addEventListener("click",()=>$("campaign-approve-dialog").close());
  $("campaign-approve-form").addEventListener("submit",async(event)=>{
    event.preventDefault();if(!selectedCampaign)return;
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    try{
      await apiWrite("/api/campaigns/"+encodeURIComponent(selectedCampaign.id)+"/approve","POST",{
        version:selectedCampaign.version,destinations_checked:form.elements.destinations_checked.checked
      });
      $("campaign-approve-dialog").close();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("openpost-campaign").addEventListener("change",updateOpenPostPackageOptions);
  $("openpost-draft-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector("button[type='submit']");
    const campaign=ownerCampaigns.find(item=>item.id===form.elements.campaign_id.value);
    const packageId=form.elements.content_package_id.value;
    if(!campaign||!campaign.approval||campaignHasStaleContent(campaign)||!(campaign.contents||[]).some(ref=>ref.kind==="content_package"&&ref.id===packageId)){
      showError("Selecione uma campanha aprovada e um pacote Content Engine vigente.");return;
    }
    button.disabled=true;
    try{
      const result=await apiWrite("/api/openpost/drafts","POST",{campaign_id:campaign.id,content_package_id:packageId});
      const status=$("openpost-draft-status");status.hidden=false;
      status.textContent=result.draft.status==="DRAFT_CREATED"?"Rascunho criado no OpenPost. Nenhum conteúdo foi agendado ou publicado.":"Solicitação registrada com estado "+result.draft.status+". Verifique a reconciliação antes de repetir.";
      await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("openpost-draft-list").addEventListener("click",async(event)=>{
    const button=event.target.closest("button[data-openpost-retry]");if(!button)return;
    button.disabled=true;
    try{
      const result=await apiWrite("/api/openpost/drafts/"+encodeURIComponent(button.dataset.openpostRetry)+"/retry","POST",{expected_version:Number(button.dataset.version)});
      const status=$("openpost-draft-status");status.hidden=false;
      status.textContent="Reconciliação concluída: "+result.draft.status+". Nenhum conteúdo foi agendado ou publicado.";
      await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("publication-campaign").addEventListener("change",updatePublicationContentOptions);
  $("publication-content").addEventListener("change",updatePublicationContentOptions);
  $("publication-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const campaign=ownerCampaigns.find(item=>item.id===form.elements.campaign_id.value);
    const contentId=form.elements.content_id.value;
    if(!campaign||!campaign.approval||campaignHasStaleContent(campaign)||!(campaign.contents||[]).some(ref=>ref.id===contentId)){
      showError("Selecione uma campanha aprovada e um conteúdo ainda vigente.");return;
    }
    const publishedAt=new Date(form.elements.published_at.value);
    if(Number.isNaN(publishedAt.getTime())){showError("Informe uma data e hora válidas.");return;}
    button.disabled=true;
    try{
      await apiWrite("/api/publications","POST",{
        campaign_id:campaign.id,content_id:contentId,channel:form.elements.channel.value,
        published_at:publishedAt.toISOString(),url:form.elements.url.value,
        responsible:form.elements.responsible.value,source_note:form.elements.source_note.value
      });
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("result-import-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]'),file=$("result-csv").files[0];
    if(!file){showError("Selecione o CSV do relatório oficial.");return;}
    button.disabled=true;
    try{
      const rows=parseCsv(await file.text());await apiWrite("/api/results","POST",{rows});
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });
  $("reconciliation-form").addEventListener("submit",async(event)=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const source=ownerResults.find(item=>item.id===$("reconciliation-result").value);
    if(!source){showError("Selecione uma linha de resultado importada.");return;}
    const amount=Number(form.elements.amount_cents.value);
    if(!Number.isSafeInteger(amount)||amount<0){showError("Informe o valor em centavos inteiros.");return;}
    button.disabled=true;
    try{
      await apiWrite("/api/reconciliation","POST",{
        marketplace:source.marketplace,report_id:source.report_id,row_id:source.row_id,
        status:form.elements.status.value,amount_cents:amount,observed_at:form.elements.observed_at.value,
        evidence_url:form.elements.evidence_url.value,external_reference:form.elements.external_reference.value,
        evidence_note:form.elements.evidence_note.value
      });
      form.reset();await render();
    }catch(error){showError(error.message);}finally{button.disabled=false;}
  });

  const renderResearchWorkspace = (research) => {
    const root=$("research-candidates");root.replaceChildren();root.hidden=false;
    const items=research.items||[],evs=new Map((research.evidences||[]).map(x=>[x.id,x]));
    const srcs=new Map((research.sources||[]).map(x=>[x.id,x]));
    if(!items.length){const p=document.createElement("p");p.className="footnote";p.textContent="Nenhum candidato disponível. Estado: "+research.run.status+" · "+(research.run.limitation||"");root.append(p);return;}
    const heading=document.createElement("h3");heading.textContent="Candidatos para revisão ("+items.length+")";root.append(heading);
    for(const row of items){
      const c=row.candidate,fit=row.indicators?.fit||{},obs=c.observations||[],get=f=>obs.find(o=>o.field===f);
      const card=document.createElement("article");card.className="dialog-card";
      const title=document.createElement("h3");title.textContent=(get("name")?.value||"Produto sem nome")+" — "+(get("variant")?.value||"variante UNKNOWN");card.append(title);
      const selectionLabel=document.createElement("label"),selection=document.createElement("input");
      selection.type="checkbox";selection.name="promotion_candidate";selection.value=c.id;
      selection.dataset.version=String(c.version);selection.dataset.hash=c.record_hash;
      selection.disabled=fit.state!=="COMPARABLE"||c.decision?.status==="REJECTED";
      selectionLabel.append(selection,document.createTextNode(" Selecionar para agrupar com ofertas do mesmo produto"));
      card.append(selectionLabel);
      const meta=document.createElement("p");meta.className="footnote";meta.textContent=c.id+" · "+c.marketplace+" · "+fit.state+" · cobertura "+(fit.coverage??0)+" · nota "+(fit.comparison_score??fit.score??"UNKNOWN");card.append(meta);
      const evidenceList=document.createElement("div");evidenceList.className="stack";
      for(const o of obs){const e=evs.get(o.evidence_id),src=e?srcs.get(e.source_id):null,line=document.createElement("div");line.className="pi-criterion";
        const label=document.createElement("label"),check=document.createElement("input");check.type="checkbox";check.name="verified_fields";check.value=o.field;check.checked=o.verified===true;label.append(check,document.createTextNode(" Conferi "+o.field+": "+(o.value===null?"UNKNOWN":String(o.value))));line.append(label);
        const quote=document.createElement("p");quote.className="footnote";quote.textContent="Trecho: "+(o.quote||"não disponível");line.append(quote);
        const source=document.createElement("p");source.className="footnote";source.textContent="Fonte: "+(e?.url||"UNKNOWN")+" · "+(src?.title||"")+" · observado: "+(o.observed_at||"UNKNOWN")+" · método: "+(o.method||"UNKNOWN")+" · validade: "+(o.valid_until||"não informada")+" · conflito: "+String(o.conflict===true);line.append(source);evidenceList.append(line);}
      card.append(evidenceList);
      const review=document.createElement("div");review.className="stack";
      const rh=document.createElement("strong");rh.textContent="Revisão humana";review.append(rh);
      const addCheck=(n,t,v=false)=>{const l=document.createElement("label"),i=document.createElement("input");i.type="checkbox";i.name=n;i.checked=v;l.append(i,document.createTextNode(" "+t));review.append(l);};
      const addScore=(n,t,v)=>{const l=document.createElement("label");l.textContent=t;const i=document.createElement("input");i.type="number";i.min="0";i.max="100";i.step="1";i.name=n;i.value=v??"";l.append(i);review.append(l);};
      addCheck("sources_checked","Conferi as fontes originais");
      for(const k of ["need","identity","delivery"]){addCheck(k+"_checked",k==="need"?"Avaliei aderência à necessidade":k==="identity"?"Confirmei identidade e variante":"Conferi a entrega");addScore(k+"_score","Nota "+k+" (0–100)",c.review?.[k+"_score"]);}
      addCheck("eligibility_checked","Conferi elegibilidade do programa",c.review?.eligibility_checked===true);
      addCheck("channel_checked","Conferi canal permitido",c.review?.channel_checked===true);
      const cl=document.createElement("label");cl.textContent="Canal";const select=document.createElement("select");select.name="channel";
      for(const v of ["Instagram","Facebook","TikTok","YouTube","WhatsApp"]){const o=document.createElement("option");o.value=v;o.textContent=v;if(c.review?.channel===v)o.selected=true;select.append(o);}cl.append(select);review.append(cl);
      const nl=document.createElement("label");nl.textContent="Justificativa do proprietário";const note=document.createElement("textarea");note.name="note";note.maxLength=1000;note.required=true;note.value=c.review?.note||"";nl.append(note);review.append(nl);
      const actions=document.createElement("div");actions.className="dialog-actions";
      const save=document.createElement("button");save.type="button";save.className="button primary";save.textContent="Salvar revisão";
      save.addEventListener("click",async()=>{const p={id:c.id,version:c.version,note:note.value.trim(),sources_checked:review.querySelector('[name="sources_checked"]').checked,verified_fields:Array.from(review.querySelectorAll('[name="verified_fields"]:checked')).map(x=>x.value)};
        for(const k of ["need","identity","delivery"]){const checked=review.querySelector('[name="'+k+'_checked"]').checked,raw=review.querySelector('[name="'+k+'_score"]').value;p[k+"_checked"]=checked;if(checked){if(raw===""){showError("Informe a nota de "+k+".");return;}p[k+"_score"]=Number(raw);}}
        for(const k of ["eligibility","channel"])p[k+"_checked"]=review.querySelector('[name="'+k+'_checked"]').checked;p.channel=select.value;
        if(!p.sources_checked||!p.note){showError("Conferência das fontes e justificativa são obrigatórias.");return;}save.disabled=true;
        try{await apiWrite("/api/research/"+encodeURIComponent(research.brief.id)+"/review","POST",p);const fresh=await api("/api/research/"+encodeURIComponent(research.brief.id));$("research-result").textContent="Revisão salva: "+c.id;renderResearchWorkspace(fresh.research);}catch(e){showError("Falha na revisão: "+e.message);}finally{save.disabled=false;}});actions.append(save);
      const reject=document.createElement("button");reject.type="button";reject.className="button quiet";reject.textContent="Rejeitar";
      reject.addEventListener("click",async()=>{if(!note.value.trim()){showError("Informe o motivo da rejeição.");return;}reject.disabled=true;try{await apiWrite("/api/research/"+encodeURIComponent(research.brief.id)+"/reject","POST",{id:c.id,version:c.version,hash:c.record_hash,note:note.value.trim()});const fresh=await api("/api/research/"+encodeURIComponent(research.brief.id));$("research-result").textContent="Candidato rejeitado: "+c.id;renderResearchWorkspace(fresh.research);}catch(e){showError("Falha na rejeição: "+e.message);}finally{reject.disabled=false;}});actions.append(reject);
      const promote=document.createElement("button");promote.type="button";promote.className="button primary";promote.textContent="Aprovar e promover ao catálogo";promote.disabled=fit.state!=="COMPARABLE"||c.decision?.status==="REJECTED";
      promote.addEventListener("click",async()=>{if(!window.confirm("Confirma a criação deste produto e oferta no catálogo?"))return;promote.disabled=true;try{const result=await apiWrite("/api/research/"+encodeURIComponent(research.brief.id)+"/promote","POST",{approved:true,candidates:[{id:c.id,version:c.version,hash:c.record_hash}]});$("research-result").textContent="Promoção concluída: "+(result.promotion?.id||c.id);const fresh=await api("/api/research/"+encodeURIComponent(research.brief.id));renderResearchWorkspace(fresh.research);await render();}catch(e){showError("Promoção bloqueada: "+e.message);}finally{promote.disabled=false;}});actions.append(promote);
      review.append(actions);card.append(review);root.append(card);
    }
    const groupActions=document.createElement("div");groupActions.className="dialog-card";
    const groupTitle=document.createElement("strong");groupTitle.textContent="Promoção conjunta";
    const groupNote=document.createElement("p");groupNote.className="footnote";groupNote.textContent="Selecione candidatos da mesma identidade de produto, por exemplo a mesma oferta encontrada em marketplaces diferentes. O servidor valida identidade, evidências, versão e elegibilidade antes de criar um produto e suas ofertas.";
    const groupButton=document.createElement("button");groupButton.type="button";groupButton.className="button primary";groupButton.textContent="Aprovar candidatos selecionados e criar ofertas";
    groupButton.addEventListener("click",async()=>{
      const selected=Array.from(root.querySelectorAll('[name="promotion_candidate"]:checked'));
      if(!selected.length||selected.length>5){showError("Selecione de 1 a 5 candidatos comparáveis.");return;}
      const candidates=selected.map(x=>({id:x.value,version:Number(x.dataset.version),hash:x.dataset.hash}));
      if(!window.confirm("Confirma a promoção conjunta de "+candidates.length+" candidato(s), criando um produto e suas ofertas?"))return;
      groupButton.disabled=true;
      try{
        const result=await apiWrite("/api/research/"+encodeURIComponent(research.brief.id)+"/promote","POST",{approved:true,candidates});
        $("research-result").textContent="Promoção conjunta concluída: "+(result.promotion?.id||"registrada")+". Produtos e ofertas criados.";
        const fresh=await api("/api/research/"+encodeURIComponent(research.brief.id));renderResearchWorkspace(fresh.research);await render();await loadResearchHistory();
      }catch(error){showError("Promoção conjunta bloqueada: "+error.message);}finally{groupButton.disabled=false;}
    });
    groupActions.append(groupTitle,groupNote,groupButton);root.append(groupActions);
  };

  const loadResearchHistory = async () => {
    const button=$("research-history-load"),root=$("research-history");
    button.disabled=true;root.hidden=false;root.replaceChildren();
    try{
      const response=await api("/api/research/requests"),rows=response.requests||[];
      if(!rows.length){const empty=document.createElement("p");empty.className="footnote";empty.textContent="Nenhuma pesquisa anterior registrada.";root.append(empty);return;}
      for(const row of rows){
        const item=document.createElement("div");item.className="pi-criterion";
        const summary=document.createElement("div");
        const title=document.createElement("strong");title.textContent=row.need+" · "+row.category;summary.append(title);
        const meta=document.createElement("p");meta.className="footnote";
        meta.textContent=row.request_id+" · "+row.status+" · candidatos: "+row.candidate_count+" · fontes: "+row.evidence_count+" · "+row.created_at;summary.append(meta);
        if(row.limitation){const limitation=document.createElement("p");limitation.className="footnote";limitation.textContent=row.limitation;summary.append(limitation);}
        const open=document.createElement("button");open.type="button";open.className="button quiet";open.textContent="Abrir pesquisa";
        open.addEventListener("click",async()=>{open.disabled=true;try{const detail=await api("/api/research/"+encodeURIComponent(row.request_id));const research=detail.research;const run=research.run||{};$("research-result").hidden=false;$("research-result").textContent="Pesquisa "+run.status+" · fontes: "+research.sources.length+" · candidatos: "+research.items.length+(run.limitation?" · "+run.limitation:"");$("research-detail").hidden=true;renderResearchWorkspace(research);}catch(error){showError("Não foi possível abrir a pesquisa: "+error.message);}finally{open.disabled=false;}});
        item.append(summary,open);root.append(item);
      }
    }catch(error){const p=document.createElement("p");p.className="footnote";p.textContent="Histórico indisponível: "+error.message;root.append(p);}
    finally{button.disabled=false;}
  };
  $("research-history-load").addEventListener("click",loadResearchHistory);
  $("research-request-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const marketplaces=Array.from(form.querySelectorAll('input[name="research_marketplaces"]:checked')).map(item=>item.value);
    const minPrice=Number(form.elements.min_price.value),maxPrice=Number(form.elements.max_price.value);
    if(!marketplaces.length){showError("Selecione ao menos um marketplace.");return;}
    if(!Number.isFinite(minPrice)||!Number.isFinite(maxPrice)||minPrice<0||maxPrice<minPrice){showError("Revise a faixa de preços informada.");return;}
    const requestId="RI-"+random(12);
    button.disabled=true;
    $("research-result").hidden=false;
    $("research-result").textContent="Registrando solicitação de pesquisa…";
    $("research-detail").hidden=true;
    try{
      await apiWrite("/api/research/requests","POST",{
        request_id:requestId,need:form.elements.need.value.trim(),category:form.elements.category.value,
        audience:form.elements.audience.value.trim(),segment:form.elements.segment.value,
        min_price:minPrice,max_price:maxPrice,currency:"BRL",marketplaces,locality:"Brasil"
      });
      $("research-result").textContent="Solicitação "+requestId+" registrada. Executando pesquisa autorizada…";
      await apiWrite("/api/research/"+encodeURIComponent(requestId)+"/run","POST",{});
      const response=await api("/api/research/"+encodeURIComponent(requestId));
      const run=response.research.run||{},items=response.research.items||[],sources=response.research.sources||[];
      $("research-result").textContent="Pesquisa "+String(run.status||"UNKNOWN")+" · fontes: "+sources.length+" · candidatos: "+items.length+
        (run.limitation?" · "+run.limitation:"");
      $("research-detail").hidden=true;
      renderResearchWorkspace(response.research);
      await loadResearchHistory();
    }catch(error){
      $("research-result").textContent="Pesquisa não concluída: "+error.message;
    }finally{button.disabled=false;}
  });
  const secureOidcEndpoint = (value) => {
    let endpoint;
    try { endpoint=new URL(value); } catch (_) { throw new Error("Metadados OIDC inválidos."); }
    if(endpoint.protocol!=="https:" || endpoint.username || endpoint.password) throw new Error("Endpoints OIDC devem usar HTTPS.");
    return endpoint.toString();
  };
  const login = async () => {
    const discovery=await fetch((config.issuer.endsWith("/")?config.issuer.slice(0,-1):config.issuer)+"/.well-known/openid-configuration",{cache:"no-store",redirect:"error"});
    if(!discovery.ok) throw new Error("Não foi possível obter a configuração do provedor de identidade.");
    const oidc=await discovery.json();
    if(oidc.issuer!==config.issuer || !oidc.authorization_endpoint || !oidc.token_endpoint) throw new Error("Metadados OIDC inválidos.");
    const authorizationEndpoint=secureOidcEndpoint(oidc.authorization_endpoint);
    const tokenEndpoint=secureOidcEndpoint(oidc.token_endpoint);
    const verifier=random(48),state=random(24);
    sessionStorage.setItem("ics.pkce.verifier",verifier);
    sessionStorage.setItem("ics.pkce.state",state);
    sessionStorage.setItem("ics.pkce.token_endpoint",tokenEndpoint);
    sessionStorage.setItem("ics.pkce.issuer",config.issuer);
    const url=new URL(authorizationEndpoint);
    url.search=new URLSearchParams({response_type:"code",client_id:config.client_id,redirect_uri:config.redirect_uri,audience:config.audience,scope:scopes.join(" "),state,code_challenge:await digest(verifier),code_challenge_method:"S256"}).toString();
    location.assign(url.toString());
  };
  const callback = async () => {
    const params=new URLSearchParams(location.search),code=params.get("code"),state=params.get("state");
    if(!code) return false;
    const expected=sessionStorage.getItem("ics.pkce.state"),verifier=sessionStorage.getItem("ics.pkce.verifier"),endpoint=sessionStorage.getItem("ics.pkce.token_endpoint");
    if(!expected || state!==expected || !verifier || !endpoint) throw new Error("Resposta de autenticação inválida. Tente entrar novamente.");
    const response=await fetch(endpoint,{method:"POST",redirect:"error",headers:{"Content-Type":"application/x-www-form-urlencoded"},body:new URLSearchParams({grant_type:"authorization_code",client_id:config.client_id,code,redirect_uri:config.redirect_uri,code_verifier:verifier})});
    if(!response.ok) throw new Error("O provedor recusou a autenticação. Verifique a configuração do aplicativo OIDC.");
    const token=await response.json();
    if(typeof token.access_token!=="string" || !token.access_token || String(token.token_type||"").toLowerCase()!=="bearer" || !Number.isFinite(token.expires_in) || token.expires_in<=0) throw new Error("Resposta de token inválida.");
    accessToken=token.access_token; tokenExpiresAt=Date.now()+Math.max(0,token.expires_in-30)*1000;
    ["ics.pkce.verifier","ics.pkce.state","ics.pkce.token_endpoint","ics.pkce.issuer"].forEach(k=>sessionStorage.removeItem(k));
    history.replaceState(null,"",config.redirect_uri);
    return true;
  };
  const start = async () => {
    const response=await fetch("/app-config",{cache:"no-store"});
    if(!response.ok) throw new Error("Aplicativo não configurado para autenticação OIDC.");
    config=await response.json();
    if(!config.issuer || !config.client_id || !config.audience || !config.redirect_uri) throw new Error("Configuração OIDC incompleta. O administrador precisa configurar o cliente público e a audiência da API.");
    $("signin").disabled=false; $("signin").textContent="Entrar com acesso seguro";
    $("login-status").textContent="Identidade configurada. Acesso restrito ao proprietário.";
    if(await callback()){
      $("login").hidden=true; $("workspace").hidden=false; $("signout").hidden=false;
      await render();
    }
  };
  $("signin").addEventListener("click",()=>login().catch(e=>$("login-status").textContent=e.message));
  $("refresh").addEventListener("click",()=>render().catch(e=>showError(e.message)));
  $("market-signals-refresh").addEventListener("click",()=>loadMarketSignals());
  $("market-feed-import-form").addEventListener("submit",async(event)=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    const status=$("market-feed-import-status"),file=form.elements.feed_file.files?.[0];
    if(!file){status.textContent="Selecione um arquivo RSS ou Atom.";return;}
    if(file.size<1||file.size>1_000_000){status.textContent="O arquivo deve ter entre 1 byte e 1 MB.";return;}
    const feedUrl=form.elements.feed_url.value.trim();
    if(!/^https:\/\//i.test(feedUrl)){status.textContent="A URL de referência deve usar HTTPS.";return;}
    button.disabled=true;status.textContent="Validando arquivo e registrando sinais…";
    try{
      const feeds=[{
        feed_url:feedUrl,provider:form.elements.provider.value.trim(),
        source_id:form.elements.source_id.value.trim(),
        geo:form.elements.geo.value.trim()||null,
        locale:form.elements.locale.value.trim()||null,
        enabled:true
      }];
      const result=await apiWrite("/api/market-feeds/import","POST",{
        feeds,feed_url:feedUrl,content_base64:await fileToBase64(file),
        observed_at:new Date().toISOString(),confirm:form.elements.confirm.checked
      });
      const imported=result.market_feed_import||{};
      status.textContent="Importação concluída: "+String(imported.inserted_count??0)+" sinais novos; "+
        String(imported.duplicate_count??0)+" duplicados. Todos permanecem UNVERIFIED. Nenhuma coleta de rede ou promoção foi realizada.";
      form.reset();
      await loadMarketSignals();
    }catch(error){status.textContent="Importação bloqueada: "+error.message;}
    finally{button.disabled=false;}
  });

  $("product-evidence-source").addEventListener("change",event=>renderProductEvidenceObservations(event.currentTarget.value));
  $("product-evidence-form").addEventListener("submit",async event=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]'),status=$("product-evidence-action-status");
    if(!productEvidenceIntake?.source?.sha256){status.textContent="Intake indisponível; nenhum registro foi enviado.";return;}
    const observed=new Date(form.elements.observed_at.value),validUntil=new Date(form.elements.valid_until.value);
    if(!Number.isFinite(observed.getTime())||!Number.isFinite(validUntil.getTime())||validUntil<=observed){
      status.textContent="Datas inválidas: a validade deve ser posterior à observação.";return;
    }
    const sourceId=form.elements.source_id.value;
    const payload={
      field_name:form.elements.field_name.value,
      source_type:form.elements.source_type.value,
      source_url:form.elements.source_url.value.trim(),
      observed_at:observed.toISOString(),
      valid_until:validUntil.toISOString(),
      fact:form.elements.fact.value.trim(),
      limitation:form.elements.limitation.value.trim()
    };
    button.disabled=true;status.textContent="Validando e registrando evidência…";
    try{
      const result=await apiWrite(
        "/api/product-evidence-intake/"+encodeURIComponent(sourceId)+"/evidence","POST",payload,
        {"Idempotency-Key":random(24),"If-Match":productEvidenceIntake.source.sha256}
      );
      status.textContent=(result.idempotent?"Registro idempotente recuperado. ":"Evidência registrada. ")+
        "Estado SUBMITTED_UNVERIFIED; catálogo não alterado.";
      form.elements.fact.value="";form.elements.limitation.value="";
      await renderProductEvidenceObservations(sourceId);
    }catch(error){status.textContent="Registro bloqueado: "+error.message;}
    finally{button.disabled=false;}
  });
  $("voice-selected").addEventListener("change",event=>{selectedVoiceId=event.currentTarget.value||null;renderVoices(ownerVoices);renderVoiceAssignments(ownerVoiceAssignments);});
  $("voice-compare-a").addEventListener("change",renderVoiceComparison);
  $("voice-compare-b").addEventListener("change",renderVoiceComparison);
  const loadMarketplaceCandidates = async () => {
    const list=$("marketplace-candidate-list");list.replaceChildren();
    const result=await api("/api/marketplace-candidates");
    for(const candidate of result.candidates||[]){
      const li=document.createElement("li");
      li.textContent=candidate.display_name+" ("+candidate.program_id+") · Não verificado · Sem ativação";
      list.append(li);
    }
    $("marketplace-status").textContent=(result.candidates||[]).length+" candidato(s).";
  };
  $("marketplace-refresh").addEventListener("click",async()=>{
    try{await loadMarketplaceCandidates();}
    catch(error){$("marketplace-status").textContent="Consulta bloqueada: "+error.message;}
  });
  $("marketplace-register-form").addEventListener("submit",async event=>{
    event.preventDefault();
    const form=event.currentTarget,button=form.querySelector('button[type="submit"]');
    if(!form.elements.confirm.checked)return;
    button.disabled=true;
    try{
      await apiWrite("/api/marketplace-candidates","POST",{
        program_id:form.elements.program_id.value.trim(),
        display_name:form.elements.display_name.value.trim(),
        region:"BR",confirm:true
      });
      form.reset();
      $("marketplace-status").textContent="Cadastro salvo. Nenhuma ativação concedida.";
      try{await loadMarketplaceCandidates();}
      catch(error){$("marketplace-status").textContent="Cadastro salvo; consulta indisponível: "+error.message;}
    }catch(error){$("marketplace-status").textContent="Cadastro não confirmado: "+error.message;}
    finally{button.disabled=false;}
  });
  $("voice-register-form").addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    try{let configuration;try{configuration=JSON.parse(form.elements.configuration.value||"{}");}catch(_){throw new Error("Configuração JSON inválida.");}
      if(!configuration||Array.isArray(configuration)||typeof configuration!=="object")throw new Error("A configuração deve ser um objeto JSON.");
      const payload={id:form.elements.id.value.trim(),provider_id:form.elements.provider_id.value,model_id:form.elements.model_id.value.trim(),voice_id:form.elements.voice_id.value.trim(),language:form.elements.language.value.trim(),intended_role:form.elements.intended_role.value,configuration,notes:form.elements.notes.value};
      const result=await apiWrite("/api/voices","POST",payload);selectedVoiceId=result.profile.id;form.reset();form.elements.language.value="pt-BR";form.elements.configuration.value="{}";
      $("voice-action-status").textContent="Candidato registrado. Nenhum áudio foi gerado.";await render();
    }catch(error){$("voice-action-status").textContent="Cadastro bloqueado: "+error.message;}finally{button.disabled=false;}
  });
  $("voice-assign").addEventListener("click",async()=>{
    const role=$("voice-assignment-role").value;
    if(!selectedVoiceId){$("voice-assignment-status").textContent="Selecione um perfil ativo.";return;}
    const profile=ownerVoices.find(item=>item.id===selectedVoiceId);
    if(!profile||profile.status!=="active"||profile.intended_role!==role){
      $("voice-assignment-status").textContent="Atribuição bloqueada: o perfil precisa estar ativo e ter exatamente a função selecionada.";return;
    }
    if(!window.confirm("Confirma atribuir "+selectedVoiceId+" à função "+role+"? Nenhum áudio será gerado."))return;
    const button=$("voice-assign");button.disabled=true;
    try{await apiWrite("/api/voice-assignments","POST",{role,profile_id:selectedVoiceId,confirm:true});$("voice-assignment-status").textContent="Atribuição registrada. A geração permanece desativada.";await render();}
    catch(error){$("voice-assignment-status").textContent="Atribuição bloqueada: "+error.message;}
    finally{button.disabled=!selectedVoiceId;}
  });
  $("voice-evaluation-form").addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget,button=form.querySelector('button[type="submit"]');button.disabled=true;
    try{const payload={reviewer:form.elements.reviewer.value.trim(),sample_sha256:form.elements.sample_sha256.value.trim(),text_sha256:form.elements.text_sha256.value.trim(),notes:form.elements.notes.value};
      for(const key of ["pronunciation","naturalness","prosody","clarity","warmth","brand_fit"])payload[key]=Number(form.elements[key].value);
      await apiWrite(selectedVoicePath("evaluation"),"POST",payload);$("voice-action-status").textContent="Avaliação registrada. Qualquer aprovação anterior foi invalidada.";await render();
    }catch(error){$("voice-action-status").textContent="Avaliação bloqueada: "+error.message;}finally{button.disabled=false;}
  });
  $("voice-rights-form").addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget;
    try{await apiWrite(selectedVoicePath("rights"),"POST",{evidence_ref:form.elements.evidence_ref.value.trim(),reviewer:form.elements.reviewer.value.trim(),confirmed:form.elements.confirmed.checked});$("voice-action-status").textContent="Evidência de direitos registrada; aprovação anterior invalidada.";await render();}
    catch(error){$("voice-action-status").textContent="Registro bloqueado: "+error.message;}
  });
  $("voice-provenance-form").addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget;
    try{const payload={model_sha256:form.elements.model_sha256.value.trim(),config_sha256:form.elements.config_sha256.value.trim(),source_ref:form.elements.source_ref.value.trim(),license_evidence_ref:form.elements.license_evidence_ref.value.trim(),reviewer:form.elements.reviewer.value.trim(),commercial_use_confirmed:form.elements.commercial_use_confirmed.checked};await apiWrite(selectedVoicePath("model-provenance"),"POST",payload);$("voice-action-status").textContent="Procedência registrada; aprovação anterior invalidada.";await render();}
    catch(error){$("voice-action-status").textContent="Registro bloqueado: "+error.message;}
  });
  $("voice-data-form").addEventListener("submit",async event=>{
    event.preventDefault();const form=event.currentTarget;
    try{await apiWrite(selectedVoicePath("data-processing"),"POST",{service_tier:form.elements.service_tier.value.trim(),accepted_by:form.elements.accepted_by.value.trim(),accepted:form.elements.accepted.checked});$("voice-action-status").textContent="Aceite de tratamento de dados registrado; aprovação anterior invalidada.";await render();}
    catch(error){$("voice-action-status").textContent="Registro bloqueado: "+error.message;}
  });
  $("voice-approve").addEventListener("click",async()=>{
    if(!selectedVoiceId||!window.confirm("Confirma a aprovação deste perfil após revisar avaliação, direitos, licença e privacidade?"))return;
    try{await apiWrite(selectedVoicePath("approve"),"POST",{confirm:true});$("voice-action-status").textContent="Perfil aprovado. Ainda não está ativo e não gera áudio.";await render();}
    catch(error){$("voice-action-status").textContent="Aprovação bloqueada: "+error.message;}
  });
  $("voice-activate").addEventListener("click",async()=>{
    if(!selectedVoiceId||!window.confirm("Confirma ativar este perfil no catálogo? Esta ação não inicia síntese de áudio."))return;
    try{await apiWrite(selectedVoicePath("activate"),"POST",{confirm:true});$("voice-action-status").textContent="Perfil ativado no catálogo. Síntese continua desativada.";await render();}
    catch(error){$("voice-action-status").textContent="Ativação bloqueada: "+error.message;}
  });
  $("voice-revoke").addEventListener("click",async()=>{
    if(!selectedVoiceId)return;const reason=window.prompt("Motivo da revogação:");if(!reason||!reason.trim())return;
    if(!window.confirm("Confirma revogar este perfil?"))return;
    try{await apiWrite(selectedVoicePath("revoke"),"POST",{reason:reason.trim(),confirm:true});$("voice-action-status").textContent="Perfil revogado.";await render();}
    catch(error){$("voice-action-status").textContent="Revogação bloqueada: "+error.message;}
  });
  $("signout").addEventListener("click",()=>{accessToken=null;tokenExpiresAt=0;location.replace("/app");});
  start().catch(e=>{$("signin").disabled=true;$("login-status").textContent=e.message;});
})();