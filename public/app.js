/* farol antigolpe: comportamento das telas.
   O visual vem pronto do protótipo (telas.js, gerado por tools/gerar_telas.py): cada tela tem a versão
   de celular ("m") e a de computador ("w"). Este arquivo escolhe a versão pela largura, preenche os
   dados e liga os botões. Os elementos são achados pelo texto e pela estrutura do próprio protótipo. */
"use strict";

// ------------------------------------------------------------------ utilidades de DOM
const app = document.getElementById("app");
const larga = matchMedia("(min-width: 960px)");
const versao = () => (larga.matches ? "w" : "m");
const $ = (s, r = app) => r.querySelector(s);
const $$ = (s, r = app) => [...r.querySelectorAll(s)];
const txt = (e) => (e?.textContent || "").replace(/\s+/g, " ").trim();
const achar = (sel, texto, r = app) => $$(sel, r).find((e) => txt(e).startsWith(texto));
const folhas = (e) => [e, ...e.querySelectorAll("*")].filter((x) => !x.closest("svg") && txt(x) && ![...x.children].some((c) => c.tagName !== "BR"));
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const linhas = (e, lista) => { e.innerHTML = lista.filter(Boolean).map(esc).join("<br>"); };
const modelo = (id, v = versao()) => { const d = document.createElement("div"); d.innerHTML = TELAS[id][v] || TELAS[id].m; return d; };
const secao = (titulo, r = app) => achar("h2", titulo, r)?.closest("section");
const brl = (v) => "R$ " + Number(v).toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const dataBr = (iso) => (iso ? iso.split("-").reverse().join("/") : "");

// ------------------------------------------------------------------ estado
const novoEstado = () => ({
  codigos: [], codigo: null, escrito: { valor: null, vencimento: null }, origem: "", tipo: "", canal: "", resultado: null,
  dados: { pediram: [], quem: "", como: "", enviou: "" }, conversa: [], faq: null, pergunta: null, relato: null, aviso: "",
});
let E = novoEstado();
let tela = "H0";

// ------------------------------------------------------------------ navegação
function ir(id, opcoes = {}) {
  if (opcoes.substituir) history.replaceState({ id }, "", "#" + id); else history.pushState({ id }, "", "#" + id);
  montar(id);
}
const voltar = () => (history.state && history.length > 1 ? history.back() : ir("H0", { substituir: true }));
const PRECISA = { E2: () => E.codigo, "E2-corrigir": () => E.codigo, E3: () => E.codigo, "E1-escolha": () => E.codigos.length > 1,
  R: () => E.resultado, "R-det": () => E.resultado, "R-quem": () => E.resultado?.quem, SH: () => true, RL1: () => E.relato,
  "R-D": () => E.dados.enviou, "O-dados": () => E.dados.enviou, F2: () => E.pergunta, D2: () => E.dados.pediram.length, D3: () => E.dados.quem, D4: () => E.dados.como };
function montar(id) {
  if (PRECISA[id] && !PRECISA[id]()) { id = "H0"; history.replaceState({ id }, "", "#H0"); }
  tela = id;
  const origem = MODELO_DE[id] ? MODELO_DE[id]() : id;
  const v = TELAS[origem][versao()] ? versao() : "m";
  app.dataset.v = v; app.dataset.tela = id;
  app.innerHTML = TELAS[origem][v];
  PREPARA[id]?.();
  ligarCabecalho();
  $$("a[href='#']").forEach((a) => a.setAttribute("href", "#" + id));
  window.scrollTo(0, 0);
}
/** No protótipo, a marca e a seta de voltar do computador são só desenho. Aqui viram botões:
    a marca leva ao início e a seta volta uma tela. */
function ligarCabecalho() {
  $$("[role='img'][aria-label='farol antigolpe']").forEach((marca) => {
    marca.dataset.toque = "farol antigolpe"; marca.tabIndex = 0;
    marca.setAttribute("role", "link"); marca.setAttribute("aria-label", "farol antigolpe: voltar ao início");
  });
  $$("header svg").filter((seta) => seta.nextElementSibling?.dataset.toque === "farol antigolpe").forEach((seta) => {
    const botao = document.createElement("button");
    botao.type = "button"; botao.setAttribute("aria-label", "Voltar");
    botao.setAttribute("style", "border:0;background:transparent;padding:10px;margin:-10px;display:flex;align-items:center;justify-content:center;border-radius:12px");
    seta.replaceWith(botao); botao.appendChild(seta);
  });
}
window.addEventListener("popstate", (ev) => { pararVoz(); montar(ev.state?.id || "H0"); });
larga.addEventListener("change", () => montar(tela));

// Qual modelo do protótipo cada tela usa quando depende do resultado
const MODELO_DE = {
  R: () => ({ sinais: E.resultado.formato === "pix" ? "R1-pix" : "R1", sem_sinais: "R2", nao_verificado: "R3" }[E.resultado.estado]),
  "R-D": () => (E.dados.enviou !== "nao" ? "R-dados-sim" : E.dados.pediram.length >= 3 ? "R-dados-3" : "R-dados"),
};

// ------------------------------------------------------------------ cliques (pelo texto do botão)
function rotulo(el) {
  if (el.dataset.toque) return el.dataset.toque;
  if (el.getAttribute("aria-label")) return el.getAttribute("aria-label");
  const f = folhas(el);
  return txt(f[0] || el);
}
document.addEventListener("click", (ev) => {
  const el = ev.target.closest("button, a, [data-toque]");
  if (!el || !app.contains(el) || el.disabled) return;
  if (el.tagName === "A") ev.preventDefault();
  const r = rotulo(el);
  const acao = ACOES[tela]?.[r] || ACOES["*"][r];
  if (acao) acao(el);
});
document.addEventListener("keydown", (ev) => {
  if ((ev.key === "Enter" || ev.key === " ") && ev.target.matches?.("[data-toque]")) { ev.preventDefault(); ev.target.click(); }
});

const recomecar = () => { E = novoEstado(); ir("H0"); };
const ACOES = { "*": {
  "farol antigolpe": recomecar, Voltar: voltar, Menu: () => ir("MENU"), Fechar: voltar, Ajuda: () => ir("F1"),
  "Sua privacidade": () => ir("PV"), "Como funciona": () => ir("CF"), "Perguntas frequentes": () => ir("F1"),
  "Conferir uma cobrança": () => { E = novoEstado(); ir("E1"); }, "Pagar alguma coisa": () => { E = novoEstado(); ir("E1"); },
  "Passar dados ou um código": () => { E = novoEstado(); ir("D1"); }, "Já aconteceu? Saiba o que fazer!": () => ir("O1"),
  "Pergunte ao assistente": () => ir("A1"), "Perguntar ao assistente": () => ir("A1"), "Voltar ao início": recomecar,
  "Voltar ao resultado": voltar, "Dúvidas sobre devolução": () => ir("F1"), "Voltar às perguntas": () => ir("F1"),
  "Ver perguntas frequentes": () => ir("F1"), "Conferir outra coisa": recomecar, "Enviar para alguém de confiança": () => ir("SH"),
  "Denunciar este caso": () => ir("RL1"), "Ajudar a proteger outras pessoas": () => ir("RL1"), "Achou suspeito mesmo assim?": () => ir("RL1"),
  "Ver todos os detalhes": () => ir("R-det"), "Enviar print": () => escolherPrint(), "Enviar outro print": () => escolherPrint(),
} };
const PREPARA = {};

