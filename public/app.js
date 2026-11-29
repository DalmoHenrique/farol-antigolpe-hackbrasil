/* farol antigolpe: telas e comportamento.
   O layout segue os quadros do design system no Figma (celular em 390 px, computador em 1440 px); os estilos
   ficam em app.css. Cada tela é uma função que devolve o HTML; as ações são ligadas por data-acao.
   O verbo do produto é "verificar", e os textos não usam verbos que dependem de um sentido ou de um
   aparelho (ver, clicar, tocar, digitar, ligar). */
"use strict";

// ------------------------------------------------------------------ utilidades
const app = document.getElementById("app");
const $ = (s, r = app) => r.querySelector(s);
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const brl = (v) => "R$ " + Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const dataBr = (iso) => (iso ? iso.split("-").reverse().join("/") : "");

// ------------------------------------------------------------------ ícones (traço de 2 px, como no design system)
const traco = (d, t = 20) => `<svg width="${t}" height="${t}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${d}</svg>`;
const I = {
  voltar: (t) => traco('<path d="M19 12H5M11 18l-6-6 6-6"/>', t),
  ajuda: (t) => traco('<circle cx="12" cy="12" r="10"/><path d="M9.1 9a3 3 0 0 1 5.8 1c0 2-3 3-3 3M12 17h.01"/>', t),
  camera: (t) => traco('<path d="M14.5 4h-5L7 7H4a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2V9a2 2 0 0 0-2-2h-3z"/><circle cx="12" cy="13" r="3"/>', t),
  seta: (t) => traco('<path d="M9 18l6-6-6-6"/>', t),
  escudo: (t) => traco('<path d="M5 4h14v8.5c0 4.2-3 7-7 8.5-4-1.500-7-4.300-7-8.500z"/>', t),
  escudoAlerta: (t) => traco('<path d="M5 4h14v8.5c0 4.2-3 7-7 8.5-4-1.500-7-4.300-7-8.500z"/><path d="M12 8v4M12 15.500h.01"/>', t),
  cadeado: (t) => traco('<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>', t),
  olho: (t) => traco('<path d="M9.900 9.900a3 3 0 1 0 4.200 4.200M10.700 5.100A10.400 10.400 0 0 1 12 5c7 0 10 7 10 7a13.200 13.200 0 0 1-1.700 2.700M6.600 6.600A13.500 13.500 0 0 0 2 12s3 7 10 7a9.700 9.700 0 0 0 5.400-1.600M2 2l20 20"/>', t),
  lupa: (t) => traco('<circle cx="11" cy="11" r="8"/><path d="M21 21l-4.300-4.300"/>', t),
  confere: (t) => traco('<circle cx="12" cy="12" r="10"/><path d="M8.500 12.500l2.500 2.500 4.500-5"/>', t),
  nao_confere: (t) => traco('<circle cx="12" cy="12" r="10"/><path d="M15 9l-6 6M9 9l6 6"/>', t),
  nao_verificavel: (t) => traco('<circle cx="12" cy="12" r="10"/><path d="M8 12h8"/>', t),
  atencao: (t) => traco('<path d="M10.300 3.900L1.800 18a2 2 0 0 0 1.700 3h17a2 2 0 0 0 1.700-3L13.700 3.900a2 2 0 0 0-3.400 0z"/><path d="M12 9v4M12 17h.01"/>', t),
  bandeira: (t) => traco('<path d="M6 21V4l12 6.500-12 6"/>', t),
  compartilhar: (t) => traco('<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.600 13.500l6.800 4M15.400 6.500l-6.800 4"/>', t),
  qr: (t) => traco('<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><path d="M14 14h3v3M21 14v.01M14 21h.01M17.500 21H21v-3.500"/>', t),
  documento: (t) => traco('<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5M9 13h6M9 17h4"/>', t),
  menos: (t) => traco('<circle cx="12" cy="12" r="10"/><path d="M8 12h8"/>', t),
};
/** Os dois arcos da marca: o sinal do farol. */
const arcos = (t = 16, cores = ["#1E9CBF", "#7CCDE2"]) => `<svg width="${t}" height="${t}" viewBox="0 0 24 24" fill="none" stroke-width="4.200" stroke-linecap="round" aria-hidden="true"><path d="M4 12.500a8.500 8.500 0 0 1 8.500 8.500" stroke="${cores[0]}"/><path d="M4 4a17 17 0 0 1 17 17" stroke="${cores[1]}"/></svg>`;
const NOME_ESTADO = { nao_confere: "Não confere", confere: "Confere", atencao: "Atenção", nao_verificavel: "Não verificável" };
const etiqueta = (estado) => `<span class="etiqueta ${estado}">${NOME_ESTADO[estado]}</span>`;

// ------------------------------------------------------------------ estado e navegação
const novoEstado = () => ({ codigos: [], codigo: null, escrito: { valor: null, vencimento: null, valores: [], vencimentos: [] }, tipo: "", canal: "", resultado: null, faq: null, pergunta: null, demora: false, semCodigo: null });
let E = novoEstado();
let tela = "H0";

