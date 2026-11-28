/* Escudo: telas e leitura no celular. Sem framework: HTML gerado por funções e eventos por data-acao. */
"use strict";

// ------------------------------------------------------------------ ícones
const svg = (w, h, corpo, extra = "") =>
  `<svg width="${w}" height="${h}" ${extra.includes("viewBox") ? "" : 'viewBox="0 0 24 24"'} fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" ${extra}>${corpo}</svg>`;
const I = {
  escudo: `<svg width="16" height="16" viewBox="0 0 24 24" fill="#fff" aria-hidden="true"><path d="M12 2.2 4 5.2v6.1c0 4.9 3.3 9 8 10.5 4.7-1.500 8-5.600 8-10.5V5.2L12 2.2Z"/></svg>`,
  info: svg(23, 23, `<circle cx="12" cy="12" r="9.5"/><path d="M12 11v6"/><circle cx="12" cy="7.6" r=".6" fill="currentColor"/>`),
  imagem: svg(22, 19.8, `<rect x="3" y="4" width="18" height="16" rx="3"/><circle cx="9" cy="10" r="1.800"/><path d="m4.500 18 5-5 3.500 3.500 2.500-2.500 4 4"/>`, 'viewBox="2 3 20 18" style="margin-left:0"'),
  colar: svg(18, 22.5, `<rect x="5" y="4" width="14" height="17" rx="3"/><path d="M9 4.200V3h6v1.200M9 11h6M9 15h3.500"/>`, 'viewBox="4 1.800 16 20.200" stroke-width="1.9"'),
  mais: `<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><circle cx="9" cy="9" r="9" fill="#6B1AF0"/><path d="M9 5v8M5 9h8" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg>`,
  cadeado: `<svg width="9" height="11" viewBox="0 0 9 11" fill="currentColor" aria-hidden="true"><path d="M2 4.500V3.200a2.500 2.500 0 0 1 5 0v1.300h.400c.600 0 1.100.500 1.100 1.100v4.300c0 .600-.500 1.100-1.100 1.100H1.600c-.600 0-1.100-.500-1.100-1.100V5.600c0-.600.500-1.100 1.100-1.100H2Zm1.200 0h2.600V3.200a1.300 1.300 0 0 0-2.600 0v1.300Z"/></svg>`,
  voltar: `<svg width="11" height="18" viewBox="0 0 11 18" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 2 2 9l7 7"/></svg>`,
  seta: `<svg width="8" height="14" viewBox="0 0 8 14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m1.500 1.500 5 5.500-5 5.500"/></svg>`,
  celular: svg(13, 14, `<rect x="6" y="2.500" width="12" height="19" rx="3"/><path d="M11 18h2"/>`, 'stroke-width="2.4"'),
  alerta: (t) => `<svg width="${t}" height="${t}" viewBox="0 0 24 24" aria-hidden="true"><path d="M10.300 3.300a2 2 0 0 1 3.400 0l8.500 14.400a2 2 0 0 1-1.700 3H3.500a2 2 0 0 1-1.700-3l8.500-14.400Z" fill="currentColor"/><path d="M12 9v5" stroke="#fff" stroke-width="2.2" stroke-linecap="round"/><circle cx="12" cy="17.200" r="1.200" fill="#fff"/></svg>`,
  certo: `<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="currentColor"/><path d="m7.500 12.300 3 3 6-6.300" stroke="#fff" stroke-width="2.400" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>`,
  ponto: `<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="currentColor"/><path d="M12 11v6" stroke="#fff" stroke-width="2.400" stroke-linecap="round"/><circle cx="12" cy="7.400" r="1.300" fill="#fff"/></svg>`,
  pessoas: svg(18, 18, `<circle cx="9" cy="8" r="3.500"/><path d="M2.500 20c0-3.600 2.900-6 6.500-6s6.500 2.400 6.500 6"/><circle cx="17" cy="7" r="2.800"/><path d="M18 13.200c2.200.500 3.700 2.300 3.700 4.800"/>`),
  duvida: svg(21, 21, `<circle cx="12" cy="12" r="9.500"/><path d="M9.300 9.300a2.800 2.800 0 1 1 3.900 2.600c-.800.400-1.200 1-1.200 1.900"/><circle cx="12" cy="17" r=".600" fill="currentColor"/>`),
  conversa: (t) => svg(t, t, `<path d="M5 4h14a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2h-8l-5 4v-4H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z"/>`),
  aviao: svg(33, 33, `<path d="M21 3 3 10.500l7 3 3 7L21 3Z"/><path d="m10 13.500 4-4"/>`, 'stroke-width="1.75"'),
  enviar: svg(17, 17, `<path d="M12 19V5M5.500 11.500 12 5l6.500 6.500"/>`, 'stroke-width="2.6"'),
};

// ------------------------------------------------------------------ estado
const E = { pedido: "pagar", contar: false, relato: "", entrada: null, preparo: null, resultado: null, ajuda: null, conversa: [], exemplo: false, erro: "" };
const app = document.getElementById("app");
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

