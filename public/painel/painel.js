/* Painel interno do farol antigolpe: onde a equipe revisa os relatos.
   O visual vem do protótipo (telas-painel.js). Nenhum caso entra na base sem decisão de uma pessoa. */
"use strict";

const raiz = document.getElementById("painel");
const $ = (s, r = raiz) => r.querySelector(s);
const $$ = (s, r = raiz) => [...r.querySelectorAll(s)];
const txt = (e) => (e?.textContent || "").replace(/\s+/g, " ").trim();
const achar = (sel, texto, r = raiz) => $$(sel, r).find((e) => txt(e).startsWith(texto));
const folhas = (e) => [e, ...e.querySelectorAll("*")].filter((x) => !x.closest("svg") && txt(x) && ![...x.children].some((c) => c.tagName !== "BR"));
const secao = (titulo) => achar("h2", titulo)?.closest("section");
const numero = (n) => Number(n || 0).toLocaleString("pt-BR");
const modelo = (id) => { const d = document.createElement("div"); d.innerHTML = TELAS_PAINEL[id]; return d; };

// ------------------------------------------------------------------ sessão e API
const sessao = {
  get dados() { const s = JSON.parse(sessionStorage.getItem("farol-painel") || "null"); return s && s.ate > Date.now() ? s : null; },
  guardar(token, email) { sessionStorage.setItem("farol-painel", JSON.stringify({ token, email, ate: Date.now() + 55 * 60 * 1000 })); },
  sair() { sessionStorage.removeItem("farol-painel"); },
};
async function entrar(email, senha) {
  const r = await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${window.ESCUDO_CHAVE_WEB}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password: senha, returnSecureToken: true }) });
  const j = await r.json();
  if (!r.ok) throw new Error("E-mail ou senha incorretos.");
  sessao.guardar(j.idToken, email);
}
async function api(caminho, corpo) {
  const s = sessao.dados;
  if (!s) { mostrar("P-login"); throw new Error("sessão"); }
  const r = await fetch("/api/painel" + caminho, { method: corpo ? "POST" : "GET",
    headers: { Authorization: "Bearer " + s.token, ...(corpo ? { "Content-Type": "application/json" } : {}) }, body: corpo ? JSON.stringify(corpo) : undefined });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401 || r.status === 403) { sessao.sair(); mostrar("P-login", r.status === 403 ? "Esta conta não está na lista de revisores." : "Sua sessão expirou. Entre de novo."); throw new Error("sessão"); }
  if (!r.ok) throw new Error(j.detail || "Não foi possível concluir.");
  return j;
}

// ------------------------------------------------------------------ peças do protótipo
const CORES = { vermelho: "#FDECEA", ambar: "#FEF3E2", verde: "#E7F4EC", cinza: "#EEF1F4" };
function etiqueta(cor, texto) {
  for (const id of Object.keys(TELAS_PAINEL)) {
    const e = $$("span", modelo(id)).find((s) => !s.children.length && /999px/.test(s.getAttribute("style") || "") && new RegExp("background:" + CORES[cor], "i").test(s.getAttribute("style")));
    if (e) { const n = e.cloneNode(true); n.textContent = texto; return n; }
  }
  const n = document.createElement("span"); n.textContent = texto; return n;
}
function quando(iso) {
  if (!iso) return "";
  const d = new Date(iso.length === 16 && iso.endsWith("Z") ? iso.replace(/^(\d{4})(\d{2})(\d{2})T(\d{2})(\d{2})(\d{2})Z$/, "$1-$2-$3T$4:$5:$6Z") : iso);
  if (isNaN(d)) return "";
  const hoje = new Date(), hora = d.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
  const dias = Math.floor((new Date(hoje.toDateString()) - new Date(d.toDateString())) / 864e5);
  return dias === 0 ? `hoje, ${hora}` : dias === 1 ? `ontem, ${hora}` : d.toLocaleDateString("pt-BR");
}
/** Preenche a tabela da tela usando a primeira linha do protótipo como modelo. */
function tabela(itens, preencher, vazio) {
  const corpo = $("tbody"), base = $("tbody tr", modelo(tela)).cloneNode(true); // sempre a linha original do protótipo
  corpo.innerHTML = "";
  if (!itens.length) { const tr = base.cloneNode(false), td = base.children[0].cloneNode(false); td.colSpan = base.children.length; td.textContent = vazio; td.style.color = "#55656C"; tr.appendChild(td); corpo.appendChild(tr); return; }
  itens.forEach((item, i) => { const tr = base.cloneNode(true); preencher([...tr.children], item, tr); if (i === itens.length - 1) [...tr.children].forEach((td) => (td.style.borderBottom = "0")); corpo.appendChild(tr); });
}
const trocarEtiqueta = (td, cor, texto) => { td.innerHTML = ""; td.appendChild(etiqueta(cor, texto)); };
/** Linhas "rótulo | valor" de um cartão, a partir da primeira linha do protótipo. */
function pares(cartao, lista) {
  const linhas = [...cartao.children].filter((d) => d.tagName === "DIV" && d.children.length === 2 && d.children[0].tagName === "SPAN");
  const base = linhas[0], ancora = document.createComment("linhas");
  linhas[linhas.length - 1].after(ancora); // as linhas novas ficam no lugar das antigas, antes do que vier depois no cartão
  linhas.forEach((d) => d.remove());
  lista.forEach(([rotulo, valor]) => { const d = base.cloneNode(true); d.children[0].textContent = rotulo; d.children[1].textContent = valor; ancora.before(d); });
  ancora.remove();
}