function ir(id, opcoes = {}) {
  if (opcoes.substituir) history.replaceState({ id }, "", "#" + id); else history.pushState({ id }, "", "#" + id);
  montar(id);
}
const voltar = () => (history.state && history.length > 1 ? history.back() : ir("H0", { substituir: true }));
const PRECISA = { E3: () => E.codigo, "E1-escolha": () => E.codigos.length > 1, R: () => E.resultado, "R-det": () => E.resultado, F2: () => E.pergunta, AN: () => E.codigo };
function montar(id, opcoes = {}) {
  if (!TELAS[id] || (PRECISA[id] && !PRECISA[id]())) { id = "H0"; history.replaceState({ id }, "", "#H0"); }
  tela = id;
  app.dataset.tela = id;
  app.innerHTML = topo(id) + `<main>${TELAS[id]()}</main>` + rodape();
  PREPARA[id]?.();
  if (opcoes.manterFoco) return;
  window.scrollTo(0, 0);
  const titulo = $("h1"); // leitor de tela: o foco vai para o título da tela nova
  if (titulo) { titulo.tabIndex = -1; titulo.focus({ preventScroll: true }); }
}
window.addEventListener("popstate", (ev) => { verificacao?.abort(); montar(ev.state?.id || "H0"); });

// ------------------------------------------------------------------ topo e rodapé
const marca = () => `<a class="marca" href="#H0" data-acao="inicio" aria-label="farol antigolpe: voltar ao início"><b>farol</b>${arcos(15)}<span>antigolpe</span></a>`;
function topo(id) {
  const inicio = id === "H0";
  return `<header class="topo${inicio ? " inicio" : ""}"><div class="caixa">
    <div class="topo-esq">${inicio ? "" : `<button class="voltar" data-acao="voltar">${I.voltar(16)}Voltar</button>`}${marca()}</div>
    ${inicio ? "" : `<button class="ajuda" data-acao="faq">${I.ajuda(18)}FAQ</button>`}
    <nav class="nav" aria-label="Principal"><a href="#H0" data-acao="como">Como funciona</a><a href="#F1" data-acao="faq">FAQ</a>
      ${inicio ? "" : `<button class="botao menor" data-acao="verificar">Verificar uma cobrança</button>`}</nav>
  </div></header>`;
}
const rodape = () => `<footer class="rodape"><div class="caixa">
  <p>${I.escudo(16)}<span>O farol antigolpe nunca envia links nem pede seus dados.</span></p>
  <nav aria-label="Rodapé"><a href="#PV" data-acao="privacidade">Sua privacidade</a><span aria-hidden="true">·</span><a href="#H0" data-acao="como">Como funciona</a></nav>
</div></footer>`;

// ------------------------------------------------------------------ telas
const TELAS = {};
const PREPARA = {};

TELAS.H0 = () => `
  <section class="heroi"><div class="caixa">
    <div class="heroi-texto">
      <span class="selo">${arcos(14)}Boas-vindas ao farol antigolpe</span>
      <h1>Recebeu um boleto, código ou Pix suspeito?</h1>
      <p class="apoio">Cole o código ou envie o print e descubra se há sinais de golpe antes de pagar.</p>
      <div class="chamada">
        <button class="botao grande" data-acao="verificar">${I.qr(22)}Verificar cobrança</button>
        <a class="elo" href="#F1" data-acao="faq">Já pagou ou caiu num golpe? Saiba o que fazer</a>
      </div>
      <div class="garantias-curtas"><span>${I.escudo(14)}Gratuito e sem login</span><span>${I.cadeado(14)}Sua imagem não sai do aparelho</span></div>
    </div>
    <aside class="exemplo" aria-label="Exemplo de verificação">
      <div class="exemplo-topo"><img src="/brand/icone-leitura.png" alt="" width="56" height="56">
        <div><h2>Leitura automática do código</h2><p>Compara os dados da cobrança com o que está gravado no código</p></div></div>
      <div class="cartao">
        <div class="exemplo-linha">${I.nao_confere(18)}<div><b>Tipo de cobrança</b><small>Ex.: conta de luz em boleto comum de banco</small></div>${etiqueta("nao_confere")}</div>
        <div class="exemplo-linha">${I.confere(18)}<div><b>Valor no código</b><small>Compara o valor da cobrança com o do código</small></div>${etiqueta("confere")}</div>
        <div class="exemplo-linha">${I.nao_verificavel(18)}<div><b>Quem recebe</b><small>Procura o destino do pagamento na base de golpes já identificados</small></div>${etiqueta("nao_verificavel")}</div>
      </div>
      <p class="exemplo-nota">${I.escudo(16)}<span>Seus dados pessoais são ocultados antes da análise.</span></p>
    </aside>
  </div></section>
  <section class="como caixa" id="como-funciona">
    <span class="sobre">Como funciona</span>
    <h2>Verificação em 3 passos simples</h2>
    <div class="passos-cartoes">
      <article class="cartao passo-cartao"><header><span class="numero">1</span>${I.camera(20)}</header>
        <h3>Envie o print ou cole o código</h3><p>Pode mandar o print da mensagem ou colar o código Pix ou do boleto.</p></article>
      <article class="cartao passo-cartao"><header><span class="numero">2</span>${I.lupa(20)}</header>
        <h3>Verificamos pelo próprio código</h3><p>Comparamos o que está escrito na mensagem com os dados reais gravados no código e com nossa base de golpes já identificados.</p></article>
      <article class="cartao passo-cartao"><header><span class="numero">3</span>${I.confere(20)}</header>
        <h3>Saiba o que fazer agora</h3><p>Informamos o que bate, o que não confere e os próximos passos práticos.</p></article>
    </div>
    <div class="cartao garantias">
      <div class="garantia"><span class="quadro">${I.escudo(18)}</span><div><b>Leitura no seu aparelho</b><small>A imagem não sai do navegador.</small></div></div>
      <div class="garantia"><span class="quadro">${I.olho(18)}</span><div><b>Dados pessoais ocultados</b><small>CPF, telefone, e-mail e cartão são escondidos.</small></div></div>
      <div class="garantia"><span class="quadro">${I.cadeado(18)}</span><div><b>Sem login nem cadastro</b><small>Use na hora da dúvida, sem criar conta.</small></div></div>
    </div>
  </section>`;