const PEDIDOS = {
  pagar: { rotulo: "Pagar um Pix ou boleto", colar: ["Colar código", "Pix copia e cola ou linha do boleto"], dica: "Cole aqui o Pix copia e cola ou a linha do boleto" },
  link: { rotulo: "Clicar em um link", colar: ["Colar link", "O endereço que mandaram para você"], dica: "Cole aqui o link, sem abrir" },
  dados: { rotulo: "Informar dados ou um código", colar: ["Colar mensagem", "O texto que mandaram para você"], dica: "Cole aqui o texto da mensagem" },
};
const AJUDA_PADRAO = [
  { id: "devolucao-pix", pergunta: "Como pedir a devolução do Pix", resposta: "Fale com o seu banco o quanto antes, pelo app ou pelo telefone oficial, e diga que foi vítima de golpe. Peça a devolução pelo Mecanismo Especial de Devolução (MED).", fonte: "regras do Pix, Banco Central" },
  { id: "boleto-falso", pergunta: "Paguei um boleto falso. E agora?", resposta: "Avise o seu banco o quanto antes e peça a contestação do pagamento. Guarde o boleto, o comprovante e as mensagens e registre um boletim de ocorrência.", fonte: "orientação geral de bancos e da Febraban" },
];

// ------------------------------------------------------------------ navegação
const TELAS = {};
let telaAtual = "conferir";
function ir(tela, empilhar = true) {
  telaAtual = tela;
  if (empilhar) history.pushState({ tela }, "", location.pathname + location.search);
  desenhar();
}
function desenhar() {
  fecharFolha();
  app.innerHTML = (E.exemplo && !REF ? `<div class="exemplo">Exemplo fictício. A Energia Sul não existe.</div>` : "") + TELAS[telaAtual]();
  window.scrollTo(0, 0);
  const foco = app.querySelector("[data-foco]");
  if (foco) foco.focus();
}
window.addEventListener("popstate", (ev) => {
  const tela = ev.state?.tela || "conferir";
  if ((tela === "resultado" || tela === "agora") && !E.resultado) return ir("conferir", false);
  if (tela === "antes" && !E.preparo) return ir("conferir", false);
  if (tela === "espera" || tela === "relatado") return ir("conferir", false);
  telaAtual = tela;
  desenhar();
});
function recomecar() {
  Object.assign(E, { pedido: "pagar", contar: false, relato: "", entrada: null, preparo: null, resultado: null, conversa: [], exemplo: false, erro: "" });
  ir("conferir");
}

// ------------------------------------------------------------------ telas
const nota = (texto, cadeado = true) => `<p class="nota">${cadeado ? I.cadeado : ""}<span>${esc(texto)}</span></p>`;

TELAS.conferir = () => {
  const p = PEDIDOS[E.pedido];
  return `<main class="tela">
    <header class="marca">
      <span class="marca-nome"><span class="marca-logo">${I.escudo}</span><span>Escudo</span></span>
      <button class="icone-botao" data-acao="sobre" aria-label="Como o Escudo funciona">${I.info}</button>
    </header>
    <h1>Conferir</h1>
    <p class="lede">Recebeu uma cobrança, um boleto ou um pedido estranho, por mensagem, e-mail ou no app do banco? Confira antes de agir.</p>
    <h2 class="rotulo" id="r-pedido">O que estão pedindo para você?</h2>
    <div class="cartao" role="radiogroup" aria-labelledby="r-pedido">
      ${Object.entries(PEDIDOS).map(([k, v]) => `<label class="opcao"><input type="radio" name="pedido" value="${k}" ${k === E.pedido ? "checked" : ""}><span class="bolinha"></span>${v.rotulo}</label>`).join("")}
    </div>
    <div class="acoes">
      <button class="acao principal" data-acao="print">${I.imagem}<b>Enviar print</b><span>Da mensagem, do e-mail ou do boleto</span></button>
      <button class="acao" data-acao="colar">${I.colar}<b>${p.colar[0]}</b><span>${p.colar[1]}</span></button>
    </div>
    <input type="file" id="arquivo" accept="image/*,application/pdf" hidden>
    <button class="contar" data-acao="contar" aria-expanded="${E.contar}">${I.mais}<span><span class="contar-titulo">Contar o que aconteceu <small>(opcional)</small></span><span class="contar-sub">Quem entrou em contato, por onde e o que pediu.</span></span></button>
    ${E.contar ? `<textarea class="campo" id="relato" rows="3" maxlength="1000" placeholder="Ex.: recebi no WhatsApp uma conta de luz com prazo para hoje" data-foco>${esc(E.relato)}</textarea>` : ""}
    ${E.erro ? `<p class="erro" role="alert">${esc(E.erro)}</p>` : ""}
    <div class="fim">${nota("Seu print é lido no seu celular. A imagem não sai do aparelho.")}</div>
  </main>`;
};

TELAS.espera = () => `<main class="tela"><div class="espera" role="status"><div class="roda"></div><span>${esc(E.espera || "Conferindo…")}</span></div></main>`;