// ------------------------------------------------------------------ navegação
const MENU = { "Fila de relatos": "P0", "Casos confirmados": "P2", Varredura: "P3", "Pedidos de revisão": "P4", "Métricas": "P5" };
let tela = "P-login", E = { filtro: "novos", grupo: null, pedido: null };
const PREPARA = {}, ACOES = {};
function mostrar(id, aviso = "") {
  tela = id;
  raiz.innerHTML = TELAS_PAINEL[id];
  $$("a[href='#']").forEach((a) => a.setAttribute("href", "#" + id));
  const s = sessao.dados;
  if (id !== "P-login" && s) {
    const usuario = achar("span", "Equipe JRND");
    if (usuario) { usuario.textContent = s.email; usuario.style.overflow = "hidden"; usuario.style.textOverflow = "ellipsis"; usuario.previousElementSibling.textContent = s.email.slice(0, 2).toUpperCase(); usuario.parentElement.dataset.toque = "sair"; usuario.parentElement.title = "Sair"; usuario.parentElement.style.cursor = "pointer"; }
  }
  PREPARA[id]?.(aviso);
  window.scrollTo(0, 0);
}
raiz.addEventListener("click", (ev) => {
  const el = ev.target.closest("button, a, [data-toque]");
  if (!el) return;
  if (el.tagName === "A") ev.preventDefault();
  const r = el.dataset.toque || txt(folhas(el)[0] || el);
  if (r === "sair") { sessao.sair(); return mostrar("P-login"); }
  if (MENU[r] && el.closest("aside")) return mostrar(MENU[r]);
  ACOES[tela]?.[r]?.(el);
});
const falhou = (e) => { if (e.message !== "sessão") { const h = $("h1"); if (h && !$("[data-erro]")) { const p = document.createElement("p"); p.dataset.erro = "1"; p.textContent = e.message; p.setAttribute("style", "margin:0 0 0 16px;color:#B42318;font-size:14px;font-weight:700"); h.after(p); } } };

// ------------------------------------------------------------------ entrar
PREPARA["P-login"] = (aviso) => {
  const campos = $$("section div").filter((d) => /height:52px/.test(d.getAttribute("style") || ""));
  const fazer = (el, tipo, nome, dica) => { const c = document.createElement("input"); c.setAttribute("style", el.getAttribute("style") + ";outline:none;width:100%;border:0;font-family:inherit;display:block"); c.type = tipo; c.name = nome; c.placeholder = dica; c.autocomplete = tipo === "password" ? "current-password" : "username"; c.setAttribute("aria-label", nome); el.replaceWith(c); return c; };
  const email = fazer(campos[0], "email", "E-mail da equipe", "voce@jrnd.com.br"), senha = fazer(campos[1], "password", "Senha", "");
  // O protótipo fala em confirmação em duas etapas, que ainda não existe: o aviso fica só com o que é verdade hoje
  const nota = achar("span", "Confirmação em duas etapas");
  if (nota) nota.textContent = aviso || "Toda decisão fica registrada com o nome de quem decidiu.";
  if (aviso && nota) nota.style.color = "#B42318";
  const tentar = async () => {
    const botao = achar("button", "Entrar"); botao.disabled = true; botao.style.opacity = ".7";
    try { await entrar(email.value.trim(), senha.value); mostrar("P0"); }
    catch (e) { mostrar("P-login", e.message); }
  };
  ACOES["P-login"] = { Entrar: tentar };
  [email, senha].forEach((c) => c.addEventListener("keydown", (ev) => ev.key === "Enter" && tentar()));
};