// ------------------------------------------------------------------ peças reaproveitadas do protótipo
/** Troca um campo desenhado (div com texto de exemplo) por um campo de verdade, com o mesmo estilo. */
function campo(el, { tipo = "input", valor = "", dica = "", modo = "text", rotuloAcessivel = "" } = {}) {
  const c = document.createElement(tipo);
  c.setAttribute("style", el.getAttribute("style") + ";outline:none;width:100%;font-family:inherit;" + (tipo === "textarea" ? "resize:none;min-height:150px;display:block" : "display:block"));
  if (!/border:/.test(c.getAttribute("style"))) c.style.border = "0";
  c.value = valor; c.placeholder = dica; c.setAttribute("aria-label", rotuloAcessivel || dica);
  if (tipo === "input") { c.type = "text"; c.inputMode = modo; c.autocomplete = "off"; }
  el.replaceWith(c);
  return c;
}
/** Acha o grupo de pílulas ligado a um título: dentro do mesmo bloco (celular) ou logo depois dele (computador). */
function grupoDe(h1) {
  const ehGrupo = (d) => d && d.tagName === "DIV" && [...d.children].filter((c) => c.tagName === "SPAN" && /999px/.test(c.getAttribute("style") || "")).length >= 2;
  return [...h1.parentElement.children].find(ehGrupo) || [h1.parentElement.nextElementSibling].find(ehGrupo);
}
/** Grupo de opções em pílula: usa a opção marcada e a desmarcada do protótipo como estilos. */
function pilulas(grupo, valores, atual, aoEscolher, multiplo = false) {
  const itens = [...grupo.children].filter((e) => e.tagName === "SPAN");
  const vezes = {};
  itens.forEach((e) => { const st = e.getAttribute("style"); vezes[st] = (vezes[st] || 0) + 1; });
  const marcada = itens.find((e) => vezes[e.getAttribute("style")] === 1) || itens[0]; // a opção marcada é a de estilo diferente
  const livre = itens.find((e) => e !== marcada);
  const estilos = { on: marcada.getAttribute("style"), off: livre.getAttribute("style"), htmlOn: marcada.innerHTML, htmlOff: livre.innerHTML };
  const pintar = () => itens.forEach((e, i) => {
    const on = multiplo ? atual.includes(valores[i]) : atual === valores[i];
    const nome = txt(e);
    e.setAttribute("style", on ? estilos.on : estilos.off);
    e.setAttribute("role", multiplo ? "checkbox" : "radio"); e.setAttribute("aria-checked", on); e.tabIndex = 0;
    e.dataset.toque = "pilula"; e.dataset.i = i;
    if (!e.children.length) e.textContent = nome;
  });
  grupo.setAttribute("role", multiplo ? "group" : "radiogroup");
  grupo.addEventListener("click", (ev) => {
    const alvo = ev.target.closest("[data-toque='pilula']");
    if (!alvo) return;
    atual = valores[+alvo.dataset.i];
    aoEscolher(atual); pintar();
  });
  pintar();
}
/** Linha de conferência (ícone + título + texto + etiqueta), copiada do protótipo no estado certo. */
const COR_ESTADO = { nao_confere: "#FDECEA", confere: "#E7F4EC", atencao: "#FEF3E2", nao_verificavel: "#EEF1F4" };
const NOME_ESTADO = { nao_confere: "Não confere", confere: "Confere", atencao: "Atenção", nao_verificavel: "Não verificável" };
function modeloDeLinha(estado, v = versao()) {
  for (const id of ["R1", "R1-pix", "R2", "R3"]) {
    const linha = $$("section > div", modelo(id, v)).find((d) => d.children.length === 2 && d.children[0].tagName === "SPAN" &&
      d.children[1].tagName === "DIV" && new RegExp(COR_ESTADO[estado], "i").test(d.children[0].getAttribute("style")));
    if (linha) return linha;
  }
  return null;
}
function preencherPassos(lista, passos) {
  const itens = $$("li", lista);
  const completo = itens.find((li) => li.lastElementChild.children.length >= 2) || itens[0];
  lista.innerHTML = "";
  passos.forEach((p, i) => {
    const li = completo.cloneNode(true);
    li.firstElementChild.textContent = i + 1;
    const [titulo, detalhe] = li.lastElementChild.children;
    titulo.textContent = p.titulo;
    if (detalhe) { if (p.detalhe) detalhe.textContent = p.detalhe; else detalhe.remove(); }
    lista.appendChild(li);
  });
}
/** Linhas "rótulo | valor" dos cartões de resumo (E2, RL1, O que você contou). */
function linhasDeResumo(cartao, pares) {
  const linhasDom = [...cartao.children].filter((d) => d.tagName === "DIV");
  const simples = linhasDom.find((d) => !$("[role='img']", d)) || linhasDom[0];
  linhasDom.forEach((d) => d.remove());
  pares.forEach(([rot, valor], i) => {
    const d = simples.cloneNode(true);
    const f = folhas(d);
    f[0].textContent = rot; f[f.length - 1].textContent = valor;
    if (i === pares.length - 1) d.style.borderBottom = "0";
    cartao.appendChild(d);
  });
}

// ------------------------------------------------------------------ API
async function api(caminho, corpo, sinal) {
  const init = corpo instanceof FormData ? { method: "POST", body: corpo }
    : corpo ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) } : {};
  let resp;
  try { resp = await fetch("/api" + caminho, { ...init, signal: sinal }); } catch (e) { if (e.name === "AbortError") throw e; throw new Error("rede"); }
  const dados = await resp.json().catch(() => null);
  if (!resp.ok) throw new Error((dados && typeof dados.detail === "string" && dados.detail) || "erro");
  return dados;
}

// ------------------------------------------------------------------ privacidade: esconde dados pessoais antes de enviar
const RE = {
  pix: /000201[0-9A-Za-z\s.,:\/@*+\-_$%&()=?!;'#]{20,900}?6304[0-9A-Fa-f]{4}/g,
  numerao: /\d(?:[\s.\-]{0,3}\d){43,60}/g,
  cnpj: /\b\d{2}\.?\d{3}\.?\d{3}\/\d{4}-?\d{2}\b/g,
  email: /\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b/g,
  cartao: /(?<![\d.])(?:\d{4}[ -]?){3}\d{1,7}(?![\d,])/g,
  cpf: /(?<![\d.])\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)|(?<![\d.])\d{11}(?![\d.])/g,
  telefone: /(?<![\d.,])(?:\+?55[\s.-]?)?\(?\d{2}\)?[\s.-]?9?\d{4}[\s.-]?\d{4}(?![\d,])/g,
};
function mascarar(texto) {
  let t = String(texto || "").slice(0, 6000);
  const guardados = [];
  const guardar = (m) => { guardados.push(m); return `\u0000${guardados.length - 1}\u0000`; };
  t = t.replace(RE.pix, guardar).replace(RE.numerao, guardar).replace(RE.cnpj, guardar);
  let escondeu = false;
  const esconder = (rotuloOculto) => () => { escondeu = true; return rotuloOculto; };
  t = t.replace(RE.email, esconder("[e-mail escondido]")).replace(RE.cartao, esconder("[cartão escondido]"))
    .replace(RE.cpf, esconder("[CPF escondido]")).replace(RE.telefone, esconder("[telefone escondido]"));
  return { texto: t.replace(/\u0000(\d+)\u0000/g, (_, i) => guardados[+i]).trim(), escondeu };
}