TELAS.E1 = () => `<div class="caixa estreita">
  <h1>O que você quer verificar?</h1>
  <p class="apoio">Envie o print da cobrança ou cole o código Pix ou do boleto.</p>
  <div class="soltar" id="soltar">
    <span class="quadro maior">${I.camera(22)}</span>
    <p>Envie um print ou arquivo da cobrança.</p>
    <button class="botao" data-acao="arquivo" id="botao-arquivo">Escolher arquivo</button>
    <p>Formatos aceitos: JPEG, PNG ou PDF (até 5 MB)<br>Seu arquivo não sai do aparelho.</p>
    <p class="aviso-erro" id="aviso-arquivo" role="alert" hidden></p>
  </div>
  <div class="ou">ou</div>
  <label class="rotulo" for="codigo">Cole o código Pix ou código do boleto</label>
  <input class="campo" id="codigo" type="text" autocomplete="off" maxlength="6000" placeholder="00020126580014br.gov.bcb.pix…">
  <div class="fim"><button class="botao" data-acao="colado">Verificar</button></div>
</div>`;

TELAS["E1-erro"] = () => {
  if (E.semCodigo) { // documento lido por inteiro (PDF com texto ou texto colado) e sem código nenhum
    const partes = [E.escrito.valor != null && "valor de " + brl(E.escrito.valor), E.escrito.vencimento && "vencimento em " + dataBr(E.escrito.vencimento)].filter(Boolean);
    return `<div class="caixa estreita"><div class="cartao central">
      <span class="sinal cinza">${arcos(40, ["#9EA2AE", "#C5C8D0"])}</span>
      <h1>Não há código de pagamento neste documento</h1>
      <p class="apoio">Lemos o documento inteiro e ele não traz código Pix, código de barras nem linha digitável. Sem código, não há o que verificar.${partes.length ? " O que lemos: " + partes.join(" e ") + "." : ""}</p>
      ${E.semCodigo.automatico ? `<div class="lembrete nota">${I.escudo(22)}<span>O documento informa pagamento automático: o valor é cobrado direto na sua conta, sem código. No app do seu banco, verifique se essa autorização foi feita por você.</span></div>` : ""}
      <button class="botao" data-acao="verificar">Tentar de novo</button>
    </div></div>`;
  }
  return `<div class="caixa estreita"><div class="cartao central">
  <span class="sinal cinza">${arcos(40, ["#9EA2AE", "#C5C8D0"])}</span>
  <h1>Não encontramos nenhum código de cobrança</h1>
  <p class="apoio">Nenhuma cobrança foi analisada ainda. Verifique se a imagem está nítida, sem cortes e mostra a linha digitável, o código de barras ou o código Pix.</p>
  <button class="botao" data-acao="verificar">Tentar de novo</button>
</div></div>`;
};

TELAS["E1-escolha"] = () => `<div class="caixa estreita">
  <h1>Encontramos mais de um código de pagamento</h1>
  <p class="apoio">Escolha qual cobrança deseja verificar primeiro. Você pode verificar a outra depois, se precisar.</p>
  <div class="opcoes">${E.codigos.map((c, i) => {
    const pix = c.tipo === "pix";
    const titulo = `${c.rotulo}${c.valor != null ? " · " + brl(c.valor) : ""}`;
    const sub = pix ? "Código copia e cola" + (c.valor == null ? " · Sem valor no código" : "")
      : ["Linha digitável", c.banco && "Banco " + c.banco, c.vencimento && "Venc. " + dataBr(c.vencimento)].filter(Boolean).join(" · ");
    return `<button class="cartao opcao" data-acao="escolher" data-i="${i}"><span class="quadro">${pix ? I.qr(20) : I.documento(20)}</span>
      <div><b>${esc(titulo)}</b><small>${esc(sub)}</small></div>${I.seta(18)}</button>`;
  }).join("")}</div>
</div>`;

const TIPOS = [["luz", "Luz"], ["agua", "Água"], ["telefone", "Telefone ou internet"], ["prefeitura", "Prefeitura ou IPTU"], ["multa", "Multa de trânsito"],
  ["loja", "Compra online ou em loja"], ["servico", "Serviço avulso ou profissional"], ["outra", "Outra"]];
const CANAIS = [["sms", "SMS"], ["whatsapp", "WhatsApp"], ["email", "E-mail"], ["ligacao", "Ligação"], ["outro", "Outro canal"]];
const pilulas = (grupo, lista, atual, rotuloGrupo) => `<div class="pilulas" role="radiogroup" aria-label="${rotuloGrupo}">${lista.map(([v, nome]) =>
  `<button class="pilula" role="radio" aria-checked="${atual === v}" data-acao="pilula" data-grupo="${grupo}" data-v="${v}">${nome}</button>`).join("")}</div>`;
TELAS.E3 = () => `<div class="caixa estreita">
  <h1>Do que se trata essa cobrança?</h1>
  <p class="apoio escuro">Comparamos a sua escolha com o tipo de documento ou serviço identificado no código.</p>
  ${pilulas("tipo", TIPOS, E.tipo, "Do que se trata essa cobrança?")}
  <div class="divisor"></div>
  <h2 class="pergunta-2">Por onde você recebeu essa cobrança?</h2>
  ${pilulas("canal", CANAIS, E.canal, "Por onde você recebeu essa cobrança?")}
  <div class="fim"><div><p class="aviso-erro" id="aviso-tipo" role="alert" hidden>Escolha do que se trata a cobrança para verificar.</p>
    <button class="botao" data-acao="confirmar-tipo">Verificar</button></div></div>
</div>`;