TELAS.antes = () => {
  const e = E.entrada, p = E.preparo;
  const linhas = [];
  if (p.pix) linhas.push(["Código Pix", { qr: "Lido do QR Code", texto: "Lido do print", colado: "Colado por você" }[e.origemPix] || "Lido do print"]);
  if (p.linha) linhas.push(["Linha do boleto", e.lido === "colado" ? "Colada por você" : "Lida do print"]);
  if (p.empresa) linhas.push(["Empresa citada", p.empresa]);
  if (p.cnpjs.length) linhas.push(["CNPJ citado", p.cnpjs.length === 1 ? "1 CNPJ" : `${p.cnpjs.length} CNPJs`]);
  if (p.links.length) linhas.push([e.lido === "colado" ? "Link" : "Link da mensagem", p.links.length === 1 ? "1 link" : `${p.links.length} links`]);
  if (e.texto) linhas.push(e.lido === "colado" ? ["Texto da mensagem", "Colado por você"] : ["Texto do print", "Sem CPF nem telefone"]);
  const esc2 = e.escondidos || { cpf: [], telefone: [] };
  const ocultos = [...esc2.cpf.slice(0, 2).map((v) => ["CPF", v]), ...esc2.telefone.slice(0, 2).map((v) => ["Telefone", v])];
  const doCelular = e.lido === "celular";
  return `<main class="tela">
    <button class="voltar" data-acao="inicio">${I.voltar}Conferir</button>
    <h1>Antes de analisar</h1>
    ${doCelular ? `<span class="selo">${I.celular}Lido no seu celular</span>` : ""}
    <h2 class="rotulo">Vamos conferir</h2>
    <div class="cartao">${linhas.map(([a, b]) => `<div class="linha"><span>${esc(a)}</span><span class="valor">${esc(b)}</span></div>`).join("")}</div>
    ${ocultos.length ? `<h2 class="rotulo">Escondido do seu print</h2>
    <div class="cartao">${ocultos.map(([a, b]) => `<div class="linha"><span>${a}</span><span class="valor mono">${[...b].map((c) => (c === BOLA ? "<i></i>" : `<b>${esc(c)}</b>`)).join("")}</span></div>`).join("")}</div>` : ""}
    <div class="fim">
      ${nota(doCelular ? "A imagem fica no seu celular. Só o que está acima será analisado." : "Só o que está acima será analisado. Nada é guardado.")}
      <button class="botao" data-acao="analisar">Analisar agora</button>
    </div>
  </main>`;
};

TELAS.resultado = () => {
  const r = E.resultado;
  const icone = { alerta: I.alerta(18), ok: I.certo, info: I.ponto };
  return `<main class="tela">
    <header class="nav"><span></span><span class="nav-titulo">Resultado</span><button class="nav-acao" data-acao="fechar">Fechar</button></header>
    <section class="faixa ${r.nivel}" role="status">
      ${r.nivel === "sinais" ? I.alerta(26) : svg(26, 26, `<circle cx="12" cy="12" r="9.500"/><path d="M12 11v6"/><circle cx="12" cy="7.600" r=".600" fill="currentColor"/>`)}
      <div><h2 class="faixa-titulo">${esc(r.titulo)}</h2><p class="faixa-sub">${esc(r.resumo)}</p></div>
    </section>
    ${r.confirmado ? `<section class="confirmado">${I.pessoas}<div><b>Golpe parecido já confirmado</b><span>${esc(r.confirmado)}</span></div></section>` : ""}
    ${r.checagens.length ? `<h2 class="rotulo rente">O que conferimos</h2>
    <div class="cartao">${r.checagens.map((c) => `<div class="checagem ${c.status}">${icone[c.status] || I.ponto}<div><b>${esc(c.titulo)}</b><p>${esc(c.detalhe)}</p>${c.fonte ? `<span class="fonte">${esc(c.fonte)}</span>` : ""}</div></div>`).join("")}</div>` : ""}
    ${r.lido === "servidor" ? `<p class="lede" style="font-size:13px;line-height:18px;margin-top:10px">O arquivo foi lido no servidor, com a sua autorização, e não foi guardado.</p>` : ""}
    <div class="fim">
      ${nota(r.nota, false)}
      <button class="botao" data-acao="agora">O que fazer agora</button>
    </div>
  </main>`;
};

TELAS.agora = () => {
  const r = E.resultado;
  const duvidas = E.ajuda || AJUDA_PADRAO;
  return `<main class="tela">
    <button class="voltar" data-acao="resultado">${I.voltar}Resultado</button>
    <h1>O que fazer agora</h1>
    <div class="cartao passos">${r.passos.map((p, i) => `<div class="passo"><i>${i + 1}</i><div><b>${esc(p.titulo)}</b><p>${esc(p.detalhe)}</p></div></div>`).join("")}</div>
    <h2 class="rotulo">Dúvidas sobre devolução</h2>
    <div class="cartao">
      ${duvidas.slice(0, 2).map((d, i) => `<button class="duvida" data-acao="duvida" data-i="${i}">${I.duvida}<span>${esc(d.pergunta)}</span>${I.seta}</button>`).join("")}
      <button class="duvida forte" data-acao="assistente">${I.conversa(20)}<span>Perguntar ao assistente</span>${I.seta}</button>
    </div>
    <div class="fim">
      ${r.relatavel ? `${nota("Enviamos só o site e o código Pix, sem os seus dados.", false)}<button class="botao suave" data-acao="relatar">Relatar este golpe</button>`
        : `<button class="botao suave" data-acao="fechar">Conferir outra cobrança</button>`}
    </div>
  </main>`;
};