// ------------------------------------------------------------------ leitura do print no próprio aparelho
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
function lerQr(c) {
  for (const k of [1, 0.5]) {
    let alvo = c;
    if (k !== 1) { alvo = document.createElement("canvas"); alvo.width = Math.round(c.width * k); alvo.height = Math.round(c.height * k); alvo.getContext("2d").drawImage(c, 0, 0, alvo.width, alvo.height); }
    const d = alvo.getContext("2d", { willReadFrequently: true }).getImageData(0, 0, alvo.width, alvo.height);
    const r = window.jsQR(d.data, d.width, d.height);
    if (r?.data) return r.data;
  }
  return "";
}
function clarear(c) { // print em modo escuro: inverte para a leitura de texto funcionar
  const ctx = c.getContext("2d", { willReadFrequently: true });
  const img = ctx.getImageData(0, 0, c.width, c.height);
  let soma = 0;
  for (let i = 0; i < img.data.length; i += 16) soma += img.data[i] * .3 + img.data[i + 1] * .59 + img.data[i + 2] * .11;
  if (soma / (img.data.length / 16) < 110) { for (let i = 0; i < img.data.length; i += 4) { img.data[i] = 255 - img.data[i]; img.data[i + 1] = 255 - img.data[i + 1]; img.data[i + 2] = 255 - img.data[i + 2]; } ctx.putImageData(img, 0, 0); }
  return c;
}
async function lerNoAparelho(arquivo) {
  const c = await imagemParaTela(arquivo);
  await carregarScript("/vendor/jsQR.js");
  const qr = lerQr(c).replace(/[\r\n\t]+/g, "").trim();
  let texto = "";
  try {
    await carregarScript("/vendor/tesseract/tesseract.min.js");
    const leitor = await window.Tesseract.createWorker("por", 1, { workerPath: "/vendor/tesseract/worker.min.js", corePath: "/vendor/tesseract/", langPath: "/vendor/tesseract/", gzip: true });
    try { texto = (await leitor.recognize(clarear(c))).data.text || ""; } finally { await leitor.terminate(); }
  } catch (e) { console.warn("leitura de texto indisponível", e); }
  return { texto, qr };
}

// ------------------------------------------------------------------ jornada de pagamento
function escolherPrint() {
  let entrada = document.getElementById("arquivo");
  if (!entrada) {
    entrada = Object.assign(document.createElement("input"), { type: "file", id: "arquivo", accept: "image/*", hidden: true });
    entrada.addEventListener("change", () => { const f = entrada.files[0]; entrada.value = ""; if (f) lerPrint(f); });
    document.body.appendChild(entrada);
  }
  entrada.click();
}
async function lerPrint(arquivo) {
  const botao = achar("button", "Enviar print") || achar("button", "Enviar outro print");
  if (botao) { botao.disabled = true; botao.style.opacity = ".7"; [...botao.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim()).forEach((n) => (n.textContent = "Lendo o print…")); }
  try {
    const { texto, qr } = await lerNoAparelho(arquivo);
    E.origem = "print";
    await entregarLeitura(mascarar(texto).texto, qr ? [qr] : []);
  } catch (e) { console.warn(e); ir("X0"); }
}
async function entregarLeitura(texto, codigos = []) {
  try {
    const r = await api("/ler", { texto, codigos });
    E.codigos = r.codigos; E.escrito = { valor: r.escrito.valor, vencimento: r.escrito.vencimento };
    if (!r.codigos.length) return ir("E1-erro");
    if (r.codigos.length > 1) return ir("E1-escolha");
    E.codigo = r.codigos[0];
    ir("E2");
  } catch (e) { console.warn(e); ir("X0"); }
}

PREPARA.E1 = () => {
  const alvo = $$("div").find((d) => !d.children.length && txt(d).startsWith("00020126580014"));
  // No computador, o cartão do print também aceita arrastar o arquivo
  const cartao = achar("button", "Enviar print")?.closest("div[style*='border-radius:2']");
  if (cartao) {
    cartao.addEventListener("dragover", (ev) => { ev.preventDefault(); cartao.style.outline = "3px solid rgba(30,156,191,.6)"; });
    cartao.addEventListener("dragleave", () => { cartao.style.outline = ""; });
    cartao.addEventListener("drop", (ev) => { ev.preventDefault(); cartao.style.outline = ""; const arq = [...ev.dataTransfer.files].find((x) => x.type.startsWith("image/")); if (arq) lerPrint(arq); });
  }
  const c = campo(alvo, { dica: "00020126580014br.gov.bcb.pix…", rotuloAcessivel: "Código Pix ou linha do boleto" });
  c.id = "codigo";
  c.addEventListener("keydown", (ev) => { if (ev.key === "Enter") ACOES.E1.Conferir(); });
};
ACOES.E1 = {
  "Colar o texto da mensagem": () => ir("E1-colar"),
  Conferir: () => { const v = $("#codigo").value.trim(); if (v.length < 8) return $("#codigo").focus(); E.origem = "colado"; entregarLeitura(mascarar(v).texto); },
};
PREPARA["E1-colar"] = () => {
  const alvo = $$("div").find((d) => txt(d).startsWith("ENERGIA SUL") && !d.children.length) || achar("div", "ENERGIA SUL");
  const c = campo(alvo, { tipo: "textarea", dica: "Cole aqui a mensagem que você recebeu", rotuloAcessivel: "Texto da mensagem" });
  c.id = "mensagem"; c.maxLength = 6000; c.focus();
};
ACOES["E1-colar"] = { Conferir: () => { const v = $("#mensagem").value.trim(); if (v.length < 8) return $("#mensagem").focus(); E.origem = "colado"; entregarLeitura(mascarar(v).texto); } };
ACOES["E1-erro"] = { "Colar o código": () => ir("E1") };
PREPARA["E1-escolha"] = () => {
  const botoes = $$("button").filter((b) => /R\$/.test(txt(b)));
  const base = botoes[0], pai = base.parentElement;
  botoes.forEach((b) => b.remove());
  E.codigos.forEach((c, i) => {
    const b = base.cloneNode(true), f = folhas(b);
    f[0].textContent = c.rotulo; f[1].textContent = c.valor != null ? brl(c.valor) : "Sem valor no código";
    b.dataset.toque = "escolher"; b.dataset.i = i;
    pai.appendChild(b);
  });
};
ACOES["E1-escolha"] = { escolher: (b) => { E.codigo = E.codigos[+b.dataset.i]; ir("E2"); } };