TELAS.AN = () => `<div class="caixa estreita"><div class="cartao central" aria-live="polite">
  <span class="sinal vivo">${arcos(40)}</span>
  <h1>${E.demora ? "Ainda verificando…" : "Verificando…"}</h1>
  ${E.demora ? `<button class="botao contorno" data-acao="cancelar">Cancelar</button>` : ""}
</div></div>`;

const FAIXA = { sinais: ["Sinais de golpe", I.escudoAlerta], sem_sinais: ["Sem sinais de golpe", I.escudo], nao_verificado: ["Não foi possível verificar", I.escudo] };
TELAS.R = () => {
  const r = E.resultado, [nomeFaixa, icone] = FAIXA[r.estado];
  const itens = r.itens.map((i) => `<button class="item" data-acao="detalhes">
      <span class="item-topo">${I[i.estado](18)}<b>${esc(i.titulo)}</b>${etiqueta(i.estado)}</span>
      <p>${i.linhas.map(esc).join(" ")}</p></button>`).join("");
  const passos = r.passos.map((p, n) => `<li><span class="numero">${n + 1}</span><div><b>${esc(p.titulo)}</b>${p.detalhe ? `<small>${esc(p.detalhe)}</small>` : ""}</div></li>`).join("");
  const destaque = r.alerta
    ? `<div class="alerta" role="alert">${I.bandeira(22)}<div><b>${esc(r.alerta.titulo)}</b><p>${esc(r.alerta.texto)}</p></div></div>`
    : r.estado === "sinais" ? "" : `<div class="lembrete">${I.escudo(22)}<span>Nunca use o número ou o link da mensagem.</span></div>`;
  return `<div class="caixa resultado">
    <div class="faixa ${r.estado}" role="status">${icone(20)}<span>${nomeFaixa}</span></div>
    <h1>${esc(r.titulo)}</h1>
    ${r.resumo ? `<p class="apoio">${esc(r.resumo)}</p>` : ""}
    <div class="colunas">
      <div class="coluna">
        <section class="cartao bloco"><h2>O que encontramos</h2><p>${esc(r.intro)} Abra um item para verificar os detalhes.</p>${itens}</section>
        <div class="acoes largas"><button class="botao contorno" data-acao="detalhes">Verificar todos os detalhes</button>
          <button class="botao" data-acao="compartilhar">${I.compartilhar(22)}Compartilhar</button></div>
      </div>
      <div class="coluna">
        ${destaque}
        <section class="cartao passos"><h2>${esc(r.titulo_passos)}</h2><ol>${passos}</ol>
          <a class="elo forte" href="#F1" data-acao="faq">Tem mais dúvidas? Acesse nossa FAQ</a></section>
      </div>
    </div>
  </div>`;
};

TELAS["R-det"] = () => {
  const r = E.resultado, [nomeFaixa, icone] = FAIXA[r.estado];
  const quem = r.itens.find((i) => i.id === "quem");
  return `<div class="caixa resultado">
    <div class="faixa ${r.estado}">${icone(20)}<span>${nomeFaixa} · ${esc(r.titulo)}</span></div>
    <h1>Todos os detalhes</h1>
    <p class="apoio">Entenda cada verificação, com explicação simples, fonte consultada e horário.</p>
    <div class="detalhes">${r.itens.map((i) => `<article class="cartao detalhe"><header><h2>${esc(i.titulo)}</h2>${etiqueta(i.estado)}</header>
      <p>${esc(i.detalhe || i.linhas.join(" "))}</p><footer>Fonte: ${esc(i.fonte_detalhe || i.fonte)} · Consultado hoje, ${esc(r.consultado_em)}</footer></article>`).join("")}</div>
    <button class="quem" data-acao="quem" aria-expanded="false" aria-controls="quem-corpo">
      <span class="quem-topo">${I.lupa(22)}<div><b>Quem recebe, em detalhe</b><small>Saiba o que a gente lê do código e o que só o seu banco informa.</small></div><span class="chevron">${I.seta(18)}</span></span>
      <div class="quem-corpo" id="quem-corpo" hidden>
        <p><strong>No código:</strong> ${esc(quem ? quem.linhas.join(" ") : "o código não traz dados de quem recebe.")}</p>
        <p><strong>No app do seu banco:</strong> o nome e o CNPJ ou CPF de quem vai receber aparecem antes da confirmação do pagamento. Se o nome for diferente do esperado, cancele.</p>
      </div>
    </button>
    <div class="fim espaco"><button class="botao contorno" data-acao="voltar">Voltar ao resultado</button></div>
  </div>`;
};