// ------------------------------------------------------------------ fila de relatos
const SITUACAO = { em_analise: ["vermelho", "Novo"], analisando: ["ambar", "Em análise"], confirmado: ["vermelho", "Confirmado"], descartado: ["cinza", "Descartado"] };
function agrupar(relatos) {
  const grupos = new Map();
  relatos.forEach((r) => {
    const chave = (r.indicadores || [])[0] || r.destino || r.id;
    const g = grupos.get(chave) || { chave, destino: r.destino || (r.indicadores || [])[0] || "Relato sem destino", tipo: [r.tipo, r.tipo_cobranca].filter(Boolean).join(" · ") || (r.pedido === "dados" ? "Pedido de dados" : "Relato"),
      relatos: [], indicadores: r.indicadores || [] };
    g.relatos.push(r); grupos.set(chave, g);
  });
  return [...grupos.values()].map((g) => {
    const estados = g.relatos.map((r) => r.status);
    g.status = estados.includes("em_analise") ? "em_analise" : estados.includes("analisando") ? "analisando" : estados.includes("confirmado") ? "confirmado" : "descartado";
    g.ultimo = g.relatos.map((r) => r.criado_em || "").sort().pop();
    g.desde = g.relatos.map((r) => r.criado_em || "").sort()[0];
    g.ficticio = g.relatos.some((r) => r.ficticio);
    return g;
  }).sort((a, b) => (b.ultimo || "").localeCompare(a.ultimo || ""));
}
const FILTROS = { novos: "em_analise", analise: "analisando", confirmados: "confirmado", descartados: "descartado" };
PREPARA.P0 = async () => {
  tabela([], () => {}, "Carregando relatos…");
  try {
    const d = await api("/relatos");
    if (tela !== "P0") return;
    E.grupos = agrupar(d.relatos);
    const conta = (s) => E.grupos.filter((g) => g.status === s).length;
    const pilulas = $$("span").filter((s) => /^(Novos|Em análise|Confirmados|Descartados)/.test(txt(s)) && !s.children.length);
    const on = pilulas[0].getAttribute("style"), off = pilulas[1].getAttribute("style");
    const nomes = [`Novos (${conta("em_analise")})`, `Em análise (${conta("analisando")})`, "Confirmados", "Descartados"], chaves = Object.keys(FILTROS);
    pilulas.forEach((p, i) => { p.textContent = nomes[i]; p.setAttribute("style", chaves[i] === E.filtro ? on : off); p.dataset.toque = "filtro"; p.dataset.f = chaves[i]; p.style.cursor = "pointer"; });
    const lista = E.grupos.filter((g) => g.status === FILTROS[E.filtro]);
    tabela(lista, (td, g) => {
      const [a, b] = $$("span", td[0]); a.textContent = g.destino; b.textContent = g.tipo + (g.ficticio ? " · fictício" : "");
      td[1].textContent = g.relatos.length === 1 ? "1 relato" : `${g.relatos.length} relatos`;
      td[2].textContent = quando(g.ultimo);
      trocarEtiqueta(td[3], ...SITUACAO[g.status]);
      const botao = $("button", td[4]); botao.textContent = g.status === "em_analise" ? "Analisar" : "Abrir"; botao.dataset.toque = "abrir"; botao.dataset.chave = g.chave;
    }, "Nenhum relato nesta situação.");
  } catch (e) { falhou(e); }
};
ACOES.P0 = { filtro: (el) => { E.filtro = el.dataset.f; mostrar("P0"); }, abrir: (el) => { E.grupo = E.grupos.find((g) => g.chave === el.dataset.chave); mostrar("P1"); } };