const valorMostrado = () => (E.codigo.valor != null ? E.codigo.valor : E.escrito.valor);
PREPARA.E2 = () => {
  const cartao = $("section");
  const pares = [["Tipo", E.codigo.rotulo]];
  if (valorMostrado() != null) pares.push(["Valor", brl(valorMostrado())]);
  if (E.codigo.banco) pares.push(["Banco", "Banco " + E.codigo.banco]);
  const venc = E.codigo.vencimento || E.escrito.vencimento;
  if (venc) pares.push(["Vencimento", dataBr(venc)]);
  const origem = { Tipo: "Lido do código.", Valor: E.codigo.valor != null ? "Lido do código." : "Lido do texto da mensagem. O código não traz valor.",
    Banco: "Lido do código.", Vencimento: E.codigo.vencimento ? "Lido do código." : "Lido do texto da mensagem." };
  linhasDeResumo(cartao, pares);
  [...cartao.children].forEach((d) => {
    const nome = txt(folhas(d)[0]);
    d.dataset.toque = "origem"; d.tabIndex = 0; d.setAttribute("role", "button"); d.dataset.origem = origem[nome] || "";
  });
  const aviso = achar("span", "Ocultamos seu CPF");
  if (aviso && E.origem !== "print") aviso.parentElement.hidden = true;
};
ACOES.E2 = {
  "Tudo certo": () => ir("E3"), Corrigir: () => ir("E2-corrigir"),
  origem: (d) => {
    const ja = d.nextElementSibling?.dataset.nota;
    $$("[data-nota]").forEach((n) => n.remove());
    if (ja) return;
    const n = document.createElement("div");
    n.dataset.nota = "1"; n.textContent = d.dataset.origem;
    n.setAttribute("style", "font-size:13.5px;color:#55656C;padding:0 0 12px");
    d.after(n);
  },
};
PREPARA["E2-corrigir"] = () => {
  const lido = E.codigo.valor;
  $("p").textContent = lido != null ? `Lemos ${brl(lido)} no código. Se a sua cobrança mostra outro valor, corrija aqui.`
    : "O código não traz valor. Qual valor aparece na sua cobrança?";
  const alvo = $$("section div").find((d) => d.querySelector(":scope > span[style*='width:2px']"));
  const atual = E.escrito.valor ?? lido;
  const c = campo(alvo, { valor: atual != null ? brl(atual) : "", dica: "R$ 0,00", modo: "decimal", rotuloAcessivel: "Valor" });
  c.id = "valor"; c.focus(); c.select();
};
ACOES["E2-corrigir"] = {
  Cancelar: voltar,
  "Salvar e continuar": () => {
    const bruto = $("#valor").value.replace(/[^\d,.]/g, "");
    const n = parseFloat(bruto.includes(",") ? bruto.replace(/\./g, "").replace(",", ".") : bruto);
    if (!isFinite(n) || n <= 0) return $("#valor").focus();
    E.escrito.valor = Math.round(n * 100) / 100;
    ir("E3", { substituir: true });
  },
};

const TIPOS = ["luz", "agua", "telefone", "prefeitura", "multa", "loja", "servico", "outra"];
const CANAIS = ["sms", "whatsapp", "email", "ligacao", "outro"];
PREPARA.E3 = () => {
  const grupos = $$("h1").map(grupoDe);
  pilulas(grupos[0], TIPOS, E.tipo, (v) => { E.tipo = v; $("[data-falta]")?.remove(); });
  pilulas(grupos[1], CANAIS, E.canal, (v) => { E.canal = v; });
};
let conferencia = null;
ACOES.E3 = { Conferir: (botao) => {
  if (!E.tipo) {
    if (!$("[data-falta]")) { const n = document.createElement("p"); n.dataset.falta = "1"; n.setAttribute("role", "alert"); n.textContent = "Escolha o tipo de cobrança para conferir."; n.setAttribute("style", "margin:0;font-size:14.5px;font-weight:700;color:#B54708"); botao.before(n); }
    return;
  }
  conferirAgora();
} };
async function conferirAgora() {
  ir("AN");
  conferencia = new AbortController();
  const inicio = Date.now();
  const demora = setTimeout(() => { if (tela === "AN") montarSemHistorico("AN-demora"); }, 6000);
  try {
    // Sem valor ou vencimento escritos, vale o que a pessoa confirmou na tela "Confira o que lemos"
    const escrito = { valor: E.escrito.valor ?? E.codigo.valor ?? null, vencimento: E.escrito.vencimento ?? E.codigo.vencimento ?? null };
    const r = await api("/conferir", { codigo: E.codigo.codigo, tipo_cobranca: E.tipo, canal: E.canal || "outro", escrito }, conferencia.signal);
    await new Promise((ok) => setTimeout(ok, Math.max(0, 1500 - (Date.now() - inicio))));
    E.resultado = r; E.relato = r.relato;
    ir("R", { substituir: true });
  } catch (e) {
    if (e.name !== "AbortError") { console.warn(e); ir("X0", { substituir: true }); }
  } finally { clearTimeout(demora); }
}
function montarSemHistorico(id) { const antes = tela; montar(id); tela = id; history.replaceState({ id: antes === "AN" ? "E3" : id }, "", "#" + id); }
PREPARA.AN = () => {
  // Os três passos do protótipo: feito, feito e em andamento. Avançam um a um enquanto a conferência roda.
  const passos = $$("section > div");
  const feito = passos[0].firstElementChild.outerHTML, atual = passos[2].firstElementChild.outerHTML;
  const pintar = (n) => passos.forEach((p, i) => { p.firstElementChild.outerHTML = i < n ? feito : atual; p.style.opacity = i <= n ? "1" : ".45"; });
  pintar(0);
  setTimeout(() => tela === "AN" && pintar(1), 500);
  setTimeout(() => tela === "AN" && pintar(2), 1000);
};
ACOES.AN = { Voltar: () => { conferencia?.abort(); ir("E3", { substituir: true }); } };
ACOES["AN-demora"] = { Cancelar: () => { conferencia?.abort(); ir("E3", { substituir: true }); }, Voltar: () => { conferencia?.abort(); ir("E3", { substituir: true }); } };

