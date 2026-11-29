/* farol antigolpe: comportamento das telas.
   O visual vem pronto do protótipo (telas.js, gerado por tools/gerar_telas.py): cada tela tem a versão
   de celular ("m") e a de computador ("w"). Este arquivo escolhe a versão pela largura, preenche os
   dados e liga os botões. Os elementos são achados pelo texto e pela estrutura do próprio protótipo.
   Depois de montada a tela, os textos do protótipo são trocados pelos textos finais (TEXTOS). */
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
const nosDeTexto = (r = app) => { const w = document.createTreeWalker(r, NodeFilter.SHOW_TEXT), nos = []; while (w.nextNode()) nos.push(w.currentNode); return nos; };

// ------------------------------------------------------------------ textos finais
// Chave: o texto do protótipo. Valor: o texto que vai para a tela. O verbo do produto é "verificar", e os textos
// não usam verbos que dependem de um sentido ou de um aparelho (ver, clicar, tocar, digitar, ligar).
const TEXTOS = {
  // topo, menu e rodapé
  "Perguntas frequentes": "FAQ", "Conferir uma cobrança": "Verificar uma cobrança",
  // início
  "O que a mensagem pede?": "Recebeu um boleto, código ou Pix suspeito?",
  "Escolha o que aconteceu para conferir agora.": "Cole o código ou envie o print e descubra se há sinais de golpe antes de pagar.",
  "Pagar alguma coisa": "Verificar cobrança", "Pix ou boleto": "Boleto ou código Pix",
  "Já aconteceu? Saiba o que fazer!": "Já pagou ou caiu num golpe? Saiba o que fazer",
  // enviar a cobrança
  "Mostre o pagamento que pediram": "O que você quer verificar?",
  "Envie o print da mensagem ou cole o código Pix ou do boleto.": "Envie o print da cobrança ou cole o código Pix ou do boleto.",
  "Enviar print": "Escolher arquivo", "Arraste o print aqui ou escolha um arquivo": "Envie um print ou arquivo da cobrança.",
  "Sua imagem não sai do celular.": "Seu arquivo não sai do aparelho. Formatos aceitos: JPEG, PNG ou PDF (até 5 MB).",
  "Sua imagem não sai do seu computador.": "Seu arquivo não sai do aparelho. Formatos aceitos: JPEG, PNG ou PDF (até 5 MB).",
  "Ou cole o código Pix ou boleto": "Cole o código Pix ou código do boleto", "Cole o código Pix ou do boleto": "Cole o código Pix ou código do boleto",
  Conferir: "Verificar",
  "Não achamos nenhum código na imagem ou documento.": "Não encontramos nenhum código de cobrança",
  "Ainda não conferimos nada. Pode ser que o print esteja cortado ou sem o código de pagamento.": "Nenhuma cobrança foi analisada ainda. Verifique se a imagem está nítida, sem cortes e mostra a linha digitável, o código de barras ou o código Pix.",
  "Pode ser que o print esteja cortado ou sem o código de pagamento.": "Nenhuma cobrança foi analisada ainda. Verifique se a imagem está nítida, sem cortes e mostra a linha digitável, o código de barras ou o código Pix.",
  "Colar o código": "Tentar de novo",
  "Encontramos mais de um código": "Encontramos mais de um código de pagamento",
  "Qual você quer conferir?": "Escolha qual cobrança deseja verificar primeiro. Você pode verificar a outra depois, se precisar.",
  // tipo de cobrança e canal
  "Que tipo de cobrança é?": "Do que se trata essa cobrança?",
  "Isso deixa a gente comparar com o que está escrito no código.": "Comparamos a sua escolha com o tipo de documento ou serviço identificado no código.",
  Multa: "Multa de trânsito", "Compra em loja": "Compra online ou em loja", "Serviço de alguém": "Serviço avulso ou profissional", "Outra cobrança": "Outra",
  "Como o pedido chegou?": "Por onde você recebeu essa cobrança?",
  // espera
  "Conferindo…": "Verificando…", "Ainda conferindo": "Ainda verificando…",
  // resultado
  "Não verificado": "Não foi possível verificar", "Dúvidas sobre devolução": "Tem mais dúvidas? Acesse nossa FAQ",
  "Ver todos os detalhes": "Verificar todos os detalhes",
  "Como lemos o código e o que cada conferência significa": "Como lemos o código e o que cada verificação significa",
  "Como lemos a chave Pix e o que cada conferência significa": "Como lemos a chave Pix e o que cada verificação significa",
  "Enviar para alguém de confiança": "Compartilhar", "Conferir outra coisa": "Verificar outra cobrança",
  // como funciona
  "Você manda o print ou cola o código": "Você envia o arquivo ou cola o código",
  "A imagem não sai do seu celular. A leitura acontece aqui dentro do navegador.": "O arquivo não sai do seu aparelho. A leitura acontece aqui dentro do navegador.",
  "A imagem não sai do seu computador. A leitura acontece aqui dentro do navegador.": "O arquivo não sai do seu aparelho. A leitura acontece aqui dentro do navegador.",
  "Tipo de cobrança, valor, vencimento e quem recebe o dinheiro.": "Tipo de cobrança, valor, vencimento e, no Pix, o tipo da chave.",
  "Comparamos com o que você contou": "Comparamos com o que você informou",
  "Consultamos a Receita e nossa base": "Consultamos a base do farol",
  "Idade e atividade do CNPJ, e casos que nossa equipe já confirmou.": "Destinos de pagamento em que já identificamos sinais de golpe.",
  "Mostramos o que achamos e o que fazer": "Informamos o que encontramos e o que fazer",
  // privacidade e erro
  "A imagem fica no seu celular. Só analisamos o texto, sem seus dados pessoais.": "O arquivo fica no seu aparelho. Só analisamos o texto, sem seus dados pessoais.",
  "A imagem fica no seu computador. Só analisamos o texto, sem seus dados pessoais.": "O arquivo fica no seu aparelho. Só analisamos o texto, sem seus dados pessoais.",
  "A leitura do print acontece dentro do navegador.": "A leitura do arquivo acontece dentro do navegador.",
  "O relato envia só o destino do pagamento.": "Guardamos só o destino de pagamentos com sinais de golpe.",
  "Nada foi conferido. Nenhuma informação sua foi guardada.": "Nada foi verificado. Nenhuma informação sua foi guardada.",
};
// Partes do protótipo que saíram do produto: jornada de dados, assistente, relato e telas que foram unidas a outras
const SAIRAM = ["Passar dados ou um código", "Pergunte ao assistente", "Perguntar ao assistente", "Colar o texto da mensagem", "Enviar outro print",
  "Denunciar este caso", "Ajudar a proteger outras pessoas", "Achou suspeito mesmo assim? Envie para análise", "Quem recebe, em detalhe", "Só mais um instante."];