TELAS.assistente = () => {
  const ultima = E.conversa[E.conversa.length - 1];
  return `<main class="tela conversa">
    <header class="nav"><button class="voltar" data-acao="agora">${I.voltar}Voltar</button><span class="nav-titulo">Assistente</span><span></span></header>
    <p class="aviso">${I.conversa(13)}<span>Respondo só sobre devolução de Pix e contestação de boleto.</span></p>
    <div class="mensagens" aria-live="polite">
      ${E.conversa.map((m) => m.de === "voce" ? `<div class="bolha eu">${esc(m.texto)}</div>`
        : `<div class="bolha ele">${esc(m.texto)}${m.fonte ? `<span class="fonte">Fonte: ${esc(m.fonte)}</span>` : ""}</div>`).join("")}
      ${E.digitando ? `<div class="digitando">Escrevendo…</div>` : ""}
      ${!E.digitando && ultima?.sugestoes?.length ? `<div class="sugestoes">${ultima.sugestoes.map((s) => `<button class="sugestao" data-acao="sugestao">${esc(s)}</button>`).join("")}</div>` : ""}
      ${!E.conversa.length ? `<div class="sugestoes">${["Já paguei o Pix. Consigo o dinheiro de volta?", "E se foi um boleto?", "O que falo para o banco?"].map((s) => `<button class="sugestao" data-acao="sugestao">${s}</button>`).join("")}</div>` : ""}
    </div>
    <div class="fim">${nota("Orientação geral. Não substitui seu banco nem um advogado.", false)}
      <div class="barra"><form data-form="pergunta"><input name="pergunta" maxlength="300" placeholder="Pergunte sobre devolução" aria-label="Pergunte sobre devolução" autocomplete="off" enterkeyhint="send"><button class="enviar" aria-label="Enviar">${I.enviar}</button></form></div>
    </div>
  </main>`;
};

TELAS.relatado = () => `<main class="tela">
    <div class="centro">
      <div class="bola">${I.aviao}</div>
      <h2>Relato enviado</h2>
      <span class="estado">Em análise</span>
      <p>Obrigado. Seu relato não dispara mensagens para ninguém. Antes, ele passa por uma análise.</p>
    </div>
    <h2 class="rotulo rente">Como funciona a análise</h2>
    <div class="cartao etapas">
      <div class="etapa feita"><b>Relato recebido</b><span>Agora</span></div>
      <div class="etapa"><b>Busca de casos parecidos</b><span>Outros relatos e notícias de fontes confiáveis</span></div>
      <div class="etapa"><b>Revisão por uma pessoa</b><span>Nossa equipe decide se é golpe</span></div>
      <div class="etapa"><b>Golpe confirmado</b><span>Aparece para quem conferir algo parecido</span></div>
    </div>
    <div class="fim">
      ${nota("Nunca divulgamos telefones nem dados de pessoas.")}
      <button class="botao" data-acao="fechar">Concluir</button>
    </div>
  </main>`;

// ------------------------------------------------------------------ folhas
function abrirFolha(html) {
  fecharFolha();
  const fundo = document.createElement("div");
  fundo.className = "fundo";
  fundo.innerHTML = `<div class="folha" role="dialog" aria-modal="true">${html}</div>`;
  fundo.addEventListener("click", (ev) => { if (ev.target === fundo) fecharFolha(); });
  document.body.appendChild(fundo);
  (fundo.querySelector("[data-foco]") || fundo.querySelector("button"))?.focus();
}
function fecharFolha() { document.querySelector(".fundo")?.remove(); }
const topoFolha = (titulo) => `<div class="folha-topo"><h2>${esc(titulo)}</h2><button data-acao="fechar-folha">Fechar</button></div>`;