// ------------------------------------------------------------------ resultados
PREPARA.R = () => {
  const r = E.resultado, v = app.dataset.v;
  $("h1").textContent = r.titulo;
  $("h1").parentElement.querySelector("p").textContent = r.resumo;
  // Aviso de golpe já confirmado: só aparece quando existe caso na base
  let alerta = $$("[role='alert']").find((a) => txt(a).startsWith("Golpe parecido"));
  if (r.confirmado && !alerta) { alerta = $("[role='alert']", modelo("R1", v)).cloneNode(true); (secao("O que encontramos") || $("section")).before(alerta); }
  if (alerta) { if (r.confirmado) folhas(alerta)[1].textContent = r.confirmado; else alerta.remove(); }
  // O que encontramos
  const cartao = secao("O que encontramos");
  if (cartao) {
    if (!r.itens.length) cartao.remove();
    else {
      cartao.querySelector("p").textContent = r.intro + " Abra uma linha para ver de onde veio.";
      const mostraFonte = $$(":scope > div", cartao).some((d) => !Object.values(NOME_ESTADO).includes(txt(d.querySelector("div > span:last-child"))));
      $$(":scope > div", cartao).forEach((d) => d.remove());
      r.itens.forEach((item, i) => {
        const d = modeloDeLinha(item.estado, v).cloneNode(true);
        const [titulo, texto, etiqueta] = d.children[1].children;
        titulo.textContent = item.titulo;
        linhas(texto, v === "w" && item.linhas_w?.length ? item.linhas_w : item.linhas);
        etiqueta.textContent = mostraFonte ? item.fonte : NOME_ESTADO[item.estado];
        d.style.borderBottom = i === r.itens.length - 1 ? "0" : "";
        d.dataset.toque = item.id === "quem" && r.quem ? "quem" : "detalhes"; d.tabIndex = 0; d.setAttribute("role", "button");
        cartao.appendChild(d);
      });
    }
  }
  const passos = secao("O que fazer agora");
  if (passos) { if (r.passos.length) preencherPassos($("ol", passos), r.passos); else passos.remove(); }
};
ACOES.R = { quem: () => ir("R-quem"), detalhes: () => ir("R-det") };
PREPARA["R-det"] = () => {
  const r = E.resultado, v = app.dataset.v;
  const etiquetaDe = (estado) => { const e = modeloDeLinha(estado, "m").children[1].lastElementChild.cloneNode(true); e.textContent = NOME_ESTADO[estado]; return e; };
  const fonteDe = (item) => `Fonte: ${item.fonte_detalhe || item.fonte} · Consultado em hoje, ${r.consultado_em}`;
  const grade = $$("div").find((d) => /display:grid/.test(d.getAttribute("style") || ""));
  if (grade) { // computador: duas colunas de cartões, cada um com a etiqueta de estado ao lado do título
    $("h1").parentElement.querySelector("p").textContent = `${r.titulo}. ${r.resumo}`;
    const colunas = [...grade.children], cartoes = colunas.flatMap((c) => [...c.children]);
    const novos = r.itens.map((item) => {
      const c = cartoes[0].cloneNode(true);
      const [icone, corpo] = c.children, [cabeca, texto, fonte] = corpo.children;
      const novoIcone = modeloDeLinha(item.estado, v).children[0].cloneNode(true);
      novoIcone.style.width = icone.style.width; novoIcone.style.height = icone.style.height; novoIcone.style.borderRadius = icone.style.borderRadius;
      icone.replaceWith(novoIcone);
      cabeca.firstElementChild.textContent = item.titulo;
      cabeca.lastElementChild.replaceWith(etiquetaDe(item.estado));
      texto.textContent = item.detalhe || item.linhas.join(" "); fonte.textContent = fonteDe(item);
      return c;
    });
    cartoes.forEach((c) => c.remove());
    novos.forEach((c, n) => colunas[n % colunas.length].appendChild(c));
    return;
  }
  $("h1").textContent = r.titulo; $("h1").parentElement.querySelector("p").textContent = r.resumo;
  const cartoes = $$("section");
  const novos = r.itens.map((item) => {
    const c = cartoes[0].cloneNode(true);
    c.querySelector("span").outerHTML = modeloDeLinha(item.estado, v).children[0].outerHTML;
    const t = folhas(c);
    t[0].textContent = item.titulo; t[1].textContent = item.detalhe || item.linhas.join(" "); t[2].textContent = fonteDe(item);
    return c;
  });
  novos.forEach((c) => cartoes[0].before(c));
  cartoes.forEach((c) => c.remove());
};
PREPARA["R-quem"] = () => {
  const q = E.resultado.quem;
  const cartao = secao("No código do pagamento");
  const etiquetaDe = (estado) => { const c = $$("span", modelo("R-quem")).find((s) => txt(s) === NOME_ESTADO[estado === "nao_verificavel" ? "atencao" : estado] && !s.children.length); const n = c?.cloneNode(true); if (n) n.textContent = NOME_ESTADO[estado]; return n; };
  const dadosLinhas = [["Tipo de chave", q.tipo_chave, q.estados.quem], ["Chave", q.chave, null], ["Como o código foi criado", q.criado, q.estados.criado], ["Valor gravado", q.valor, q.estados.valor]];
  $$(":scope > div", cartao).forEach((d, i) => {
    const [rot, valor, estado] = dadosLinhas[i];
    const [nome, corpo] = d.children;
    nome.textContent = rot;
    const antigo = corpo.querySelector("span[style*='999px']");
    folhas(corpo)[0].textContent = valor;
    antigo?.remove();
    if (estado && estado !== "confere" && etiquetaDe(estado)) corpo.appendChild(etiquetaDe(estado));
  });
  secao("O que isso quer dizer").querySelector("p").textContent = q.explica;
  const fonte = achar("p", "Fonte: código Pix");
  if (fonte) fonte.textContent = `Fonte: código Pix da mensagem · Lido hoje, ${E.resultado.consultado_em}`;
};

// ------------------------------------------------------------------ compartilhar e relato
const MENSAGEM = "Conferi uma cobrança no farol antigolpe. Pode conferir comigo?";
ACOES.SH = {
  "Abrir o WhatsApp": () => { api("/evento", { evento: "compartilhou" }).catch(() => {}); window.open("https://wa.me/?text=" + encodeURIComponent(MENSAGEM), "_blank", "noopener"); },
  "Copiar a mensagem": async (b) => {
    try { await navigator.clipboard.writeText(MENSAGEM); } catch { /* sem permissão: a mensagem está na tela */ }
    [...b.childNodes].filter((n) => n.nodeType === 3 && n.textContent.trim()).forEach((n) => (n.textContent = "Mensagem copiada"));
  },
};
PREPARA.RL1 = () => {
  const rel = E.relato;
  const cartao = secao("O que vai no relato");
  const linhasDom = $$(":scope > div", cartao);
  folhas(linhasDom[0]).pop().textContent = rel.destino;
  folhas(linhasDom[1]).pop().textContent = rel.tipo;
  if (rel.dados) folhas(linhasDom[0])[0].textContent = "O que pediram";
};
ACOES.RL1 = { "Enviar relato": async (b) => {
  b.disabled = true; b.style.opacity = ".7";
  const rel = E.relato;
  try {
    await api("/relatos", { pedido: rel.dados ? "dados" : "pagar", empresa: "", indicadores: rel.indicadores || [], sinais: (rel.achados || []).slice(0, 8),
      relato: "", destino: rel.destino, tipo: rel.tipo, tipo_cobranca: rel.tipo_cobranca || "", canal: rel.canal || "" });
    ir("RL2", { substituir: true });
  } catch (e) { console.warn(e); ir("X0"); }
} };