TELAS.F1 = () => `<div class="caixa leitura">
  <h1>FAQ</h1>
  <p class="apoio escuro">As principais dúvidas sobre possíveis golpes respondidas em uma tela.</p>
  <div class="perguntas espaco" id="perguntas">${(E.faq || []).map((q, i) =>
    `<button class="cartao pergunta" data-acao="pergunta" data-i="${i}"><span>${esc(q.pergunta)}</span>${I.seta(18)}</button>`).join("")}</div>
</div>`;
PREPARA.F1 = async () => {
  if (E.faq) return;
  try { E.faq = (await api("/ajuda")).perguntas; } catch { E.faq = []; }
  if (tela === "F1") montar("F1", { manterFoco: true });
};
TELAS.F2 = () => { const q = E.pergunta; return `<div class="caixa leitura">
  <span class="sobre forte">FAQ</span>
  <h1 style="margin-top:14px">${esc(q.pergunta)}</h1>
  <article class="cartao resposta">${q.resposta.split(/\n\n+/).map((p) => `<p>${esc(p)}</p>`).join("")}
    <footer>Fonte: ${esc(q.fonte)}${q.revisado ? " · Revisado em " + esc(q.revisado) : ""}</footer></article>
  <div class="acoes" style="align-items:center"><button class="botao neutro" data-acao="faq">Voltar às perguntas</button></div>
</div>`; };

TELAS.PV = () => `<div class="caixa leitura">
  <h1>Sua privacidade</h1>
  <p class="apoio escuro">O que acontece com o que você envia, em quatro pontos.</p>
  <div class="destaque">${I.escudo(18)}<span>O arquivo fica no seu aparelho. Só analisamos o texto, sem seus dados pessoais.</span></div>
  <p class="sobre forte espaco">Nossos compromissos</p>
  <div class="cartao compromissos">
    <div class="compromisso"><span class="quadro">${I.lupa(18)}</span><div><b>A leitura do arquivo acontece dentro do navegador</b><small>A imagem não é enviada para nenhum servidor.</small></div></div>
    <div class="compromisso"><span class="quadro">${I.cadeado(18)}</span><div><b>CPF, telefone, e-mail e cartão são escondidos</b><small>A gente oculta esses dados antes de qualquer análise.</small></div></div>
    <div class="compromisso"><span class="quadro">${I.menos(18)}</span><div><b>Não pedimos login nem cadastro</b><small>Use na hora da dúvida, sem criar conta.</small></div></div>
    <div class="compromisso"><span class="quadro">${I.bandeira(18)}</span><div><b>Guardamos só o destino de pagamentos com sinais de golpe</b><small>Sua mensagem e seus dados ficam com você.</small></div></div>
  </div>
  <div class="acoes"><button class="botao grande" data-acao="verificar">Verificar uma cobrança</button></div>
</div>`;

TELAS.X0 = () => `<div class="caixa estreita"><div class="cartao central">
  <span class="sinal cinza">${arcos(40, ["#9EA2AE", "#C5C8D0"])}</span>
  <h1>Algo deu errado. Tente de novo.</h1>
  <p class="apoio">Nada foi verificado. Nenhuma informação sua foi guardada.</p>
  <button class="botao" data-acao="inicio">Voltar ao início</button>
</div></div>`;

// ------------------------------------------------------------------ ações
const MENSAGEM = "Verifiquei uma cobrança no farol antigolpe. Pode verificar comigo?";
/** Abre o compartilhamento do aparelho. A mensagem é fixa: não leva resultado, valor, chave nem link. */
async function compartilhar() {
  api("/evento", { evento: "compartilhou" }).catch(() => {});
  if (navigator.share) { try { await navigator.share({ text: MENSAGEM }); return; } catch (e) { if (e.name === "AbortError") return; } }
  window.open("https://wa.me/?text=" + encodeURIComponent(MENSAGEM), "_blank", "noopener");
}
function comoFunciona() {
  if (tela !== "H0") ir("H0");
  document.getElementById("como-funciona")?.scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}
const ACOES = {
  inicio: () => { E = novoEstado(); ir("H0"); },
  voltar, como: comoFunciona, faq: () => ir("F1"), privacidade: () => ir("PV"),
  verificar: () => { E = novoEstado(); ir("E1"); },
  arquivo: () => escolherArquivo(),
  colado: () => { const c = $("#codigo"), v = c.value.trim(); if (v.length < 8) return c.focus(); entregarLeitura(mascarar(v)); },
  escolher: (b) => { E.codigo = E.codigos[+b.dataset.i]; ir("E3"); },
  pilula: (b) => {
    E[b.dataset.grupo] = b.dataset.v;
    b.parentElement.querySelectorAll(".pilula").forEach((p) => p.setAttribute("aria-checked", p === b));
    if (b.dataset.grupo === "tipo") $("#aviso-tipo").hidden = true;
  },
  "confirmar-tipo": () => { if (E.tipo) verificarAgora(); else $("#aviso-tipo").hidden = false; },
  cancelar: () => { verificacao?.abort(); ir("E3", { substituir: true }); },
  detalhes: () => ir("R-det"),
  compartilhar,
  quem: (b) => { const aberto = b.getAttribute("aria-expanded") === "true"; b.setAttribute("aria-expanded", !aberto); $("#quem-corpo").hidden = aberto; },
  pergunta: (b) => { E.pergunta = E.faq[+b.dataset.i]; if (E.pergunta) ir("F2"); },
};
document.addEventListener("click", (ev) => {
  const el = ev.target.closest("[data-acao]");
  if (!el || !app.contains(el) || el.disabled) return;
  if (el.tagName === "A") ev.preventDefault();
  ACOES[el.dataset.acao]?.(el);
});

// ------------------------------------------------------------------ API
async function api(caminho, corpo, sinal) {
  const init = corpo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) } : {};
  let resp;
  try { resp = await fetch("/api" + caminho, { ...init, signal: sinal }); } catch (e) { if (e.name === "AbortError") throw e; throw new Error("rede"); }
  const dados = await resp.json().catch(() => null);
  if (!resp.ok) throw new Error((dados && typeof dados.detail === "string" && dados.detail) || "erro");
  return dados;
}

