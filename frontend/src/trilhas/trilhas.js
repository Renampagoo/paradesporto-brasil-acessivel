/* Trilhas de aprendizagem — piloto.
   Estado guardado só neste navegador (acesso aberto). Cada página usa as partes que tiver. */
(function(){
  var CHAVE='pd-trilha-conhecendo-v2';
  // Etapas (nível 2) e missões (nível 3) da trilha piloto
  var MISSOES=[
    {id:'m1',etapa:'Conhecer',nome:'O que é paradesporto?',pts:60,comp:'fund'},
    {id:'m2',etapa:'Compreender',nome:'Conhecendo a história',pts:40,comp:'anal'},
    {id:'m3',etapa:'Analisar',nome:'Sistemas e modalidades',pts:50,comp:'anal'},
    {id:'m4',etapa:'Aplicar',nome:'Estudo de caso',pts:60,comp:'apli'},
    {id:'m5',etapa:'Desenvolver',nome:'Sua proposta e o que aprendeu',pts:40,comp:'apli'}
  ];
  var MEDALHAS=[
    {m:'m1',nome:'Primeiro passo',desc:'Concluiu a missão Conhecer',cor:'#004aad'},
    {m:'m2',nome:'Historiador',desc:'Ordenou os marcos históricos',cor:'#ec501b'},
    {m:'m3',nome:'Explorador',desc:'Relacionou sistemas e públicos',cor:'#339b74'},
    {m:'m4',nome:'Mão na massa',desc:'Resolveu o estudo de caso',cor:'#6b8158'},
    {m:'m5',nome:'Conhecedor do Paradesporto',desc:'Concluiu a trilha',cor:'#0b2f08'}
  ];
  // Níveis de progressão (nível 4): dependem de competências demonstradas, não da ordem das missões
  var NIVEIS=[
    {nome:'Iniciante',desc:'Conhecimentos fundamentais'},
    {nome:'Intermediário',desc:'Interpretação e análise'},
    {nome:'Avançado',desc:'Aplicação, resolução de problemas e tomada de decisão'}
  ];

  function vazio(){return {feitas:{},pontos:{},prop:'',aprendi:'',nome:'',data:''};}
  var E=vazio();
  try{var s=localStorage.getItem(CHAVE); if(s)E=Object.assign(vazio(),JSON.parse(s));}catch(e){}
  function salvar(){try{localStorage.setItem(CHAVE,JSON.stringify(E));}catch(e){}}
  function $(id){return document.getElementById(id);}
  function total(){var t=0;for(var k in E.pontos)t+=E.pontos[k];return t;}
  function tem(c){return MISSOES.some(function(m){return m.comp===c&&E.feitas[m.id];});}
  function nivel(){ if(tem('apli')&&tem('anal')&&E.feitas.m1)return 2; if(tem('anal')&&E.feitas.m1)return 1; return 0; }
  function livre(id){ return id!=='m5' || ['m1','m2','m3','m4'].every(function(k){return E.feitas[k];}); }
  function set(id,v){var e=$(id); if(e)e.textContent=v;}

  function toast(msg){var t=$('toast'); if(!t)return; t.textContent=msg;t.hidden=false;clearTimeout(toast._t);toast._t=setTimeout(function(){t.hidden=true;},4500);}

  function concluir(id,pts){
    var nova=!E.feitas[id], antes=nivel();
    E.feitas[id]=true; E.pontos[id]=Math.max(E.pontos[id]||0,pts); salvar(); render();
    if(nova){
      var med=MEDALHAS.filter(function(m){return m.m===id;})[0];
      var msg='Missão concluída! +'+pts+' pontos. Medalha: '+med.nome+'.';
      var d=nivel(); if(d>antes)msg+=' Novo nível: '+NIVEIS[d].nome+'.';
      toast(msg);
    }
  }

  var aberta=null;
  function render(){
    var f=Object.keys(E.feitas).length, pct=Math.round(f/MISSOES.length*100), n=nivel();
    set('kPontos',total()); set('kNivel',NIVEIS[n].nome); set('kNivelDesc',NIVEIS[n].desc);
    set('kMissoes',f); set('kMedalhas',f); set('kPct',pct);
    var b=$('kBarra'); if(b){b.setAttribute('aria-valuenow',pct); b.firstElementChild.style.width=pct+'%';}

    var ol=$('etapas');
    if(ol){ ol.innerHTML='';
      MISSOES.forEach(function(m,i){
        var est=E.feitas[m.id]?'feita':(livre(m.id)?'atual':'bloq');
        var rot=est==='feita'?'Concluída ✓':est==='atual'?'Disponível':'Bloqueada: conclua as missões 1 a 4';
        var li=document.createElement('li'); li.className='tg-etapa'; li.dataset.estado=est;
        li.innerHTML='<span class="tg-etapa__n">'+(i+1)+'. '+m.etapa.toUpperCase()+'</span><div>'+m.nome+'</div><span class="tg-etapa__st">'+rot+(E.pontos[m.id]?' · '+E.pontos[m.id]+' pts':'')+'</span>';
        if(est!=='bloq'){
          var bt=document.createElement(ol.dataset.link?'a':'button');
          bt.className='botao botao--mini mt-1'+(est==='atual'?' botao--azul':'');
          bt.textContent=(est==='feita'?'Rever':'Abrir')+' missão '+(i+1);
          if(ol.dataset.link){bt.href=ol.dataset.link+'#'+m.id;}
          else{bt.type='button';bt.onclick=function(){abrir(m.id,true);};}
          li.appendChild(bt);
        }
        ol.appendChild(li);
      });
    }
    var ul=$('medalhas');
    if(ul){ ul.innerHTML='';
      MEDALHAS.forEach(function(m){
        var ok=!!E.feitas[m.m]; var li=document.createElement('li'); li.className='tg-medalha'; li.dataset.ok=ok?1:0;
        li.innerHTML='<svg viewBox="0 0 64 64" aria-hidden="true"><path d="M20 4h10l4 18h-10zM44 4H34l-4 18h10z" fill="'+m.cor+'"/><circle cx="32" cy="40" r="20" fill="#ffdf00" stroke="#0b2f08" stroke-width="3"/><path d="M32 29l3.5 7 7.5 1-5.5 5.2 1.3 7.6L32 46.2l-6.8 3.6 1.3-7.6L21 37l7.5-1z" fill="'+m.cor+'"/></svg><strong>'+m.nome+'</strong><span>'+m.desc+'</span><span>'+(ok?'Conquistada':'Ainda não conquistada')+'</span>';
        ul.appendChild(li);
      });
    }
    var nv=$('niveisLista');
    if(nv){ nv.querySelectorAll('li').forEach(function(li,i){ var s=li.querySelector('.tg-etapa__st'); li.dataset.estado=i<n?'feita':(i===n?'atual':'bloq'); s.textContent=i<n?'Alcançado ✓':(i===n?'Seu nível atual':'Ainda não alcançado'); }); }

    var c=$('certificado');
    if(c){ if(E.feitas.m5){c.hidden=false;set('certNome',E.nome||'Participante');set('certPontos',total());set('certData',E.data);set('certFrase',E.aprendi?('“'+E.aprendi+'”'):'');} else c.hidden=true; }
    if($('m1')&&aberta===null){
      var alvo=(location.hash||'').slice(1);
      if(!MISSOES.some(function(m){return m.id===alvo&&livre(alvo);})){alvo=(MISSOES.filter(function(m){return !E.feitas[m.id]&&livre(m.id);})[0]||MISSOES[4]).id;}
      abrir(alvo,!!location.hash);
    }
  }
  function abrir(id,foco){
    aberta=id; MISSOES.forEach(function(m){var el=$(m.id); if(el)el.hidden=(m.id!==id);});
    if(foco){var h=$(id).querySelector('h3');h.focus();h.scrollIntoView({block:'start'});}
  }

  var z=$('btnZerar');
  if(z)z.onclick=function(){ if(!confirm('Apagar o progresso desta trilha neste navegador?'))return; E=vazio(); salvar(); location.reload(); };

  // ===== missões (só na página da trilha) =====
  if($('m1')){
    var Q1=[
      {p:'Qual a relação entre esporte adaptado e paradesporto?',o:['São sinônimos','O paradesporto é um conjunto menor, dentro do esporte adaptado','O esporte adaptado está contido no paradesporto','Não têm relação'],c:1,
       f:'Pense em conjuntos: o esporte adaptado é o conjunto maior (inclui, por exemplo, pessoas idosas ou com cardiopatia) e o paradesporto, com as modalidades praticadas por pessoas com deficiência, está dentro dele.'},
      {p:'Nas primeiras edições dos Jogos Paralímpicos, o prefixo “para” estava associado a…',o:['Paraplegia','Paralelo','Paraquedismo','Parceria'],c:0,
       f:'No início, só participavam pessoas com paraplegia por lesão medular. Depois, o prefixo passou a indicar um evento “paralelo” aos Jogos Olímpicos.'},
      {p:'Segundo o manual, o paradesporto deve ser entendido como…',o:['Um esporte paralelo e separado','Um esporte semelhante, que acontece de forma próxima e conjunta às outras manifestações do esporte','Uma forma de terapia apenas','Um esporte só de alto rendimento'],c:1,
       f:'O manual propõe que o esporte não é paralelo, mas semelhante, com ajustes pedagógicos.'},
      {p:'Quem faz parte do paradesporto?',o:['Somente o movimento paralímpico','Movimentos multiesportes (paralímpico, surdolímpico, Special Olympics) e modalidades organizadas de forma individual','Apenas modalidades escolares','Apenas esportes coletivos'],c:1,
       f:'É um conceito amplo: inclui os movimentos multiesportes e modalidades como golfe, skate, surfe e futebol de amputados.'},
      {p:'Qual manifestação do paradesporto acontece no tempo livre, em busca de prazer?',o:['Rendimento','Educacional','Lazer','Saúde'],c:2,
       f:'O paradesporto de lazer é praticado no tempo livre. O de rendimento busca resultados; o educacional, ensino-aprendizagem; o de saúde, reabilitação ou manutenção da saúde.'}
    ];
    var MARCOS=[
      {a:1948,t:'Jogos de Stoke Mandeville, na Inglaterra, organizados por Ludwig Guttmann'},
      {a:1960,t:'Primeiros Jogos Paralímpicos, em Roma'},
      {a:1972,t:'Primeira participação do Brasil nos Jogos Paralímpicos, em Heidelberg'},
      {a:1989,t:'Fundação do Comitê Paralímpico Internacional (IPC)'},
      {a:2016,t:'Jogos Paralímpicos Rio 2016, os primeiros na América do Sul'}
    ];
    var ASSOC=[
      {org:'IBSA',r:'Pessoas com deficiência visual'},
      {org:'Surdolimpíadas (Deaflympics)',r:'Pessoas com deficiência auditiva'},
      {org:'Virtus',r:'Pessoas com deficiência intelectual'},
      {org:'World Abilitysport',r:'Pessoas amputadas e usuárias de cadeira de rodas'},
      {org:'IDSF',r:'Pessoas com nanismo'}
    ];
    var Q4=[
      {p:'Qual é o melhor primeiro passo para o professor?',o:['Dispensar Ana das aulas práticas','Conversar com Ana sobre interesses e experiências e conhecer suas características','Esperar que ela procure um clube','Usar apenas atividades teóricas'],c:1,
       f:'A prática paradesportiva começa pela identificação das características e interesses da pessoa (anamnese), com ela como protagonista.'},
      {p:'Qual modalidade pode ser praticada por toda a turma, incluindo Ana, com ajustes simples?',o:['Goalball, com vendas para todas as pessoas','Basquete sem nenhuma adaptação','Tiro com arco sem orientação','Nenhuma: Ana deve praticar sozinha'],c:0,
       f:'No goalball todas as pessoas jogam vendadas, o que equipara as condições e favorece a inclusão da turma toda.'}
    ];

    var montarQuiz=function(form,qs,nome){
      form.innerHTML='';
      qs.forEach(function(q,i){
        var fs=document.createElement('fieldset'); fs.className='tg-q';
        var h='<legend>'+(i+1)+'. '+q.p+'</legend>';
        q.o.forEach(function(o,j){h+='<label><input type="radio" name="'+nome+i+'" value="'+j+'"> <span>'+o+'</span></label>';});
        fs.innerHTML=h+'<p class="tg-fb" id="'+nome+'fb'+i+'"></p>'; form.appendChild(fs);
      });
    };
    var corrigir=function(form,qs,nome){
      var ac=0,falt=0;
      qs.forEach(function(q,i){
        var r=form.querySelector('input[name="'+nome+i+'"]:checked'), fb=$(nome+'fb'+i);
        if(!r){falt++;fb.className='tg-fb tg-fb--erro';fb.textContent='Escolha uma resposta.';return;}
        var ok=+r.value===q.c; if(ok)ac++;
        fb.className='tg-fb '+(ok?'tg-fb--ok':'tg-fb--erro');
        fb.textContent=(ok?'Correto. ':'Ainda não. Resposta: “'+q.o[q.c]+'”. ')+q.f;
      });
      return {ac:ac,falt:falt};
    };
    var fbSet=function(el,ok,txt){el.className='tg-fb '+(ok?'tg-fb--ok':'tg-fb--erro');el.textContent=txt;};

    // Missão 1
    var f1=$('f1'); montarQuiz(f1,Q1,'q1_');
    var b1=document.createElement('button'); b1.type='button'; b1.className='botao botao--escuro'; b1.textContent='Conferir respostas'; f1.appendChild(b1);
    var fb1=document.createElement('p'); fb1.className='tg-fb'; fb1.setAttribute('role','status'); f1.appendChild(fb1);
    b1.onclick=function(){
      var r=corrigir(f1,Q1,'q1_');
      if(r.falt)return fbSet(fb1,false,'Faltam '+r.falt+' questão(ões) sem resposta.');
      if(r.ac>=4){fbSet(fb1,true,'Você acertou '+r.ac+' de 5. Missão concluída!');concluir('m1',r.ac*10+(r.ac===5?10:0));}
      else fbSet(fb1,false,'Você acertou '+r.ac+' de 5. Releia o manual e tente de novo: são necessários 4 acertos.');
    };

    // Missão 2 — ordenação acessível
    var ordem=MARCOS.slice().sort(function(){return Math.random()-.5;});
    if(ordem.every(function(m,i){return m===MARCOS[i];}))ordem.reverse();
    var desenharOrdem=function(focoIdx,dir){
      var ol=$('ordem'); ol.innerHTML='';
      ordem.forEach(function(m,i){
        var li=document.createElement('li');
        li.innerHTML='<span class="tg-ordem__n" aria-hidden="true">'+(i+1)+'</span><span class="tg-ordem__t">'+m.t+'</span>';
        [['↑','Subir',-1],['↓','Descer',1]].forEach(function(d){
          var b=document.createElement('button'); b.type='button'; b.textContent=d[0];
          b.setAttribute('aria-label',d[1]+': '+m.t+' (posição '+(i+1)+' de '+ordem.length+')');
          b.disabled=(d[2]<0&&i===0)||(d[2]>0&&i===ordem.length-1);
          b.onclick=function(){var j=i+d[2];var x=ordem[i];ordem[i]=ordem[j];ordem[j]=x;desenharOrdem(j,d[2]);};
          li.appendChild(b);
        });
        ol.appendChild(li);
      });
      if(focoIdx!=null){var bs=ol.children[focoIdx].querySelectorAll('button');var alvo=dir<0?bs[0]:bs[1];if(alvo.disabled)alvo=dir<0?bs[1]:bs[0];alvo.focus();}
    };
    desenharOrdem();
    $('btnOrdem').onclick=function(){
      var certos=ordem.filter(function(m,i){return m===MARCOS[i];}).length, fb=$('fbOrdem');
      if(certos===MARCOS.length){fbSet(fb,true,'Ordem correta: '+MARCOS.map(function(m){return m.a;}).join(' → ')+'. De Stoke Mandeville ao Rio 2016, o movimento cresceu e passou a incluir outras deficiências.');concluir('m2',40);}
      else fbSet(fb,false,certos+' de '+MARCOS.length+' marcos estão na posição certa. Dica: o primeiro evento aconteceu num hospital de reabilitação, logo após a Segunda Guerra Mundial.');
    };

    // Missão 3 — associação
    var opcoes=ASSOC.map(function(a){return a.r;}).sort(), box=$('assoc');
    ASSOC.forEach(function(a,i){
      var d=document.createElement('div'); d.className='tg-assoc__l';
      var h='<label for="as'+i+'"><strong>'+a.org+'</strong></label><select id="as'+i+'"><option value="">Escolha o público…</option>';
      opcoes.forEach(function(o){h+='<option>'+o+'</option>';});
      d.innerHTML=h+'</select>'; box.appendChild(d);
    });
    $('btnAssoc').onclick=function(){
      var ac=0,vaz=0,err=[],fb=$('fbAssoc');
      ASSOC.forEach(function(a,i){var v=$('as'+i).value;if(!v)vaz++;else if(v===a.r)ac++;else err.push(a.org);});
      if(vaz)return fbSet(fb,false,'Faltam '+vaz+' associação(ões).');
      if(ac===ASSOC.length){fbSet(fb,true,'Tudo certo! Cada organização define, no seu escopo, as modalidades, a deficiência mínima e as classes esportivas. Por isso a taxonomia ajuda a organizar o ensino.');concluir('m3',50);}
      else fbSet(fb,false,'Você acertou '+ac+' de '+ASSOC.length+'. Revise: '+err.join(', ')+'. Consulte a página “Sistema paradesportivo” da Taxonomia.');
    };

    // Missão 4 — estudo de caso
    var f4=$('f4'); montarQuiz(f4,Q4,'q4_');
    var prop=$('proposta'); prop.value=E.prop||'';
    var conta=function(){$('contaProp').textContent=prop.value.trim().length+' de 120 caracteres';};
    prop.oninput=conta; conta();
    $('btnCaso').onclick=function(){
      var r=corrigir(f4,Q4,'q4_'), fb=$('fbCaso'), n=prop.value.trim().length;
      if(r.falt)return fbSet(fb,false,'Responda às duas questões do caso.');
      if(r.ac<2)return fbSet(fb,false,'Revise as respostas: leia o feedback de cada questão.');
      if(n<120){prop.focus();return fbSet(fb,false,'Sua proposta tem '+n+' caracteres. Escreva pelo menos 120: diga o que fazer, com quem e como avaliar.');}
      E.prop=prop.value.trim();
      fbSet(fb,true,'Estudo de caso concluído. Para comparar: uma boa proposta parte da conversa com Ana, usa uma modalidade que a turma toda pratica (como o goalball), ajusta regras e materiais (bola com guizo, orientação verbal) e combina como avaliar a participação.');
      concluir('m4',60);
    };

    // Missão 5
    $('aprendi').value=E.aprendi||''; $('nome').value=E.nome||'';
    $('btnComp').onclick=function(){
      var t=$('aprendi').value.trim(), fb=$('fbComp');
      if(t.length<20){$('aprendi').focus();return fbSet(fb,false,'Escreva pelo menos uma frase (20 caracteres ou mais).');}
      E.aprendi=t; E.nome=$('nome').value.trim(); E.data=new Date().toLocaleDateString('pt-BR');
      fbSet(fb,true,'Parabéns! Você concluiu a trilha. Seu comprovante está logo abaixo.');
      concluir('m5',40); $('hCert').focus();
    };
  }

  // ===== formulário de validação (2ª rodada Delphi — demonstração) =====
  var fv=$('formValidacao');
  if(fv){
    var itens=fv.querySelectorAll('.tg-item'), cont=$('contaItens');
    var atualiza=function(){
      var n=0; itens.forEach(function(it){if(it.querySelector('input[type=radio]:checked'))n++;});
      cont.textContent=n+' de '+itens.length+' itens avaliados.';
    };
    fv.addEventListener('change',atualiza); atualiza();
    fv.addEventListener('submit',function(ev){ev.preventDefault();
      var n=0,ad=0; itens.forEach(function(it){var r=it.querySelector('input[type=radio]:checked'); if(r){n++; if(+r.value>=4)ad++;}});
      var fb=$('fbValidacao');
      if(n<itens.length){fb.className='tg-fb tg-fb--erro';fb.textContent='Faltam '+(itens.length-n)+' item(ns) sem avaliação.';return;}
      fb.className='tg-fb tg-fb--ok';
      fb.textContent='Obrigado! Você considerou '+ad+' de '+itens.length+' itens adequados ou totalmente adequados (notas 4 ou 5). Nesta demonstração nada foi enviado.';
    });
  }

  render();
})();