function folhaSobre() {
  abrirFolha(`${topoFolha("Como o Escudo funciona")}
    <p>O Escudo confere o que dá para conferir numa cobrança e mostra de onde veio cada sinal.</p>
    <h3>O que ele nunca faz</h3>
    <ul><li>Nunca diz que uma cobrança é segura. Mostra sinais encontrados, nenhum sinal ou não verificável.</li>
    <li>Nunca envia links e nunca pede senha, dados ou pagamento.</li></ul>
    <h3>Seus dados</h3>
    <ul><li>O print é lido no seu celular. A imagem não é enviada.</li>
    <li>CPF e telefone são escondidos antes do envio e de novo no servidor.</li>
    <li>O texto lido, já sem esses dados, é usado para achar a empresa citada, o CNPJ, o link e o código. Nada é guardado.</li>
    <li>Se a leitura no celular falhar, o Escudo pergunta antes de enviar o arquivo.</li>
    <li>Para conferir um site, só o nome dele (ex.: exemplo.com) é consultado no registro de domínios e no VirusTotal. O link inteiro não é enviado.</li></ul>
    <h3>Limites</h3>
    <ul><li>Nomes de pessoas no print podem não ser escondidos.</li>
    <li>Um golpe novo pode não deixar sinais. Na dúvida, fale com a empresa por um canal oficial.</li></ul>
    <button class="botao suave" data-acao="exemplo">Ver um exemplo fictício</button>
    <a class="botao suave" href="/exemplos/print-energia-sul.png" download>Baixar um print fictício para testar</a>`);
}
function folhaColar() {
  const p = PEDIDOS[E.pedido];
  abrirFolha(`${topoFolha(p.colar[0])}
    <textarea class="campo" id="colado" rows="5" maxlength="6000" placeholder="${p.dica}" data-foco></textarea>
    <p id="colado-erro" class="erro" hidden></p>
    <button class="botao" data-acao="usar-colado">Continuar</button>`);
}
function folhaConsentimento(motivo) {
  abrirFolha(`${topoFolha("Ler no servidor?")}
    <p>${esc(motivo)}</p>
    <p>Se você autorizar, o arquivo é enviado, lido na memória do servidor e descartado em seguida. Ele não é guardado. CPF e telefone são escondidos antes de qualquer análise.</p>
    <button class="botao" data-acao="consentir">Autorizar e analisar</button>
    <button class="botao suave" data-acao="fechar-folha">Não enviar</button>`);
}
function folhaDuvida(d) {
  abrirFolha(`${topoFolha(d.pergunta)}<p>${esc(d.resposta)}</p><span class="fonte">Fonte: ${esc(d.fonte)}</span>
    <button class="botao suave" data-acao="assistente">Perguntar ao assistente</button>`);
}

// ------------------------------------------------------------------ API
async function api(caminho, corpo, opcoes = {}) {
  const init = corpo instanceof FormData ? { method: "POST", body: corpo }
    : corpo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) } : {};
  let resp;
  try { resp = await fetch("/api" + caminho, { ...init, ...opcoes }); }
  catch { throw new Error("Sem conexão. Confira a internet e tente de novo."); }
  let dados = null;
  try { dados = await resp.json(); } catch { /* resposta sem JSON */ }
  if (!resp.ok) throw new Error((dados && typeof dados.detail === "string" && dados.detail) || "Não consegui conferir agora. Tente de novo em instantes.");
  return dados;
}
const pedidoAtual = () => {
  const e = E.entrada;
  return { pedido: E.pedido, pix: e.pix || null, linha: e.linha || null, texto: [e.texto, mascarar(E.relato).texto].filter(Boolean).join("\n") || null,
    links: e.links || [], cnpjs: e.cnpjs || [], empresa: E.preparo?.empresa || null };
};

// ------------------------------------------------------------------ leitura no celular
const RE = {
  pix: /000201[0-9A-Za-z\s.,:\/@*+\-_$%&()=?!;'#]{20,900}?6304[0-9A-Fa-f]{4}/,
  linha: /\b\d{5}\.?\d{5}\s*\d{5}\.?\d{6}\s*\d{5}\.?\d{6}\s*\d\s*\d{14}\b|\b8\d{10}[\s-]*\d\s*(?:\d{11}[\s-]*\d\s*){3}/,
  cnpj: /\b\d{2}\.?\d{3}\.?\d{3}\/\d{4}-?\d{2}\b/g,
  url: /\bhttps?:\/\/[^\s<>"']+|\bwww\.[^\s<>"']+|\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:com|net|org|gov|app|site|online|store|shop|info|link|top|xyz|click|live|vip|cloud|digital|br|io|me|co|example)(?:\.br)?\b(?:\/[^\s<>"']*)?/gi,
  email: /\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b/g,
  cpf: /(?<![\d.])\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)|(?<![\d.])\d{11}(?![\d.])/g,
  telefone: /(?<![\d.,])(?:\+?55[\s.-]?)?\(?\d{2}\)?[\s.-]?9?\d{4}[\s.-]?\d{4}(?![\d,])/g,
};
const BOLA = "●";

/** Esconde CPF, telefone e e-mail de um texto. Códigos, CNPJs e links da cobrança são preservados. */
function mascarar(texto) {
  let t = String(texto || "").slice(0, 6000);
  const guardados = [];
  const guardar = (m) => { guardados.push(m); return `\u0000${guardados.length - 1}\u0000`; };
  t = t.replace(RE.pix, guardar).replace(RE.url, (m, pos, tudo) => (tudo[pos - 1] === "@" ? m : guardar(m))).replace(RE.linha, guardar).replace(RE.cnpj, guardar);
  const cpf = [], telefone = [];
  t = t.replace(RE.email, "[e-mail escondido]");
  t = t.replace(RE.cpf, (m) => { const d = m.replace(/\D/g, ""); cpf.push(`${BOLA.repeat(3)}.${BOLA.repeat(3)}.${BOLA.repeat(3)}-${d.slice(-2)}`); return "[CPF escondido]"; });
  t = t.replace(RE.telefone, (m) => {
    const d = m.replace(/\D/g, "").replace(/^55(?=\d{10,11}$)/, "");
    telefone.push(`(${d.slice(0, 2)}) ${BOLA.repeat(Math.max(d.length - 6, 4))}-${BOLA.repeat(2)}${d.slice(-2)}`);
    return "[telefone escondido]";
  });
  return { texto: t.replace(/\u0000(\d+)\u0000/g, (_, i) => guardados[+i]).trim(), cpf, telefone };
}