// ------------------------------------------------------------------ privacidade: esconde dados pessoais antes de enviar
const RE = {
  // o fim do código ("6304" e o CRC) pode vir cortado por quebra de linha ou por hífen do celular
  pix: /000201[0-9A-Za-z\s.,:\/@*+\-_$%&()=?!;'#]{20,900}6[\s-]*3[\s-]*0[\s-]*4(?:[\s-]*[0-9A-Fa-f]){4}/g,
  pixSolto: /000201[^\n]{10,}(?:\n[^\n]+){0,9}/g, // código com o final ilegível: preserva as linhas seguidas dele
  numerao: /\d(?:[\s.\-]{0,3}[\dOolI|SB]){43,60}/g, // aceita letra parecida no lugar de dígito (leitura de imagem)
  cnpj: /\b\d{2}\.?\d{3}\.?\d{3}\/\d{4}-?\d{2}\b/g,
  email: /\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b/g,
  cartao: /(?<![\d.])(?:\d{4}[ -]?){3}\d{1,7}(?![\d,])/g,
  cpf: /(?<![\d.])\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)|(?<![\d.])\d{11}(?![\d.])/g,
  telefone: /(?<![\d.,])(?:\+?55[\s.-]?)?\(?\d{2}\)?[\s.-]?9?\d{4}[\s.-]?\d{4}(?![\d,])/g,
};
function mascarar(texto) {
  let t = String(texto || "").slice(0, 20000);
  const guardados = [];
  const guardar = (m) => { guardados.push(m); return `\u0000${guardados.length - 1}\u0000`; };
  t = t.replace(RE.pix, guardar).replace(RE.pixSolto, guardar).replace(RE.numerao, guardar).replace(RE.cnpj, guardar);
  t = t.replace(RE.email, "[e-mail escondido]").replace(RE.cartao, "[cartão escondido]")
    .replace(RE.cpf, "[CPF escondido]").replace(RE.telefone, "[telefone escondido]");
  return t.replace(/\u0000(\d+)\u0000/g, (_, i) => guardados[+i]).trim();
}

// ------------------------------------------------------------------ leitura do arquivo no próprio aparelho
const LIMITE_ARQUIVO = 5 * 1024 * 1024;
const FORMATOS = ["image/jpeg", "image/png", "application/pdf"];
const carregados = {};
function carregarScript(src) {
  carregados[src] ||= new Promise((ok, falha) => {
    const s = document.createElement("script");
    s.src = src; s.onload = ok; s.onerror = () => { delete carregados[src]; falha(new Error(src)); };
    document.head.appendChild(s);
  });
  return carregados[src];
}
async function imagemParaTela(arquivo, lado = 2000) {
  const bmp = await createImageBitmap(arquivo);
  const k = Math.min(1, lado / Math.max(bmp.width, bmp.height));
  const c = document.createElement("canvas");
  c.width = Math.round(bmp.width * k); c.height = Math.round(bmp.height * k);
  c.getContext("2d", { willReadFrequently: true }).drawImage(bmp, 0, 0, c.width, c.height);
  bmp.close?.();
  return c;
}
const PAGINAS_PDF = 5;
/** PDF: as primeiras páginas são desenhadas e o texto delas é lido aqui mesmo, com o pdf.js. O arquivo não sai do aparelho. */
async function pdfParaTelas(arquivo) {
  const pdfjs = await import("/vendor/pdfjs/pdf.min.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = "/vendor/pdfjs/pdf.worker.min.mjs";
  const doc = await pdfjs.getDocument({ data: await arquivo.arrayBuffer() }).promise;
  try {
    const telas = [];
    let texto = "";
    for (let n = 1; n <= Math.min(doc.numPages, PAGINAS_PDF); n++) {
      const pagina = await doc.getPage(n);
      const base = pagina.getViewport({ scale: 1 });
      const viewport = pagina.getViewport({ scale: Math.min(3, 2000 / Math.max(base.width, base.height)) });
      const c = document.createElement("canvas");
      c.width = Math.round(viewport.width); c.height = Math.round(viewport.height);
      const ctx = c.getContext("2d", { willReadFrequently: true });
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
      await pagina.render({ canvasContext: ctx, viewport }).promise;
      telas.push(c);
      texto += (await pagina.getTextContent()).items.map((i) => i.str + (i.hasEOL ? "\n" : " ")).join("") + "\n\n";
    }
    return { telas, texto };
  } finally { doc.destroy(); }
}
function lerQr(c) {
  const tentar = (alvo) => {
    const d = alvo.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, alvo.width, alvo.height);
    return window.jsQR(d.data, d.width, d.height)?.data || "";
  };
  const recorte = (x, y, lado, k) => {
    const n = document.createElement("canvas");
    n.width = Math.round(lado * k); n.height = Math.round(lado * k);
    const ctx = n.getContext("2d", { willReadFrequently: true });
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, n.width, n.height);
    ctx.drawImage(c, x, y, lado, lado, 0, 0, n.width, n.height);
    return n;
  };
  for (const k of [1, 0.5]) {
    let alvo = c;
    if (k !== 1) { alvo = document.createElement("canvas"); alvo.width = Math.round(c.width * k); alvo.height = Math.round(c.height * k); alvo.getContext("2d").drawImage(c, 0, 0, alvo.width, alvo.height); }
    const r = tentar(alvo);
    if (r) return r;
  }
  // QR Code pequeno numa página grande (fatura em PDF): procura por partes, com sobreposição, ampliando cada uma
  const lado = Math.round(Math.min(c.width, c.height) / 2), passo = Math.round(lado / 2);
  for (let y = 0; y < c.height - passo; y += passo) {
    for (let x = 0; x < c.width - passo; x += passo) {
      const r = tentar(recorte(Math.min(x, c.width - lado), Math.min(y, c.height - lado), lado, lado < 700 ? 2 : 1.4));
      if (r) return r;
    }
  }
  return "";
}
/** Print pequeno (reduzido pelo aplicativo de mensagens): amplia antes da leitura de texto, que erra em letra miúda. */
function ampliar(c, alvo = 1500) {
  const k = c.width >= 1100 ? 1.5 : Math.min(2.5, alvo / c.width), maior = document.createElement("canvas");
  maior.width = Math.round(c.width * k); maior.height = Math.round(c.height * k);
  const ctx = maior.getContext("2d", { willReadFrequently: true });
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
  ctx.drawImage(c, 0, 0, maior.width, maior.height);
  return maior;
}
/** Apaga sublinhados (código mostrado como link): o traço encosta nas letras e a leitura troca "q" por "g", "1" por "l".
    Um sublinhado é um traço fino e comprido: o ponto difere do que está logo acima e logo abaixo, por muitos pontos seguidos. */
