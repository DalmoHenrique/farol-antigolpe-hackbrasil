/* Painel da equipe: revisão humana dos relatos. Entra só quem está na lista de revisores da API. */
"use strict";

const raiz = document.getElementById("painel");
const esc = (t) => String(t ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const sessao = {
  get token() { const s = JSON.parse(sessionStorage.getItem("escudo-painel") || "null"); return s && s.ate > Date.now() ? s.token : ""; },
  set token(v) { v ? sessionStorage.setItem("escudo-painel", JSON.stringify({ token: v, ate: Date.now() + 55 * 60 * 1000 })) : sessionStorage.removeItem("escudo-painel"); },
};
let dados = null;

async function entrar(email, senha) {
  const r = await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${window.ESCUDO_CHAVE_WEB}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ email, password: senha, returnSecureToken: true }),
  });
  const j = await r.json();
  if (!r.ok) throw new Error("E-mail ou senha incorretos.");
  sessao.token = j.idToken;
}

async function api(caminho, corpo) {
  const r = await fetch("/api/painel" + caminho, {
    method: corpo ? "POST" : "GET",
    headers: { Authorization: "Bearer " + sessao.token, ...(corpo ? { "Content-Type": "application/json" } : {}) },
    body: corpo ? JSON.stringify(corpo) : undefined,
  });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) { sessao.token = ""; telaLogin("Sua sessão expirou. Entre de novo."); throw new Error("sessão"); }
  if (!r.ok) throw new Error(j.detail || "Não foi possível concluir.");
  return j;
}

function telaLogin(aviso = "") {
  raiz.innerHTML = `<main class="tela">
    <header class="marca"><span class="marca-nome"><span class="marca-logo"><svg width="16" height="16" viewBox="0 0 24 24" fill="#fff"><path d="M12 2.2 4 5.2v6.1c0 4.9 3.3 9 8 10.5 4.7-1.500 8-5.600 8-10.5V5.2L12 2.2Z"/></svg></span><span>Escudo</span></span></header>
    <h1>Painel da equipe</h1>
    <p class="lede">Revisão dos relatos. Um relato só vira golpe confirmado depois da decisão de uma pessoa, com evidência de fonte independente.</p>
    <form id="login" class="formulario">
      <label>E-mail<input class="campo" type="email" name="email" autocomplete="username" required></label>
      <label>Senha<input class="campo" type="password" name="senha" autocomplete="current-password" required></label>
      ${aviso ? `<p class="erro" role="alert">${esc(aviso)}</p>` : ""}
      <button class="botao">Entrar</button>
    </form>
  </main>`;
}

const DATA = (iso) => (iso ? new Date(iso).toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" }) : "");
const TIPO = { pagar: "Pagamento", link: "Link", dados: "Pedido de dados" };

function cartaoRelato(r) {
  return `<article class="cartao relato" data-id="${esc(r.id)}">
    <header><b>${esc(r.empresa || "Empresa não identificada")}</b><span class="fonte">${TIPO[r.pedido] || "Relato"}</span>${r.ficticio ? `<span class="fonte">Fictício</span>` : ""}<time>${DATA(r.criado_em)}</time></header>
    ${(r.sinais || []).length ? `<ul>${r.sinais.map((s) => `<li>${esc(s)}</li>`).join("")}</ul>` : ""}
    ${r.relato ? `<p class="citado">“${esc(r.relato)}”</p>` : ""}
    <p class="indicadores">${(r.indicadores || []).map((i) => `<code>${esc(i)}</code>`).join(" ") || "Sem indicadores"}</p>
    <label>Evidência de fonte independente (obrigatória para confirmar)
      <textarea class="campo" rows="2" maxlength="600" placeholder="Ex.: alerta publicado no site oficial da empresa, com o link"></textarea></label>
    <p class="erro" hidden></p>
    <div class="decisao"><button class="botao" data-decisao="confirmar">Confirmar golpe</button><button class="botao suave" data-decisao="descartar">Descartar</button></div>
  </article>`;
}

function telaPainel() {
  const abertos = dados.relatos.filter((r) => r.status === "em_analise");
  const decididos = dados.relatos.filter((r) => r.status !== "em_analise");
  raiz.innerHTML = `<main class="tela larga">
    <header class="nav"><span class="nav-titulo" style="justify-self:start">Painel da equipe</span><span></span><button class="nav-acao" id="sair">Sair</button></header>
    <p class="lede">${esc(dados.revisor)}</p>
    <h2 class="rotulo rente">Relatos em análise (${abertos.length})</h2>
    ${abertos.map(cartaoRelato).join("") || `<p class="vazio">Nenhum relato aguardando revisão.</p>`}
    <h2 class="rotulo rente">Golpes confirmados (${dados.confirmados.length})</h2>
    ${dados.confirmados.map((c) => `<article class="cartao relato"><header><b>${esc(c.empresa || "Sem empresa")}</b>${c.ficticio ? `<span class="fonte">Fictício</span>` : ""}<time>${DATA(c.confirmado_em)}</time></header>
      <p>${esc(c.evidencia || "")}</p><p class="indicadores">${(c.indicadores || []).map((i) => `<code>${esc(i)}</code>`).join(" ")}</p><p class="quem">Revisado por ${esc(c.revisor || "")}</p></article>`).join("") || `<p class="vazio">Nenhum golpe confirmado.</p>`}
    <h2 class="rotulo rente">Relatos já decididos (${decididos.length})</h2>
    ${decididos.map((r) => `<article class="cartao relato"><header><b>${esc(r.empresa || "Empresa não identificada")}</b><span class="fonte">${r.status === "confirmado" ? "Confirmado" : "Descartado"}</span><time>${DATA(r.decidido_em)}</time></header><p class="quem">Por ${esc(r.revisor || "")}</p></article>`).join("") || `<p class="vazio">Nada decidido ainda.</p>`}
  </main>`;
}

async function carregar() {
  raiz.innerHTML = `<main class="tela"><div class="espera"><div class="roda"></div><span>Carregando relatos…</span></div></main>`;
  try { dados = await api("/relatos"); telaPainel(); }
  catch (erro) { if (erro.message !== "sessão") telaLogin(erro.message); }
}

document.addEventListener("submit", async (ev) => {
  if (ev.target.id !== "login") return;
  ev.preventDefault();
  const botao = ev.target.querySelector("button");
  botao.disabled = true;
  try { await entrar(ev.target.email.value.trim(), ev.target.senha.value); await carregar(); }
  catch (erro) { telaLogin(erro.message); }
});

document.addEventListener("click", async (ev) => {
  if (ev.target.id === "sair") { sessao.token = ""; return telaLogin(); }
  const botao = ev.target.closest("[data-decisao]");
  if (!botao) return;
  const cartao = botao.closest(".relato");
  const aviso = cartao.querySelector(".erro");
  const confirmar = botao.dataset.decisao === "confirmar";
  cartao.querySelectorAll("button").forEach((b) => (b.disabled = true));
  try {
    await api("/relatos/" + encodeURIComponent(cartao.dataset.id), { confirmar, evidencia: cartao.querySelector("textarea").value });
    await carregar();
  } catch (erro) {
    if (erro.message === "sessão") return;
    aviso.textContent = erro.message; aviso.hidden = false;
    cartao.querySelectorAll("button").forEach((b) => (b.disabled = false));
  }
});

if (sessao.token) carregar(); else telaLogin();