/** O nome do recebedor dentro do código Pix tem espaços: só as quebras de linha são removidas. */
const semQuebras = (t) => String(t || "").replace(/[\r\n\t]+/g, "").trim();

/** Separa, de um texto já lido, o que é da cobrança (código, linha, CNPJ, link). */
function separar(textoBruto) {
  const m = mascarar(textoBruto);
  const pix = semQuebras((m.texto.match(RE.pix) || [""])[0]);
  const linha = (m.texto.match(RE.linha) || [""])[0].replace(/\D/g, "");
  const semCodigos = m.texto.replace(RE.pix, " ").replace(RE.linha, " ");
  const cnpjs = [...new Set((semCodigos.match(RE.cnpj) || []).map((c) => c.replace(/\D/g, "")))].slice(0, 3);
  const links = [];
  semCodigos.replace(RE.url, (achado, pos, tudo) => { if (tudo[pos - 1] !== "@" && links.length < 3) links.push(achado.replace(/[.,;:)!?]+$/, "")); return achado; });
  const resto = semCodigos.replace(/\s+/g, " ").trim();
  return { texto: resto.length >= 12 ? resto : "", pix, linha, cnpjs, links, escondidos: { cpf: m.cpf, telefone: m.telefone } };
}

const carregados = {};
function carregarScript(src) {
  carregados[src] ||= new Promise((ok, falha) => {
    const s = document.createElement("script");
    s.src = src; s.onload = ok; s.onerror = () => { delete carregados[src]; falha(new Error("falha ao carregar " + src)); };
    document.head.appendChild(s);
  });
  return carregados[src];
}

async function imagemParaTela(arquivo, ladoMaximo = 2000) {
  const bmp = await createImageBitmap(arquivo);
  const escala = Math.min(1, ladoMaximo / Math.max(bmp.width, bmp.height));
  const tela = document.createElement("canvas");
  tela.width = Math.round(bmp.width * escala); tela.height = Math.round(bmp.height * escala);
  tela.getContext("2d", { willReadFrequently: true }).drawImage(bmp, 0, 0, tela.width, tela.height);
  bmp.close?.();
  return tela;
}
function lerQr(tela) {
  for (const fator of [1, 0.5]) {
    let alvo = tela;
    if (fator !== 1) {
      alvo = document.createElement("canvas");
      alvo.width = Math.round(tela.width * fator); alvo.height = Math.round(tela.height * fator);
      alvo.getContext("2d").drawImage(tela, 0, 0, alvo.width, alvo.height);
    }
    const dados = alvo.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, alvo.width, alvo.height);
    const achado = window.jsQR(dados.data, dados.width, dados.height);
    if (achado?.data) return achado.data;
  }
  return "";
}
function prepararParaTexto(tela) {
  // Print em modo escuro (letra clara em fundo escuro): inverte para a leitura de texto funcionar melhor
  const ctx = tela.getContext("2d", { willReadFrequently: true });
  const img = ctx.getImageData(0, 0, tela.width, tela.height);
  let soma = 0;
  for (let i = 0; i < img.data.length; i += 16) soma += img.data[i] * .3 + img.data[i + 1] * .59 + img.data[i + 2] * .11;
  if (soma / (img.data.length / 16) < 110) {
    for (let i = 0; i < img.data.length; i += 4) { img.data[i] = 255 - img.data[i]; img.data[i + 1] = 255 - img.data[i + 1]; img.data[i + 2] = 255 - img.data[i + 2]; }
    ctx.putImageData(img, 0, 0);
  }
  return tela;
}
async function lerTexto(tela) {
  await carregarScript("/vendor/tesseract/tesseract.min.js");
  const leitor = await window.Tesseract.createWorker("por", 1, { workerPath: "/vendor/tesseract/worker.min.js", corePath: "/vendor/tesseract/", langPath: "/vendor/tesseract/", gzip: true });
  try { return (await leitor.recognize(tela)).data.text || ""; } finally { await leitor.terminate(); }
}

/** Lê o print inteiro no aparelho: QR Code do Pix e texto. A imagem não é enviada. */
async function lerNoCelular(arquivo) {
  const tela = await imagemParaTela(arquivo);
  await carregarScript("/vendor/jsQR.js");
  const qr = lerQr(tela);
  let texto = "";
  try { texto = await lerTexto(prepararParaTexto(tela)); } catch (erro) { console.warn("leitura de texto indisponível", erro); }
  const partes = separar(texto);
  const pixDoQr = RE.pix.test(semQuebras(qr)) ? semQuebras(qr) : "";
  const linkDoQr = !pixDoQr && /^https?:\/\//i.test(qr) ? [qr] : [];
  return { ...partes, pix: pixDoQr || partes.pix, origemPix: pixDoQr ? "qr" : partes.pix ? "texto" : "", links: [...linkDoQr, ...partes.links].slice(0, 3), lido: "celular" };
}