function tirarSublinhados(c) {
  const ctx = c.getContext("2d", { willReadFrequently: true });
  const img = ctx.getImageData(0, 0, c.width, c.height), d = img.data, L = c.width, A = c.height;
  const luz = (i) => d[i] * .3 + d[i + 1] * .59 + d[i + 2] * .11;
  const salto = Math.max(4, Math.round(L / 220)), minimo = Math.round(L * .05);
  for (let y = salto; y < A - salto; y++) {
    let inicio = -1;
    for (let x = 0; x <= L; x++) {
      const i = (y * L + x) * 4;
      const fino = x < L && Math.abs(luz(i) - luz(i - salto * L * 4)) > 45 && Math.abs(luz(i) - luz(i + salto * L * 4)) > 45;
      if (fino) { if (inicio < 0) inicio = x; continue; }
      if (inicio >= 0 && x - inicio >= minimo) {
        for (let k = inicio; k < x; k++) { const a = (y * L + k) * 4, b = a + salto * L * 4; d[a] = d[b]; d[a + 1] = d[b + 1]; d[a + 2] = d[b + 2]; }
      }
      inicio = -1;
    }
  }
  ctx.putImageData(img, 0, 0);
  return c;
}
function clarear(c) { // print em modo escuro: inverte para a leitura de texto funcionar
  const ctx = c.getContext("2d", { willReadFrequently: true });
  const img = ctx.getImageData(0, 0, c.width, c.height);
  let soma = 0;
  for (let i = 0; i < img.data.length; i += 16) soma += img.data[i] * .3 + img.data[i + 1] * .59 + img.data[i + 2] * .11;
  if (soma / (img.data.length / 16) < 110) { for (let i = 0; i < img.data.length; i += 4) { img.data[i] = 255 - img.data[i]; img.data[i + 1] = 255 - img.data[i + 1]; img.data[i + 2] = 255 - img.data[i + 2]; } ctx.putImageData(img, 0, 0); }
  return c;
}
/** Abre o arquivo no aparelho: a imagem (ou as páginas do PDF), o QR Code e, no PDF, o texto que ele já traz. */
async function abrirNoAparelho(arquivo) {
  let telas, texto = "";
  if (arquivo.type === "application/pdf") ({ telas, texto } = await pdfParaTelas(arquivo));
  else telas = [await imagemParaTela(arquivo)];
  await carregarScript("/vendor/jsQR.js");
  let qr = "";
  for (const c of telas) { qr = lerQr(c).replace(/[\r\n\t]+/g, "").trim(); if (qr) break; }
  // PDF escaneado (só a foto do boleto) não traz texto: aí vale a leitura de texto na imagem
  return { telas, qr, texto: texto.replace(/\s/g, "").length >= 40 ? texto : "" };
}
/** Leitura de texto na imagem. A leitura erra de jeitos diferentes conforme o tamanho da letra: a imagem "ampliada" recupera
    letra miúda, e a "reduzida" recupera letra muito grande (o valor em destaque na tela de um aplicativo, por exemplo). */
async function lerTexto(c, modo = "normal") {
  const k = modo === "reduzida" ? 0.65 : 1, copia = document.createElement("canvas");
  copia.width = Math.round(c.width * k); copia.height = Math.round(c.height * k);
  const ctx = copia.getContext("2d", { willReadFrequently: true });
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
  ctx.drawImage(c, 0, 0, copia.width, copia.height);
  try {
    await carregarScript("/vendor/tesseract/tesseract.min.js");
    const leitor = await window.Tesseract.createWorker("por", 1, { workerPath: "/vendor/tesseract/worker.min.js", corePath: "/vendor/tesseract/", langPath: "/vendor/tesseract/", gzip: true });
    try { return (await leitor.recognize(clarear(tirarSublinhados(modo === "ampliada" ? ampliar(copia) : copia)))).data.text || ""; } finally { await leitor.terminate(); }
  } catch (e) { console.warn("leitura de texto indisponível", e); return ""; }
}