// ------------------------------------------------------------------ jornada de dados (regras fixas, sem IA)
const ITENS = {
  sms: { rotulo: "Código que chegou por SMS", curto: "código", nome: "o código", pedem: "código de SMS",
    motivo: ["O código do SMS abre a sua conta", "Quem tem esse código consegue entrar no app do banco ou no seu WhatsApp. Ele é só seu."] },
  senha: { rotulo: "Senha", curto: "senha", nome: "a senha", pedem: "senha",
    motivo: ["Banco não pede senha", "Nenhum banco pede senha por ligação, SMS, WhatsApp ou e-mail."] },
  cartao: { rotulo: "Dados do cartão", curto: "dados do cartão", nome: "os dados do cartão", pedem: "dados do cartão",
    motivo: ["Ninguém precisa dos dados do seu cartão por telefone", "Nem banco, nem loja, nem órgão público."] },
  doc: { rotulo: "Foto de documento ou do rosto", curto: "foto de documento", nome: "a foto do documento", pedem: "foto de documento",
    motivo: ["Foto de documento abre conta no seu nome", "Com a foto do documento e do rosto, dá para abrir conta e pedir empréstimo no seu nome."] },
  app: { rotulo: "Instalar um aplicativo", curto: "instalar aplicativo", nome: "o aplicativo", pedem: "instalar aplicativo",
    motivo: ["Aplicativo instalado a pedido dá acesso ao celular", "Quem pede para instalar um aplicativo quer ver e controlar a sua tela."] },
};
const QUEM = { banco: ["Banco", "Bancos"], loja: ["Loja", "Lojas"], orgao: ["Órgão público", "Órgãos públicos"], parente: ["Parente ou amigo", "Parentes e amigos de verdade"], outro: ["Outro", "Empresas sérias"] };
const COMO = { ligacao: "Ligação", sms: "SMS", whatsapp: "WhatsApp", email: "E-mail", site: "Site" };
const juntar = (lista, fim = " e ") => (lista.length <= 1 ? lista.join("") : lista.slice(0, -1).join(", ") + fim + lista[lista.length - 1]);
const maiuscula = (t) => t.charAt(0).toUpperCase() + t.slice(1);

PREPARA.D1 = () => {
  const botoes = $$("button").filter((b) => Object.values(ITENS).some((i) => i.rotulo === txt(b)));
  const on = botoes[0].firstElementChild.outerHTML, off = botoes[2].firstElementChild.outerHTML;
  const chaves = Object.keys(ITENS);
  const pintar = () => botoes.forEach((b, i) => { const m = E.dados.pediram.includes(chaves[i]); b.firstElementChild.outerHTML = m ? on : off; b.setAttribute("role", "checkbox"); b.setAttribute("aria-checked", m); b.dataset.toque = "marcar"; b.dataset.i = i; });
  ACOES.D1 = { marcar: (b) => { const k = chaves[+b.dataset.i]; E.dados.pediram = E.dados.pediram.includes(k) ? E.dados.pediram.filter((x) => x !== k) : [...E.dados.pediram, k]; pintar(); },
    Continuar: () => E.dados.pediram.length && ir("D2") };
  pintar();
};
const passoDeDados = (id, chaves, campoEstado, proxima) => {
  PREPARA[id] = () => pilulas(grupoDe($("h1")), chaves, E.dados[campoEstado], (v) => { E.dados[campoEstado] = v; });
  ACOES[id] = { Continuar: () => E.dados[campoEstado] && proxima() };
};
passoDeDados("D2", Object.keys(QUEM), "quem", () => ir("D3"));
passoDeDados("D3", Object.keys(COMO), "como", () => ir("D4"));
passoDeDados("D4", ["sim", "nao", "nao_sei"], "enviou", () => {
  const d = E.dados;
  E.relato = { dados: true, destino: maiuscula(juntar(d.pediram.map((k) => ITENS[k].curto))), tipo: `${COMO[d.como]} · disse ser ${QUEM[d.quem][0].toLowerCase()}`, indicadores: [], achados: [] };
  ir("R-D");
});

PREPARA["R-D"] = () => {
  const d = E.dados, itens = d.pediram.map((k) => ITENS[k]);
  const enviou = d.enviou !== "nao"; // "Não sei" é tratado como "Sim": é mais seguro mandar os passos de reação
  const h1 = $("h1"), p = h1.parentElement.querySelector("p");
  if (enviou) {
    h1.textContent = "Aja agora para proteger sua conta";
    p.textContent = (d.enviou === "sim" ? `Você contou que enviou ${juntar(itens.map((i) => i.nome))}.` : "Você não tem certeza se enviou. Vale agir como se tivesse enviado.") + " Quanto antes, menor o prejuízo.";
  } else {
    const semApp = itens.filter((i) => i !== ITENS.app);
    h1.textContent = itens.length >= 3 ? "Não envie nada disso" : itens.length === 1 && itens[0] === ITENS.app ? "Não instale o aplicativo"
      : semApp.length === itens.length ? "Não envie " + juntar(itens.map((i) => i.nome), " nem ") : "Não envie nem instale nada";
    p.textContent = `Você ainda não enviou. Ótimo. ${QUEM[d.quem][1]} não pedem ${juntar(itens.map((i) => i.pedem), " nem ")}.`;
  }
  const alerta = $("[role='alert']");
  if (alerta && d.como !== "ligacao") alerta.remove();
  const contou = secao("O que você contou");
  linhasDeResumo(contou, [["Pediram", maiuscula(juntar(itens.map((i) => i.curto)))], ["Quem disse que pediu", QUEM[d.quem][0]], ["Como pediram", COMO[d.como]], ["Já enviou?", { sim: "Sim", nao: "Não", nao_sei: "Não sei" }[d.enviou]]]);
  const porque = secao("Por que isso é sinal de golpe");
  const motivos = itens.map((i) => i.motivo);
  if (d.como === "ligacao" && motivos.length < 3) motivos.push(["Pressa é parte do golpe", "Ligações que pedem para agir rápido querem que você não tenha tempo de conferir."]);
  const base = $(":scope > div", porque);
  $$(":scope > div", porque).forEach((x) => x.remove());
  motivos.forEach(([titulo, texto], i) => { const x = base.cloneNode(true), f = folhas(x); f[0].textContent = titulo; f[1].textContent = texto; x.style.borderBottom = i === motivos.length - 1 ? "0" : ""; porque.appendChild(x); });
};
ACOES["R-D"] = { "Ver os passos, na ordem": () => ir("O-dados") };
PREPARA["O-dados"] = () => {
  const d = E.dados, tem = (k) => d.pediram.includes(k);
  const itens = d.pediram.map((k) => ITENS[k]);
  $("h1").parentElement.querySelector("p").textContent = (d.enviou === "sim" ? `Você contou que enviou ${juntar(itens.map((i) => i.nome))}.` : "Você não tem certeza se enviou.") + " Quanto antes, menor o prejuízo.";
  if (d.como !== "ligacao") $("[role='alert']")?.remove();
  const passos = [];
  if (tem("senha")) passos.push(["Troque a senha", true, "Pelo app oficial do banco. Se não conseguir entrar, ligue para o número atrás do cartão e peça o bloqueio da conta."]);
  if (tem("sms")) passos.push(["Avise o banco sobre o código", true, "O código pode ter liberado um acesso novo à sua conta. Peça para cancelar acessos que você não reconhece."]);
  if (tem("cartao")) passos.push(["Bloqueie o cartão", true, "Pelo app do banco ou pelo número atrás do cartão. Peça um cartão novo e conteste compras que você não fez."]);
  if (tem("app")) passos.push(["Desinstale o aplicativo", true, "Depois desligue a internet do celular e avise o banco por outro aparelho."]);
  if (tem("doc")) passos.push(["Avise o banco sobre o documento", false, "Peça atenção redobrada a contas e empréstimos abertos no seu nome."]);
  if (tem("sms")) passos.push(["Recupere seu WhatsApp", false, "Entre no app com seu número para desconectar o golpista e ative a senha em duas etapas."]);
  passos.push(["Registre um boletim de ocorrência", false, "Pela delegacia online do seu estado. Guarde prints da conversa e o número que ligou."]);
  const lista = $("ol"), lis = $$("li", lista);
  const urgente = lis.find((li) => /Faça agora/.test(txt(li))), comum = lis.find((li) => !/Faça agora/.test(txt(li)));
  lista.innerHTML = "";
  passos.forEach(([titulo, agora, texto], i) => {
    const li = (agora ? urgente : comum).cloneNode(true), f = folhas(li);
    f[0].textContent = i + 1; f[1].textContent = titulo; f[f.length - 1].textContent = texto;
    if (i === passos.length - 1) li.style.borderBottom = "0";
    lista.appendChild(li);
  });
};