// ------------------------------------------------------------------ fluxos
let arquivoPendente = null;
const temOQueConferir = (e) => Boolean(e.pix || e.linha || e.cnpjs.length || e.links.length || (E.pedido === "dados" && e.texto.length > 15));

async function aoEscolherArquivo(arquivo) {
  if (!arquivo) return;
  E.erro = "";
  if (arquivo.size > 8 * 1024 * 1024) { E.erro = "O arquivo tem mais de 8 MB. Envie um print menor."; return desenhar(); }
  arquivoPendente = arquivo;
  if (arquivo.type === "application/pdf") return folhaConsentimento("Um PDF não pode ser lido no celular.");
  E.espera = "Lendo o print no seu celular…";
  ir("espera");
  try {
    E.entrada = await lerNoCelular(arquivo);
  } catch (erro) {
    console.warn(erro);
    ir("conferir", false);
    return folhaConsentimento("Não consegui ler esta imagem no celular.");
  }
  if (!temOQueConferir(E.entrada)) {
    ir("conferir", false);
    return folhaConsentimento("Não achei código, CNPJ nem link neste print lendo no celular.");
  }
  await prepararEAvancar();
}

async function prepararEAvancar() {
  E.espera = "Separando o que será conferido…";
  if (telaAtual !== "espera") ir("espera");
  try {
    E.preparo = await api("/preparar", { ...pedidoAtual(), empresa: null });
    ir("antes", false);
  } catch (erro) { E.erro = erro.message; ir("conferir", false); }
}

function usarColado() {
  const bruto = document.getElementById("colado").value.trim();
  const aviso = document.getElementById("colado-erro");
  if (bruto.length < 6) { aviso.textContent = "Cole o conteúdo antes de continuar."; aviso.hidden = false; return; }
  const partes = separar(bruto);
  const semEspaco = bruto.replace(/\s+/g, "");
  if (E.pedido === "pagar" && !partes.pix && !partes.linha) {
    const digitos = semEspaco.replace(/\D/g, "");
    if (semEspaco.startsWith("000201")) partes.pix = semQuebras(bruto);
    else if (digitos.length >= 44 && digitos.length <= 48) partes.linha = digitos;
  }
  E.entrada = { ...partes, origemPix: partes.pix ? "colado" : "", lido: "colado" };
  if (!temOQueConferir(E.entrada) && partes.texto.length < 16) {
    aviso.textContent = { pagar: "Isso não parece um Pix copia e cola nem uma linha de boleto.", link: "Isso não parece um link.", dados: "Cole o texto da mensagem." }[E.pedido];
    aviso.hidden = false; return;
  }
  fecharFolha();
  prepararEAvancar();
}

async function analisar() {
  E.espera = "Conferindo…";
  ir("espera");
  try { E.resultado = await api("/analisar", pedidoAtual()); ir("resultado", false); carregarAjuda(); }
  catch (erro) { E.erro = erro.message; ir("conferir", false); }
}

async function analisarNoServidor() {
  fecharFolha();
  E.espera = "Lendo o arquivo…";
  ir("espera");
  const corpo = new FormData();
  corpo.append("arquivo", arquivoPendente); corpo.append("pedido", E.pedido); corpo.append("consentimento", "sim");
  try { E.resultado = await api("/analisar-arquivo", corpo); E.entrada = { texto: "", lido: "servidor" }; ir("resultado", false); carregarAjuda(); }
  catch (erro) { E.erro = erro.message; ir("conferir", false); }
}

async function carregarAjuda() {
  if (E.ajuda) return;
  try { E.ajuda = (await api("/ajuda")).destaques; } catch { /* usa as dúvidas embutidas */ }
}

async function perguntar(texto) {
  texto = mascarar(texto).texto;
  if (!texto || E.digitando) return;
  const historico = E.conversa.slice(-6).map((m) => ({ de: m.de === "voce" ? "voce" : "assistente", texto: m.texto }));
  E.conversa.push({ de: "voce", texto });
  E.digitando = true; desenhar(); rolarFim();
  try {
    const r = await api("/assistente", { pergunta: texto, historico });
    E.conversa.push({ de: "assistente", texto: r.resposta, fonte: r.fonte, sugestoes: r.sugestoes });
  } catch (erro) {
    E.conversa.push({ de: "assistente", texto: erro.message, sugestoes: [] });
  }
  E.digitando = false; desenhar(); rolarFim();
}
const rolarFim = () => window.scrollTo(0, document.body.scrollHeight);

async function relatar(botao) {
  botao.disabled = true;
  if (E.exemplo) return ir("relatado");
  try {
    await api("/relatos", { ...E.resultado.relato, relato: mascarar(E.relato).texto });
    ir("relatado");
  } catch (erro) { botao.disabled = false; abrirFolha(`${topoFolha("Não foi possível relatar")}<p>${esc(erro.message)}</p>`); }
}