// ------------------------------------------------------------------ enviar a cobrança e verificar
function escolherArquivo() {
  let entrada = document.getElementById("arquivo");
  if (!entrada) {
    entrada = Object.assign(document.createElement("input"), { type: "file", id: "arquivo", accept: FORMATOS.join(","), hidden: true });
    entrada.addEventListener("change", () => { const f = entrada.files[0]; entrada.value = ""; if (f) lerArquivo(f); });
    document.body.appendChild(entrada);
  }
  entrada.click();
}
function avisarArquivo(texto) { const a = $("#aviso-arquivo"); if (a) { a.textContent = texto; a.hidden = false; } }
async function lerArquivo(arquivo) {
  if (!FORMATOS.includes(arquivo.type) && !arquivo.type.startsWith("image/")) return avisarArquivo("Formato não aceito. Envie um arquivo JPEG, PNG ou PDF, ou cole o código.");
  if (arquivo.size > LIMITE_ARQUIVO) return avisarArquivo("O arquivo passa de 5 MB. Envie um arquivo menor ou cole o código.");
  const botao = $("#botao-arquivo");
  if (botao) { botao.disabled = true; botao.textContent = "Lendo o arquivo…"; }
  let aberto;
  try { aberto = await abrirNoAparelho(arquivo); } catch (e) {
    console.warn(e);
    if (e?.name === "PasswordException") { // PDF com senha: não dá para abrir no aparelho
      if (botao) { botao.disabled = false; botao.textContent = "Escolher arquivo"; }
      return avisarArquivo("Este PDF pede senha. Envie um print da página do pagamento ou cole o código.");
    }
    return ir("E1-erro");
  }
  try {
    const codigos = aberto.qr ? [aberto.qr] : [];
    // Sem texto no arquivo, lê o texto na imagem: no PDF escaneado, nas duas primeiras páginas
    const lerTelas = async (modo) => { let lido = ""; for (const c of aberto.telas.slice(0, 2)) lido += (await lerTexto(c, modo)) + "\n\n"; return lido; };
    // Primeiro a leitura normal. Só quando ela não acha código nenhum é que vem a segunda, com a imagem ampliada.
    let r = await api("/ler", { texto: mascarar(aberto.texto || await lerTelas("normal")), codigos });
    if (!r.codigos.length && !aberto.texto) r = await api("/ler", { texto: mascarar(await lerTelas("ampliada")), codigos });
    // Código achado, mas nenhum valor escrito: o valor pode estar em letra grande, que só a imagem reduzida recupera.
    if (r.codigos.length && !r.escrito.valores.length && !aberto.texto) {
      const extra = (await api("/ler", { texto: mascarar(await lerTelas("reduzida")), codigos: [] })).escrito;
      r.escrito = { valor: extra.valor, valores: extra.valores, vencimento: r.escrito.vencimento || extra.vencimento,
        vencimentos: [...new Set([...r.escrito.vencimentos, ...extra.vencimentos])].slice(0, 12) };
    }
    seguirComLeitura(r, !!aberto.texto);
  } catch (e) { console.warn(e); ir("X0"); }
}
async function entregarLeitura(texto, codigos = []) {
  try { seguirComLeitura(await api("/ler", { texto, codigos }), true); } catch (e) { console.warn(e); ir("X0"); }
}
/** `textoExato`: o texto veio colado ou de um PDF com texto, e não da leitura de imagem. Só nesse caso dá para afirmar
    que o documento não traz código; na leitura de imagem o código pode existir e não ter sido lido. */
function seguirComLeitura(r, textoExato = false) {
  E.codigos = r.codigos; E.escrito = r.escrito; // valor e vencimento principais, mais todos os que apareceram na mensagem
  E.semCodigo = !r.codigos.length && textoExato && r.lido ? { automatico: r.pagamento_automatico } : null;
  if (!r.codigos.length) return ir("E1-erro");
  if (r.codigos.length > 1) return ir("E1-escolha");
  E.codigo = r.codigos[0];
  ir("E3");
}
PREPARA.E1 = () => {
  const area = $("#soltar"); // no computador, a área do arquivo também aceita arrastar
  area.addEventListener("dragover", (ev) => { ev.preventDefault(); area.classList.add("sobre-ele"); });
  area.addEventListener("dragleave", () => area.classList.remove("sobre-ele"));
  area.addEventListener("drop", (ev) => { ev.preventDefault(); area.classList.remove("sobre-ele"); const arq = ev.dataTransfer.files[0]; if (arq) lerArquivo(arq); });
  $("#codigo").addEventListener("keydown", (ev) => { if (ev.key === "Enter") ACOES.colado(); });
};

let verificacao = null;
async function verificarAgora() {
  E.demora = false;
  ir("AN");
  verificacao = new AbortController();
  const inicio = Date.now();
  const demora = setTimeout(() => { if (tela === "AN") { E.demora = true; montar("AN", { manterFoco: true }); } }, 8000);
  try {
    // Vai só o que foi lido da mensagem. Sem valor ou data escritos, não há comparação.
    const r = await api("/conferir", { codigo: E.codigo.codigo, tipo_cobranca: E.tipo, canal: E.canal || "outro", escrito: E.escrito }, verificacao.signal);
    await new Promise((ok) => setTimeout(ok, Math.max(0, 900 - (Date.now() - inicio))));
    if (tela !== "AN") return;
    if (r.formato === "invalido") return ir("E1-erro", { substituir: true });
    E.resultado = r;
    ir("R", { substituir: true });
  } catch (e) {
    if (e.name !== "AbortError") { console.warn(e); ir("X0", { substituir: true }); }
  } finally { clearTimeout(demora); }
}

// ------------------------------------------------------------------ início
history.replaceState({ id: "H0" }, "", "#H0");
montar("H0");
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("/sw.js").catch(() => {});