// ------------------------------------------------------------------ apoio: o que fazer, perguntas frequentes
const JA_ACONTECEU = {
  pix: [["Ligue para seu banco agora e peça a devolução (MED).", "Quanto antes, maior a chance de recuperar."], ["Faça um boletim de ocorrência.", "Pela delegacia online do seu estado."], ["Guarde prints e comprovantes.", "Eles ajudam o banco e a polícia."]],
  boleto: [["Avise seu banco agora e peça a contestação.", "O boleto não tem o mesmo caminho de devolução do Pix."], ["Faça um boletim de ocorrência.", "Pela delegacia online do seu estado."], ["Guarde o boleto e o comprovante.", "Eles ajudam o banco e a polícia."]],
  dados: [["Troque suas senhas agora.", "Comece pelo banco e pelo e-mail."], ["Avise seu banco.", "Peça para cancelar acessos que você não reconhece."], ["Faça um boletim de ocorrência.", "Pela delegacia online do seu estado."]],
};
let abaO1 = "pix";
PREPARA.O1 = () => {
  const grupo = grupoDe($("h1"));
  const pintarPassos = () => preencherPassos($("ol"), JA_ACONTECEU[abaO1].map(([titulo, detalhe]) => ({ titulo, detalhe })));
  pilulas(grupo, ["pix", "boleto", "dados"], abaO1, (v) => { abaO1 = v; pintarPassos(); });
  pintarPassos();
};
async function carregarFaq() {
  if (!E.faq) { try { E.faq = (await api("/ajuda")).perguntas; } catch { E.faq = []; } }
  return E.faq;
}
PREPARA.F1 = () => {
  const cartao = $("section"), botoes = $$("button", cartao);
  const pintar = (lista) => {
    if (!lista.length) return;
    const base = botoes[0];
    $$("button", cartao).forEach((b) => b.remove());
    lista.forEach((q, i) => { const b = base.cloneNode(true); folhas(b)[0].textContent = q.pergunta; b.dataset.toque = "pergunta"; b.dataset.i = i; b.style.borderBottom = i === lista.length - 1 ? "0" : ""; cartao.appendChild(b); });
  };
  botoes.forEach((b, i) => { b.dataset.toque = "pergunta"; b.dataset.i = i; });
  carregarFaq().then((lista) => tela === "F1" && pintar(lista));
};
ACOES.F1 = { pergunta: async (b) => { const lista = await carregarFaq(); E.pergunta = lista[+b.dataset.i]; if (E.pergunta) ir("F2"); } };
PREPARA.F2 = () => {
  const q = E.pergunta;
  $("h1").textContent = q.pergunta;
  const cartao = $("section"), ps = $$("p", cartao), partes = q.resposta.split(/\n\n+/);
  ps[0].textContent = partes[0];
  if (partes[1]) ps[1].textContent = partes.slice(1).join(" "); else { ps[1].previousElementSibling?.remove(); ps[1].remove(); }
  folhas(cartao).pop().textContent = "Fonte: " + q.fonte + (q.revisado ? ` · Revisado em ${q.revisado}` : "");
};

// ------------------------------------------------------------------ assistente (texto e voz)
const campoDaPergunta = () => $$("div").find((d) => !d.children.length && txt(d) === "Digite sua pergunta");
const AVISO_FORA = "Não sei responder isso com segurança. Fale com seu banco ou com o Procon.";
PREPARA.A1 = () => {
  // A versão de computador do protótipo não traz "Ouvir resposta" nem o botão de voz: os dois vêm do modelo de celular
  const celular = modelo("A1", "m");
  const bolhaDe = (cor) => $$("div").find((d) => new RegExp("background:" + cor, "i").test(d.getAttribute("style") || "") && /max-width/.test(d.getAttribute("style")))?.parentElement;
  const botaoOuvir = achar("button", "Ouvir resposta") || achar("button", "Ouvir resposta", celular);
  const primeiraSugestao = $$("span").find((x) => !x.children.length && txt(x) === "Como pedir a devolução de um Pix?");
  const partes = { eu: bolhaDe("#0F3D4C"), ele: bolhaDe("#FFFFFF"), sugestoes: primeiraSugestao.parentElement };
  const sugestaoBase = primeiraSugestao.cloneNode(true), ouvirBase = botaoOuvir.cloneNode(true);
  const linhaOuvir = botaoOuvir.parentElement.cloneNode(false), linhaSugestoes = partes.sugestoes.cloneNode(false);
  const ancora = partes.sugestoes.nextElementSibling;
  if (app.contains(botaoOuvir)) botaoOuvir.parentElement.remove();
  [partes.eu, partes.ele, partes.sugestoes].forEach((x) => x.remove());
  partes.acoes = linhaOuvir;
  const enviar = $("[aria-label='Enviar']");
  if (!$("[aria-label='Perguntar por voz']")) {
    const mic = $("[aria-label='Perguntar por voz']", celular).cloneNode(true);
    mic.style.width = enviar.style.width; mic.style.height = enviar.style.height;
    enviar.before(mic);
  }
  const sugestoes = (lista) => { const linha = linhaSugestoes.cloneNode(false); lista.forEach((q) => { const x = sugestaoBase.cloneNode(true); x.textContent = q; x.dataset.toque = "sugestao"; x.tabIndex = 0; x.setAttribute("role", "button"); linha.appendChild(x); }); return linha; };
  E.conversa.forEach((m, i) => {
    const bolha = (m.de === "eu" ? partes.eu : partes.ele).cloneNode(true);
    bolha.firstElementChild.innerHTML = esc(m.texto).replace(/\n\n+/g, "<br><br>").replace(/\n/g, "<br>");
    ancora.before(bolha);
    if (m.de === "ele" && !m.fora) { const linha = partes.acoes.cloneNode(false); const b = ouvirBase.cloneNode(true); b.dataset.toque = "ouvir"; b.dataset.i = i; linha.appendChild(b); ancora.before(linha); }
  });
  const ultima = E.conversa[E.conversa.length - 1];
  if (E.digitando) { const b = partes.ele.cloneNode(true); b.firstElementChild.textContent = "Escrevendo…"; b.firstElementChild.style.color = "#55656C"; ancora.before(b); }
  else ancora.before(sugestoes(ultima?.sugestoes?.length ? ultima.sugestoes : ["Como pedir a devolução de um Pix?", "Paguei um boleto falso. E agora?"]));
  const c = campo(campoDaPergunta(), { dica: "Digite sua pergunta", rotuloAcessivel: "Sua pergunta" });
  c.id = "pergunta"; c.maxLength = 300; c.enterKeyHint = "send";
  c.addEventListener("keydown", (ev) => { if (ev.key === "Enter") perguntar(c.value); });
  if (E.conversa.length) window.scrollTo(0, document.body.scrollHeight);
};
PREPARA["A1-voz-erro"] = () => {
  const c = campo(campoDaPergunta(), { dica: "Digite sua pergunta", rotuloAcessivel: "Sua pergunta" });
  c.id = "pergunta"; c.maxLength = 300;
  c.addEventListener("keydown", (ev) => { if (ev.key === "Enter") perguntar(c.value); });
};
async function perguntar(texto, resposta = null) {
  texto = mascarar(texto).texto.trim();
  if (!texto || E.digitando) return;
  const historico = E.conversa.slice(-6).map((m) => ({ de: m.de === "eu" ? "voce" : "assistente", texto: m.texto }));
  E.conversa.push({ de: "eu", texto });
  E.digitando = !resposta;
  if (tela !== "A1") ir("A1", { substituir: true }); else montar("A1");
  try {
    const r = resposta || await api("/assistente", { pergunta: texto, historico });
    E.conversa.push({ de: "ele", texto: r.resposta, sugestoes: r.sugestoes, fora: !r.fonte && !r.conversa });
  } catch (e) { E.digitando = false; E.conversa.pop(); return ir("A1-off", { substituir: true }); }
  E.digitando = false;
  if (tela === "A1") montar("A1");
}
let audioTocando = null;
async function ouvir(botao) {
  const m = E.conversa[+botao.dataset.i];
  if (audioTocando) { audioTocando.pause(); audioTocando = null; return; }
  botao.style.opacity = ".6";
  try {
    const resp = await fetch("/api/falar", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texto: m.texto }) });
    if (!resp.ok) throw new Error("fala");
    audioTocando = new Audio(URL.createObjectURL(await resp.blob()));
    audioTocando.onended = () => { audioTocando = null; };
    await audioTocando.play();
  } catch { // sem o serviço de voz, usa a voz do próprio aparelho
    if ("speechSynthesis" in window) { const u = new SpeechSynthesisUtterance(m.texto); u.lang = "pt-BR"; speechSynthesis.cancel(); speechSynthesis.speak(u); }
  } finally { botao.style.opacity = "1"; }
}
const acoesDoChat = { Enviar: () => perguntar($("#pergunta").value), "Perguntar por voz": () => ir("A1-voz"), sugestao: (s) => perguntar(txt(s)), ouvir };
ACOES.A1 = acoesDoChat; ACOES["A1-fora"] = acoesDoChat;
ACOES["A1-voz-erro"] = { ...acoesDoChat, "Gravar de novo": () => ir("A1-voz", { substituir: true }) };