function aplicarTextos() {
  nosDeTexto().forEach((no) => {
    const t = no.nodeValue.replace(/\s+/g, " ").trim();
    if (SAIRAM.includes(t)) { const el = no.parentElement; if (app.contains(el)) (el.closest("button, a") || el).remove(); }
    else if (Object.hasOwn(TEXTOS, t)) no.nodeValue = TEXTOS[t];
  });
  $$("[aria-label='Ajuda']").forEach((b) => b.setAttribute("aria-label", "FAQ"));
}

// ------------------------------------------------------------------ estado
const novoEstado = () => ({ codigos: [], codigo: null, escrito: { valor: null, vencimento: null }, tipo: "", canal: "", resultado: null, faq: null, pergunta: null });
let E = novoEstado();
let tela = "H0";

// ------------------------------------------------------------------ navegação
function ir(id, opcoes = {}) {
  if (opcoes.substituir) history.replaceState({ id }, "", "#" + id); else history.pushState({ id }, "", "#" + id);
  montar(id);
}
const voltar = () => (history.state && history.length > 1 ? history.back() : ir("H0", { substituir: true }));
const PRECISA = { E3: () => E.codigo, "E1-escolha": () => E.codigos.length > 1, R: () => E.resultado, "R-det": () => E.resultado, F2: () => E.pergunta };
function montar(id) {
  if (!MODELO_DE[id] && !TELAS[id]) id = "H0";
  if (PRECISA[id] && !PRECISA[id]()) { id = "H0"; history.replaceState({ id }, "", "#H0"); }
  tela = id;
  const origem = MODELO_DE[id] ? MODELO_DE[id]() : id;
  const v = TELAS[origem][versao()] ? versao() : "m";
  app.dataset.v = v; app.dataset.tela = id;
  app.innerHTML = TELAS[origem][v];
  PREPARA[id]?.();
  ligarCabecalho();
  aplicarTextos();
  $$("a[href='#']").forEach((a) => a.setAttribute("href", "#" + id));
  window.scrollTo(0, 0);
  // leitor de tela: o foco vai para o título da tela nova
  const titulo = $("h1");
  if (titulo) { titulo.tabIndex = -1; titulo.style.outline = "none"; titulo.focus({ preventScroll: true }); }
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
window.addEventListener("popstate", (ev) => montar(ev.state?.id || "H0"));
larga.addEventListener("change", () => montar(tela));

// Qual modelo do protótipo cada tela usa quando depende do resultado
const MODELO_DE = {
  R: () => ({ sinais: E.resultado.formato === "pix" ? "R1-pix" : "R1", sem_sinais: "R2", nao_verificado: "R3" }[E.resultado.estado]),
};

// ------------------------------------------------------------------ ações (pelo rótulo do botão, já com o texto final)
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

const MENSAGEM = "Verifiquei uma cobrança no farol antigolpe. Pode verificar comigo?";
/** Abre o compartilhamento do aparelho. A mensagem é fixa: não leva resultado, valor, chave nem link. */
async function compartilhar() {
  api("/evento", { evento: "compartilhou" }).catch(() => {});
  if (navigator.share) { try { await navigator.share({ text: MENSAGEM }); return; } catch (e) { if (e.name === "AbortError") return; } }
  window.open("https://wa.me/?text=" + encodeURIComponent(MENSAGEM), "_blank", "noopener");
}
const recomecar = () => { E = novoEstado(); ir("H0"); };
const verificar = () => { E = novoEstado(); ir("E1"); };
const ACOES = { "*": {
  "farol antigolpe": recomecar, Voltar: voltar, Menu: () => ir("MENU"), Fechar: voltar, FAQ: () => ir("F1"),
  "Sua privacidade": () => ir("PV"), "Como funciona": () => ir("CF"),
  "Verificar uma cobrança": verificar, "Verificar cobrança": verificar, "Verificar outra cobrança": verificar,
  "Já pagou ou caiu num golpe? Saiba o que fazer": () => ir("F1"), "Tem mais dúvidas? Acesse nossa FAQ": () => ir("F1"),
  "Voltar ao início": recomecar, "Voltar ao resultado": voltar, "Voltar às perguntas": () => ir("F1"),
  "Verificar todos os detalhes": () => ir("R-det"), Compartilhar: compartilhar, arquivo: () => escolherArquivo(),
} };
const PREPARA = {};

// ------------------------------------------------------------------ peças reaproveitadas do protótipo
/** Troca um campo desenhado (div com texto de exemplo) por um campo de verdade, com o mesmo estilo. */
function campo(el, { tipo = "input", valor = "", dica = "", modo = "text", rotuloAcessivel = "" } = {}) {
  const c = document.createElement(tipo);
  c.setAttribute("style", el.getAttribute("style") + ";outline:none;width:100%;font-family:inherit;display:block");
  if (!/border:/.test(c.getAttribute("style"))) c.style.border = "0";
  c.value = valor; c.placeholder = dica; c.setAttribute("aria-label", rotuloAcessivel || dica);
  if (tipo === "input") { c.type = "text"; c.inputMode = modo; c.autocomplete = "off"; }
  el.replaceWith(c);
  return c;
}
/** Aviso escrito ao lado do botão, anunciado pelo leitor de tela. */
function avisar(antesDe, texto) {
  $("[data-aviso]")?.remove();
  const n = document.createElement("p");
  n.dataset.aviso = "1"; n.setAttribute("role", "alert"); n.textContent = texto;
  n.setAttribute("style", "margin:0;font-size:14.5px;font-weight:700;color:#B54708");
  antesDe.before(n);
}
/** Acha o grupo de pílulas ligado a um título: dentro do mesmo bloco (celular) ou logo depois dele (computador). */
function grupoDe(h1) {
  const ehGrupo = (d) => d && d.tagName === "DIV" && [...d.children].filter((c) => c.tagName === "SPAN" && /999px/.test(c.getAttribute("style") || "")).length >= 2;
  return [...h1.parentElement.children].find(ehGrupo) || [h1.parentElement.nextElementSibling].find(ehGrupo);
}
/** Grupo de opções em pílula: usa a opção marcada e a desmarcada do protótipo como estilos. */
function pilulas(grupo, valores, atual, aoEscolher) {
  const itens = [...grupo.children].filter((e) => e.tagName === "SPAN");
  const vezes = {};
  itens.forEach((e) => { const st = e.getAttribute("style"); vezes[st] = (vezes[st] || 0) + 1; });
  const marcada = itens.find((e) => vezes[e.getAttribute("style")] === 1) || itens[0]; // a opção marcada é a de estilo diferente
  const livre = itens.find((e) => e !== marcada);
  const estilos = { on: marcada.getAttribute("style"), off: livre.getAttribute("style") };
  const pintar = () => itens.forEach((e, i) => {
    const on = atual === valores[i];
    e.setAttribute("style", on ? estilos.on : estilos.off);
    e.setAttribute("role", "radio"); e.setAttribute("aria-checked", on); e.tabIndex = 0;
    e.dataset.toque = "pilula"; e.dataset.i = i;
  });
  grupo.setAttribute("role", "radiogroup");
  grupo.addEventListener("click", (ev) => {
    const alvo = ev.target.closest("[data-toque='pilula']");
    if (!alvo) return;
    atual = valores[+alvo.dataset.i];
    aoEscolher(atual); pintar();
  });
  pintar();
}
/** Linha de verificação (ícone + título + texto + etiqueta), copiada do protótipo no estado certo. */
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
/** PDF: a primeira página é desenhada e o texto dela é lido aqui mesmo, com o pdf.js. O arquivo não sai do aparelho. */
async function pdfParaTela(arquivo) {
  const pdfjs = await import("/vendor/pdfjs/pdf.min.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = "/vendor/pdfjs/pdf.worker.min.mjs";
  const doc = await pdfjs.getDocument({ data: await arquivo.arrayBuffer() }).promise;
  try {
    const pagina = await doc.getPage(1);
    const base = pagina.getViewport({ scale: 1 });
    const viewport = pagina.getViewport({ scale: Math.min(3, 2000 / Math.max(base.width, base.height)) });
    const c = document.createElement("canvas");
    c.width = Math.round(viewport.width); c.height = Math.round(viewport.height);
    const ctx = c.getContext("2d", { willReadFrequently: true });
    ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, c.width, c.height);
    await pagina.render({ canvasContext: ctx, viewport }).promise;
    const texto = (await pagina.getTextContent()).items.map((i) => i.str + (i.hasEOL ? "\n" : " ")).join("");
    return { c, texto };
  } finally { doc.destroy(); }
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
  let c, texto = "";
  if (arquivo.type === "application/pdf") ({ c, texto } = await pdfParaTela(arquivo));
  else c = await imagemParaTela(arquivo);
  await carregarScript("/vendor/jsQR.js");
  const qr = lerQr(c).replace(/[\r\n\t]+/g, "").trim();
  if (texto.replace(/\s/g, "").length < 40) { // imagem, ou PDF que é só a foto de um boleto: leitura de texto na imagem
    try {
      await carregarScript("/vendor/tesseract/tesseract.min.js");
      const leitor = await window.Tesseract.createWorker("por", 1, { workerPath: "/vendor/tesseract/worker.min.js", corePath: "/vendor/tesseract/", langPath: "/vendor/tesseract/", gzip: true });
      try { texto = (await leitor.recognize(clarear(c))).data.text || ""; } finally { await leitor.terminate(); }
    } catch (e) { console.warn("leitura de texto indisponível", e); }
  }
  return { texto, qr };
}

// ------------------------------------------------------------------ enviar a cobrança
function escolherArquivo() {
  let entrada = document.getElementById("arquivo");
  if (!entrada) {
    entrada = Object.assign(document.createElement("input"), { type: "file", id: "arquivo", accept: FORMATOS.join(","), hidden: true });
    entrada.addEventListener("change", () => { const f = entrada.files[0]; entrada.value = ""; if (f) lerArquivo(f); });
    document.body.appendChild(entrada);
  }
  entrada.click();
}
async function lerArquivo(arquivo) {
  const botao = $("[data-toque='arquivo']");
  if (!FORMATOS.includes(arquivo.type) && !arquivo.type.startsWith("image/")) return botao && avisar(botao, "Formato não aceito. Envie um arquivo JPEG, PNG ou PDF, ou cole o código.");
  if (arquivo.size > LIMITE_ARQUIVO) return botao && avisar(botao, "O arquivo passa de 5 MB. Envie um arquivo menor ou cole o código.");
  if (botao) { botao.disabled = true; botao.style.opacity = ".7"; nosDeTexto(botao).filter((n) => n.nodeValue.trim()).forEach((n) => (n.nodeValue = "Lendo o arquivo…")); }
  try {
    const { texto, qr } = await lerNoAparelho(arquivo);
    await entregarLeitura(mascarar(texto), qr ? [qr] : []);
  } catch (e) { console.warn(e); ir("E1-erro"); }
}
async function entregarLeitura(texto, codigos = []) {
  try {
    const r = await api("/ler", { texto, codigos });
    E.codigos = r.codigos; E.escrito = { valor: r.escrito.valor, vencimento: r.escrito.vencimento };
    if (!r.codigos.length) return ir("E1-erro");
    if (r.codigos.length > 1) return ir("E1-escolha");
    E.codigo = r.codigos[0];
    ir("E3");
  } catch (e) { console.warn(e); ir("X0"); }
}

PREPARA.E1 = () => {
  const botao = achar("button", "Enviar print");
  botao.dataset.toque = "arquivo";
  // No computador, o cartão do arquivo também aceita arrastar
  const cartao = botao.closest("div[style*='border-radius:2']");
  if (cartao) {
    cartao.addEventListener("dragover", (ev) => { ev.preventDefault(); cartao.style.outline = "3px solid rgba(30,156,191,.6)"; });
    cartao.addEventListener("dragleave", () => { cartao.style.outline = ""; });
    cartao.addEventListener("drop", (ev) => { ev.preventDefault(); cartao.style.outline = ""; const arq = ev.dataTransfer.files[0]; if (arq) lerArquivo(arq); });
  }
  const alvo = $$("div").find((d) => !d.children.length && txt(d).startsWith("00020126580014"));
  const c = campo(alvo, { dica: "00020126580014br.gov.bcb.pix…", rotuloAcessivel: "Código Pix ou código do boleto" });
  c.id = "codigo"; c.maxLength = 6000;
  c.addEventListener("keydown", (ev) => { if (ev.key === "Enter") ACOES.E1.Verificar(); });
};
ACOES.E1 = { Verificar: () => { const v = $("#codigo").value.trim(); if (v.length < 8) return $("#codigo").focus(); entregarLeitura(mascarar(v)); } };
ACOES["E1-erro"] = { "Tentar de novo": () => ir("E1") };
PREPARA["E1-escolha"] = () => {
  const botoes = $$("button").filter((b) => /R\$/.test(txt(b)));
  const base = botoes[0], pai = base.parentElement;
  botoes.forEach((b) => b.remove());
  E.codigos.forEach((c, i) => {
    const b = base.cloneNode(true), f = folhas(b);
    const extra = c.tipo === "boleto" && c.banco ? ` · Banco ${c.banco}` + (c.vencimento ? ` · Venc. ${dataBr(c.vencimento)}` : "") : "";
    f[0].textContent = c.rotulo; f[1].textContent = (c.valor != null ? brl(c.valor) : "Sem valor no código") + extra;
    b.dataset.toque = "escolher"; b.dataset.i = i;
    pai.appendChild(b);
  });
};
ACOES["E1-escolha"] = { escolher: (b) => { E.codigo = E.codigos[+b.dataset.i]; ir("E3"); } };

// ------------------------------------------------------------------ tipo de cobrança, canal e espera
const TIPOS = ["luz", "agua", "telefone", "prefeitura", "multa", "loja", "servico", "outra"];
const CANAIS = ["sms", "whatsapp", "email", "ligacao", "outro"];
PREPARA.E3 = () => {
  const grupos = $$("h1").map(grupoDe);
  pilulas(grupos[0], TIPOS, E.tipo, (v) => { E.tipo = v; $("[data-aviso]")?.remove(); });
  pilulas(grupos[1], CANAIS, E.canal, (v) => { E.canal = v; });
};
let verificacao = null;
ACOES.E3 = { Verificar: (botao) => (E.tipo ? verificarAgora() : avisar(botao, "Escolha do que se trata a cobrança para verificar.")) };
async function verificarAgora() {
  ir("AN");
  verificacao = new AbortController();
  const inicio = Date.now();
  const demora = setTimeout(() => { if (tela === "AN") montarSemHistorico("AN-demora"); }, 8000);
  try {
    // Vai só o que foi lido da mensagem. Sem valor ou data escritos, não há comparação.
    const r = await api("/conferir", { codigo: E.codigo.codigo, tipo_cobranca: E.tipo, canal: E.canal || "outro", escrito: E.escrito }, verificacao.signal);
    await new Promise((ok) => setTimeout(ok, Math.max(0, 900 - (Date.now() - inicio))));
    if (r.formato === "invalido") return ir("E1-erro", { substituir: true });
    E.resultado = r;
    ir("R", { substituir: true });
  } catch (e) {
    if (e.name !== "AbortError") { console.warn(e); ir("X0", { substituir: true }); }
  } finally { clearTimeout(demora); }
}
function montarSemHistorico(id) { montar(id); history.replaceState({ id: "E3" }, "", "#" + id); }
const semEtapas = () => $("section")?.remove(); // a lista de etapas do protótipo saiu: fica só "Verificando…"
PREPARA.AN = semEtapas; PREPARA["AN-demora"] = semEtapas;
const cancelar = () => { verificacao?.abort(); ir("E3", { substituir: true }); };
ACOES.AN = { Voltar: cancelar };
ACOES["AN-demora"] = { Cancelar: cancelar, Voltar: cancelar };

// ------------------------------------------------------------------ resultados
PREPARA.R = () => {
  const r = E.resultado, v = app.dataset.v;
  $("h1").textContent = r.titulo;
  $("h1").parentElement.querySelector("p").textContent = r.resumo;
  // Alerta da base do farol: só aparece quando o destino já foi registrado. Fica antes da lista.
  let alerta = $$("[role='alert']").find((a) => txt(a).startsWith("Golpe parecido"));
  if (r.alerta && !alerta) { alerta = $("[role='alert']", modelo("R1", v)).cloneNode(true); (secao("O que encontramos") || $("section")).before(alerta); }
  if (alerta) {
    if (r.alerta) { const f = folhas(alerta); f[0].textContent = r.alerta.titulo; f[1].textContent = r.alerta.texto; secao("O que encontramos")?.before(alerta); }
    else alerta.remove();
  }
  // O que encontramos
  const cartao = secao("O que encontramos");
  if (cartao) {
    cartao.querySelector("p").textContent = r.intro + " Abra um item para verificar os detalhes.";
    $$(":scope > div", cartao).forEach((d) => d.remove());
    r.itens.forEach((item, i) => {
      const d = modeloDeLinha(item.estado, v).cloneNode(true);
      const [titulo, texto, etiqueta] = d.children[1].children;
      titulo.textContent = item.titulo;
      linhas(texto, item.linhas);
      etiqueta.textContent = NOME_ESTADO[item.estado]; // o estado vai sempre escrito, nunca só na cor
      d.style.borderBottom = i === r.itens.length - 1 ? "0" : "";
      d.dataset.toque = "detalhes"; d.tabIndex = 0; d.setAttribute("role", "button");
      cartao.appendChild(d);
    });
  }
  // Passos. O modelo de "sem sinais" não traz a lista: ela vem do modelo de "não foi possível verificar".
  let passos = secao("O que fazer agora");
  if (!passos && r.passos.length) {
    passos = secao("O que fazer agora", modelo("R3", v)).cloneNode(true);
    $$("a", passos).forEach((a) => a.remove());
    achar("button", "Ver todos os detalhes").before(passos);
  }
  if (passos) {
    if (!r.passos.length) passos.remove();
    else { $("h2", passos).textContent = r.titulo_passos; preencherPassos($("ol", passos), r.passos); }
  }
};
ACOES.R = { detalhes: () => ir("R-det") };
PREPARA["R-det"] = () => {
  const r = E.resultado, v = app.dataset.v;
  const etiquetaDe = (estado) => { const e = modeloDeLinha(estado, "m").children[1].lastElementChild.cloneNode(true); e.textContent = NOME_ESTADO[estado]; return e; };
  const fonteDe = (item) => `Fonte: ${item.fonte_detalhe || item.fonte} · Consultado hoje, ${r.consultado_em}`;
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
    t[0].textContent = `${item.titulo} · ${NOME_ESTADO[item.estado]}`; t[1].textContent = item.detalhe || item.linhas.join(" "); t[2].textContent = fonteDe(item);
    return c;
  });
  novos.forEach((c) => cartoes[0].before(c));
  cartoes.forEach((c) => c.remove());
};

// ------------------------------------------------------------------ FAQ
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
  folhas(cartao).filter((f) => txt(f).startsWith("Fonte:")).forEach((f) => { f.textContent = "Fonte: " + q.fonte + (q.revisado ? ` · Revisado em ${q.revisado}` : ""); });
};

// ------------------------------------------------------------------ início
const inicial = new URLSearchParams(location.search).get("tela");
if (inicial && TELAS[inicial]) { app.dataset.v = TELAS[inicial][versao()] ? versao() : "m"; app.dataset.tela = inicial; app.innerHTML = TELAS[inicial][app.dataset.v]; } // só para comparar com o protótipo
else { history.replaceState({ id: "H0" }, "", "#H0"); montar("H0"); }
if ("serviceWorker" in navigator && location.protocol === "https:") navigator.serviceWorker.register("/sw.js").catch(() => {});