// ------------------------------------------------------------------ exemplo fictício (igual ao protótipo)
const EXEMPLO = {
  entrada: { texto: "", pix: "x", origemPix: "qr", linha: "", cnpjs: ["0"], links: ["x"], lido: "celular",
    escondidos: { cpf: [`${BOLA.repeat(3)}.${BOLA.repeat(3)}.${BOLA.repeat(3)}-12`], telefone: [`(11) ${BOLA.repeat(5)}-${BOLA.repeat(2)}34`] } },
  preparo: { empresa: "Energia Sul", pix: true, linha: false, cnpjs: ["0"], links: ["x"] },
  resultado: {
    nivel: "sinais", titulo: "Sinais de golpe", resumo: "3 pontos não batem com a Energia Sul", empresa: "Energia Sul",
    confirmado: "Cobranças com este site foram confirmadas como golpe pela equipe do Escudo.",
    checagens: [
      { status: "alerta", titulo: "Quem recebe o dinheiro", detalhe: "Uma pessoa, não a Energia Sul.", fonte: "Conferido no código Pix" },
      { status: "alerta", titulo: "CNPJ da mensagem", detalhe: "Aberto há 4 meses. Não é de energia.", fonte: "Conferido na Receita Federal" },
      { status: "alerta", titulo: "Site da cobrança", detalhe: "Criado há 3 dias. Não é o oficial.", fonte: "" },
      { status: "ok", titulo: "Código Pix", detalhe: "Funciona, mas não mostra quem recebe.", fonte: "" },
    ],
    nota: "Na dúvida, não pague. Fale com a Energia Sul pelo app ou pela fatura.",
    passos: [
      { titulo: "Não pague e não clique", detalhe: "Mesmo que a mensagem diga que é urgente." },
      { titulo: "Fale com a Energia Sul", detalhe: "Pelo app ou pelo número da sua fatura." },
      { titulo: "Já pagou? Fale com seu banco", detalhe: "Peça a devolução do Pix ou a contestação do boleto o quanto antes." },
    ],
    relatavel: true, relato: {},
  },
  conversa: [
    { de: "voce", texto: "Já paguei o Pix. Consigo o dinheiro de volta?" },
    { de: "assistente", texto: "Pode ser possível. Fale com seu banco o quanto antes e peça a devolução por golpe, pelo Mecanismo Especial de Devolução (MED).\n\nO banco analisa o caso. Se ainda houver saldo na conta de quem recebeu, o valor pode voltar. Registre também um boletim de ocorrência.",
      fonte: "regras do Pix, Banco Central", sugestoes: ["E se foi um boleto?", "O que falo para o banco?"] },
  ],
};
function abrirExemplo(tela = "resultado") {
  Object.assign(E, JSON.parse(JSON.stringify(EXEMPLO)), { exemplo: true, pedido: "pagar", erro: "" });
  ir(tela);
}

// ------------------------------------------------------------------ eventos
const ACOES = {
  sobre: folhaSobre, colar: folhaColar, exemplo: () => abrirExemplo(), analisar, consentir: analisarNoServidor,
  "fechar-folha": fecharFolha, "usar-colado": usarColado, inicio: () => ir("conferir"), fechar: recomecar,
  resultado: () => ir("resultado"), agora: () => ir("agora"),
  print: () => document.getElementById("arquivo").click(),
  contar: () => { E.contar = !E.contar; desenhar(); },
  assistente: () => ir("assistente"),
  duvida: (alvo) => folhaDuvida((E.ajuda || AJUDA_PADRAO)[+alvo.dataset.i]),
  sugestao: (alvo) => perguntar(alvo.textContent),
  relatar: (alvo) => relatar(alvo),
};
document.addEventListener("click", (ev) => {
  const alvo = ev.target.closest("[data-acao]");
  if (alvo && !alvo.disabled) ACOES[alvo.dataset.acao]?.(alvo);
});
document.addEventListener("change", (ev) => {
  if (ev.target.name === "pedido") { E.pedido = ev.target.value; E.erro = ""; desenhar(); }
  if (ev.target.id === "arquivo") { aoEscolherArquivo(ev.target.files[0]); ev.target.value = ""; }
});
document.addEventListener("input", (ev) => { if (ev.target.id === "relato") E.relato = ev.target.value; });
document.addEventListener("submit", (ev) => {
  ev.preventDefault();
  if (ev.target.dataset.form === "pergunta") perguntar(ev.target.pergunta.value);
});
document.addEventListener("keydown", (ev) => { if (ev.key === "Escape") fecharFolha(); });

// ------------------------------------------------------------------ início
const parametros = new URLSearchParams(location.search);
const REF = parametros.has("ref"); // só para comparar as telas com o protótipo
const telaDemo = { 1: "conferir", 2: "antes", 3: "resultado", 4: "agora", 5: "assistente", 6: "relatado" }[parametros.get("demo")];
history.replaceState({ tela: "conferir" }, "", location.pathname + location.search);
if (telaDemo && telaDemo !== "conferir") abrirExemplo(telaDemo); else desenhar();
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("/sw.js").catch(() => {});