// ------------------------------------------------------------------ relato
PREPARA.P1 = async () => {
  const g = E.grupo;
  if (!g) return mostrar("P0");
  $("h1").textContent = "Relato " + (g.relatos[0].id || "").slice(0, 8);
  $("h1").nextElementSibling.replaceWith(etiqueta(...SITUACAO[g.status]));
  const cnpj = (g.indicadores.find((i) => i.startsWith("cnpj:")) || "").slice(5);
  const linhas = [["Tipo", g.tipo], [cnpj ? "CNPJ" : "Destino", cnpj ? cnpj.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, "$1.$2.$3/$4-$5") : g.destino],
    ["Relatos", `${g.relatos.length}, desde ${new Date(g.desde).toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" })}`]];
  const destino = secao("Destino do pagamento");
  pares(destino, linhas);
  const achados = [...new Set(g.relatos.flatMap((r) => r.sinais || []))];
  const motor = secao("O que o motor achou"), linhasMotor = [...motor.children].filter((d) => d.tagName === "DIV" && d.querySelector("span") && txt(d));
  const baseMotor = linhasMotor[0];
  linhasMotor.forEach((d) => d.remove());
  (achados.length ? achados : ["Sem achados do motor: o relato veio de um resultado sem sinais ou da jornada de dados."]).forEach((a) => { const d = baseMotor.cloneNode(true); folhas(d)[0].textContent = a; motor.appendChild(d); });
  if (g.status === "confirmado" || g.status === "descartado") { const dec = secao("Decisão"); $$("button", dec).forEach((b) => b.remove()); const p = document.createElement("p"); p.setAttribute("style", "margin:0;color:#55656C;font-size:15px;line-height:1.5"); p.textContent = `Decidido por ${g.relatos.find((r) => r.revisor)?.revisor || "equipe"}: ${SITUACAO[g.status][1].toLowerCase()}.`; dec.appendChild(p); }
  if (cnpj) {
    try {
      const e = await api("/cnpj/" + cnpj);
      if (tela !== "P1" || E.grupo !== g) return;
      if (e.estado === "ok") {
        const dias = e.abertura ? Math.floor((Date.now() - new Date(e.abertura)) / 864e5) : null;
        const ha = dias == null ? "não informada" : dias < 60 ? `há ${dias} dias` : dias < 730 ? `há ${Math.floor(dias / 30)} meses` : `há ${Math.floor(dias / 365)} anos`;
        linhas.splice(2, 0, ["Razão social", e.razao_social || ""], ["Abertura", ha], ["Atividade (CNAE)", e.atividade || ""], ["Situação na Receita", (e.situacao || "").toLowerCase().replace(/^./, (c) => c.toUpperCase())]);
      } else linhas.splice(2, 0, ["Receita Federal", e.estado === "nao_encontrado" ? "CNPJ não encontrado" : "Consulta fora do ar agora"]);
      pares(secao("Destino do pagamento"), linhas);
    } catch (e) { falhou(e); }
  }
};
const decidir = (acao) => async (botao) => {
  $$("button", secao("Decisão")).forEach((b) => { b.disabled = true; b.style.opacity = ".6"; });
  try { for (const r of E.grupo.relatos.filter((x) => x.status === "em_analise" || x.status === "analisando")) await api("/relatos/" + encodeURIComponent(r.id), { acao }); E.filtro = acao === "analisar" ? "analise" : acao === "confirmar" ? "confirmados" : "descartados"; mostrar("P0"); }
  catch (e) { falhou(e); }
};
ACOES.P1 = { "Confirmar como golpe": decidir("confirmar"), "Pedir mais informação": decidir("analisar"), Descartar: decidir("descartar") };