// Voz: grava até 30 segundos, envia e a resposta volta como texto. O áudio não é guardado.
let voz = null;
function pararVoz() {
  if (!voz) return;
  clearTimeout(voz.limite); cancelAnimationFrame(voz.quadro);
  try { voz.gravador.state !== "inactive" && voz.gravador.stop(); } catch { /* já parou */ }
  voz.fluxo.getTracks().forEach((t) => t.stop()); voz.contexto?.close().catch(() => {});
  voz = null;
}
PREPARA["A1-voz"] = async () => {
  const circulo = $$("div").find((d) => /width:1\d\dpx;height:1\d\dpx/.test(d.getAttribute("style") || "") && /50%/.test(d.getAttribute("style")));
  circulo.dataset.toque = "enviar-voz"; circulo.tabIndex = 0; circulo.setAttribute("role", "button"); circulo.setAttribute("aria-label", "Enviar a gravação"); circulo.style.cursor = "pointer";
  const barras = $$("span").filter((x) => /width:[45]px/.test(x.getAttribute("style") || "") && /#1E9CBF/i.test(x.getAttribute("style")));
  try {
    const fluxo = await navigator.mediaDevices.getUserMedia({ audio: true });
    if (tela !== "A1-voz") return fluxo.getTracks().forEach((t) => t.stop());
    const tipo = ["audio/webm;codecs=opus", "audio/mp4", "audio/ogg;codecs=opus"].find((t) => window.MediaRecorder?.isTypeSupported(t)) || "";
    const gravador = new MediaRecorder(fluxo, tipo ? { mimeType: tipo } : undefined);
    const pedacos = [];
    gravador.ondataavailable = (ev) => ev.data.size && pedacos.push(ev.data);
    voz = { fluxo, gravador, pedacos, enviar: false };
    gravador.onstop = () => { const v = { pedacos, tipo: gravador.mimeType, enviar: vozEnviar }; vozEnviar = false; if (v.enviar) enviarVoz(new Blob(pedacos, { type: v.tipo })); };
    gravador.start();
    voz.limite = setTimeout(() => ACOES["A1-voz"]["enviar-voz"](), 30000);
    try { // as barras acompanham o volume da voz
      const contexto = new (window.AudioContext || window.webkitAudioContext)(), analisador = contexto.createAnalyser();
      analisador.fftSize = 64; contexto.createMediaStreamSource(fluxo).connect(analisador);
      const dadosVolume = new Uint8Array(analisador.frequencyBinCount);
      voz.contexto = contexto;
      const desenhar = () => { if (!voz) return; analisador.getByteFrequencyData(dadosVolume); barras.forEach((b, i) => { b.style.height = Math.max(8, Math.round(dadosVolume[(i * 2) % dadosVolume.length] / 255 * 56)) + "px"; }); voz.quadro = requestAnimationFrame(desenhar); };
      desenhar();
    } catch { /* sem animação: as barras ficam como no desenho */ }
  } catch (e) { console.warn(e); ir("A1-voz-erro", { substituir: true }); }
};
let vozEnviar = false;
ACOES["A1-voz"] = {
  Cancelar: () => { pararVoz(); ir("A1", { substituir: true }); }, Voltar: () => { pararVoz(); ir("A1", { substituir: true }); },
  "enviar-voz": () => { if (!voz) return; vozEnviar = true; const titulo = achar("span", "Ouvindo") || achar("div", "Ouvindo"); if (titulo && !titulo.children.length) titulo.textContent = "Enviando…"; pararVoz(); },
};
async function enviarVoz(blob) {
  if (blob.size < 1500) return ir("A1-voz-erro", { substituir: true });
  const corpo = new FormData();
  corpo.append("audio", blob, "pergunta");
  corpo.append("historico", JSON.stringify(E.conversa.slice(-6).map((m) => ({ de: m.de === "eu" ? "voce" : "assistente", texto: m.texto }))));
  try {
    const r = await api("/assistente-voz", corpo);
    if (!r.pergunta) return ir("A1-voz-erro", { substituir: true });
    await perguntar(r.pergunta, r);
  } catch (e) { console.warn(e); ir(e.message === "rede" ? "A1-off" : "A1-voz-erro", { substituir: true }); }
}

// ------------------------------------------------------------------ início
const inicial = new URLSearchParams(location.search).get("tela");
if (inicial && TELAS[inicial]) { app.dataset.v = TELAS[inicial][versao()] ? versao() : "m"; app.dataset.tela = inicial; app.innerHTML = TELAS[inicial][app.dataset.v]; } // só para comparar com o protótipo
else { history.replaceState({ id: "H0" }, "", "#H0"); montar("H0"); }
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("/sw.js").catch(() => {});