// ------------------------------------------------------------------ casos confirmados
const cartaoDeNumero = (rotulo, valor, sub) => { const s = achar("section span", rotulo)?.closest("section"); if (!s) return; const f = folhas(s); f[1].textContent = valor; if (f[2] && sub != null) f[2].textContent = sub; };
PREPARA.P2 = async () => {
  tabela([], () => {}, "Carregando casos…");
  try {
    const [d, m] = await Promise.all([api("/relatos"), api("/metricas")]);
    if (tela !== "P2") return;
    const agora = Date.now(), idade = (c) => (c.confirmado_em ? (agora - new Date(c.confirmado_em)) / 864e5 : 0);
    cartaoDeNumero("Casos ativos", numero(d.confirmados.filter((c) => idade(c) <= 90).length));
    cartaoDeNumero("Confirmados em 30 dias", numero(d.confirmados.filter((c) => idade(c) <= 30).length));
    cartaoDeNumero("Alertas mostrados", numero(m.contadores.alertas));
    tabela(d.confirmados.sort((a, b) => (b.confirmado_em || "").localeCompare(a.confirmado_em || "")), (td, c) => {
      td[0].textContent = c.destino || (c.indicadores || [])[0] || "";
      td[1].textContent = [c.tipo, c.tipo_cobranca].filter(Boolean).join(" · ") + (c.ficticio ? " · fictício" : "");
      td[2].textContent = c.confirmado_em ? new Date(c.confirmado_em).toLocaleDateString("pt-BR") : "";
      td[3].textContent = (c.revisor || "").split("@")[0];
      trocarEtiqueta(td[4], idade(c) <= 90 ? "vermelho" : "cinza", idade(c) <= 90 ? "Ativo" : "Expirado");
    }, "Nenhum caso confirmado ainda.");
  } catch (e) { falhou(e); }
};
ACOES.P2 = { "Adicionar caso": async () => {
  const destino = prompt("CNPJ ou chave Pix do destino do pagamento:");
  if (!destino) return;
  const evidencia = prompt("Evidência (fonte independente que confirma o golpe):");
  if (!evidencia) return;
  try { await api("/casos", { destino, tipo: "Incluído pela equipe", evidencia }); mostrar("P2"); } catch (e) { falhou(e); }
} };

// ------------------------------------------------------------------ varredura de fontes públicas
PREPARA.P3 = async () => {
  tabela([], () => {}, "Buscando notícias…");
  const rodada = achar("span", "Última rodada");
  try {
    const d = await api("/varredura");
    if (tela !== "P3") return;
    if (rodada) rodada.textContent = "Última rodada: " + quando(new Date().toISOString());
    tabela(d.materias, (td, m) => {
      const [a, b] = $$("span", td[0]); a.textContent = m.titulo; b.textContent = [m.dominio, quando(m.visto_em)].filter(Boolean).join(" · ");
      td[1].textContent = m.fonte;
      trocarEtiqueta(td[2], m.relevancia === "Alta" ? "vermelho" : "ambar", m.relevancia);
      const botao = $("button", td[3]); botao.dataset.toque = "revisar"; botao.dataset.url = m.url;
    }, d.erro || "Nenhuma matéria encontrada nos últimos 3 dias.");
  } catch (e) { falhou(e); }
};
ACOES.P3 = { revisar: (b) => window.open(b.dataset.url, "_blank", "noopener") };

// ------------------------------------------------------------------ pedidos de revisão
const SITUACAO_PEDIDO = { pendente: ["ambar", "Pendente"], aguardando: ["ambar", "Aguardando"], removido: ["verde", "Respondido"], mantido: ["verde", "Respondido"] };
PREPARA.P4 = async () => {
  tabela([], () => {}, "Carregando pedidos…");
  try {
    const d = await api("/revisoes");
    if (tela !== "P4") return;
    E.revisoes = d;
    tabela(d.pedidos, (td, p) => {
      td[0].textContent = p.empresa + (p.ficticio ? " (fictício)" : ""); td[1].textContent = p.cnpj; td[2].textContent = quando(p.recebido_em);
      trocarEtiqueta(td[3], ...(SITUACAO_PEDIDO[p.status] || SITUACAO_PEDIDO.pendente));
      const botao = $("button", td[4]); botao.dataset.toque = "abrir"; botao.dataset.id = p.id;
    }, "Nenhum pedido de revisão.");
  } catch (e) { falhou(e); }
};
ACOES.P4 = { abrir: (b) => { E.pedido = E.revisoes.pedidos.find((p) => p.id === b.dataset.id); mostrar("P4-det"); } };
PREPARA["P4-det"] = () => {
  const p = E.pedido;
  if (!p) return mostrar("P4");
  $("h1").textContent = p.empresa;
  $("h1").nextElementSibling.replaceWith(etiqueta(...(SITUACAO_PEDIDO[p.status] || SITUACAO_PEDIDO.pendente)));
  pares(secao("Pedido de revisão"), [["CNPJ", p.cnpj], ["E-mail do domínio", p.email], ["Domínio confere", p.dominio_confere ? "Sim" : "Não"], ["Recebido", quando(p.recebido_em)]]);
  const diz = secao("O que a empresa diz"); if (diz) folhas(diz).pop().textContent = p.texto;
  const ligados = secao("Casos ligados");
  if (ligados) {
    const casos = E.revisoes.confirmados.filter((c) => (c.indicadores || []).some((i) => (p.indicadores || []).includes(i)));
    const f = folhas(ligados).slice(1);
    const textos = casos.length ? [casos[0].destino || p.cnpj, casos.length === 1 ? "1 caso" : `${casos.length} casos`, [casos[0].tipo, casos[0].tipo_cobranca].filter(Boolean).join(" · ") || "Caso confirmado", "desde " + new Date(casos[0].confirmado_em).toLocaleDateString("pt-BR", { day: "2-digit", month: "2-digit" })]
      : ["Nenhum caso ligado a este CNPJ", "", "", ""];
    f.forEach((x, i) => { x.textContent = textos[i] ?? ""; });
  }
  if (p.status !== "pendente" && p.status !== "aguardando") $$("button", secao("Decisão")).forEach((b) => { b.disabled = true; b.style.opacity = ".5"; });
};
const responder = (acao) => async () => { try { await api("/revisoes/" + encodeURIComponent(E.pedido.id), { acao }); mostrar("P4"); } catch (e) { falhou(e); } };
ACOES["P4-det"] = { "Remover da base e responder": responder("remover"), "Pedir mais informação": responder("aguardar"), "Manter e responder": responder("manter") };

// ------------------------------------------------------------------ métricas
const NOME_TIPO = { luz: "Luz", agua: "Água", telefone: "Telefone ou internet", prefeitura: "Prefeitura ou IPTU", multa: "Multa", loja: "Compra em loja", servico: "Serviço de alguém", outra: "Outra cobrança" };
function barras(titulo, itens) {
  const s = secao(titulo), lista = [...s.children].find((d) => d.tagName === "DIV" && d.children.length && d.children[0].children.length === 2);
  const modelos = [...lista.children], total = Math.max(itens.reduce((a, [, n]) => a + n, 0), 1);
  lista.innerHTML = "";
  itens.forEach(([nome, n], i) => { const b = (modelos[i] || modelos[modelos.length - 1]).cloneNode(true); const [rot, num] = b.children[0].children; rot.textContent = nome; num.textContent = numero(n); b.children[1].firstElementChild.style.width = Math.round(100 * n / total) + "%"; lista.appendChild(b); });
}
PREPARA.P5 = async () => {
  try {
    const m = await api("/metricas"), c = m.contadores;
    if (tela !== "P5") return;
    const total = c.conferencias || 0, sinais = c.estado_sinais || 0;
    cartaoDeNumero("Conferências", numero(total), "nos últimos 30 dias");
    cartaoDeNumero("Sinais de golpe", numero(sinais), total ? `${Math.round(100 * sinais / total)}% das conferências` : "sem conferências ainda");
    cartaoDeNumero("Relatos recebidos", numero(m.relatos), m.viraram_casos === 1 ? "1 virou caso" : `${m.viraram_casos} viraram casos`);
    cartaoDeNumero("Compartilhamentos", numero(c.compartilhamentos), "por WhatsApp");
    barras("Resultado por tipo de conferência", [["Sinais de golpe", sinais], ["Sem sinais", c.estado_sem_sinais || 0], ["Não verificado", c.estado_nao_verificado || 0]]);
    const tipos = Object.entries(NOME_TIPO).map(([k, nome]) => [nome, c["tipo_" + k] || 0]).sort((a, b) => b[1] - a[1]);
    barras("Tipo de cobrança conferida", [...tipos.slice(0, 4), ["Outras", tipos.slice(4).reduce((a, [, n]) => a + n, 0)]]);
  } catch (e) { falhou(e); }
};

mostrar(sessao.dados ? "P0" : "P-login");
