# farol antigolpe

Confira um boleto ou um Pix antes de pagar.

Projeto do [Hack Brasil 2026](https://hackbrasil.com/), trilha **Cibersegurança**.

**No ar:** https://project-5ad7775d-4962-452d-a49.web.app

![Tela inicial do farol antigolpe](docs/imagens/farol-computador.png)

---

## O problema

Golpe com boleto e Pix falso é dos mais comuns no Brasil. A pessoa recebe uma cobrança que parece de verdade, com logo, nome da empresa e valor certinho, e só descobre depois de pagar. Na hora de decidir, ela não tem a quem perguntar.

- Mais de **24 milhões de pessoas** caíram em golpes com Pix e boleto em um ano, com prejuízo de quase **R$ 29 bilhões** (Datafolha e Fórum Brasileiro de Segurança Pública, jul/2024 a jun/2025, via [InfoMoney](https://www.infomoney.com.br/?p=2564287)).
- Só os golpes via Pix tiraram **R$ 2,7 bilhões** do sistema bancário em 2024, 43% a mais que em 2023 (Febraban, via [Estado de Minas](https://www.em.com.br/mundo-corporativo/2026/07/amp/7471760-fenasbac-e-gasa-lancam-estudo-sobre-golpes-digitais.html)).
- **65% dos golpes com Pix** caem em contas de empresa, e não de pessoa física ([Finsiders Brasil](https://finsidersbrasil.com.br/estudos-e-relatorios/cresce-uso-de-contas-pj-em-golpes-com-pix-devolucao-de-dinheiro-cai/)). Por isso conferir só se "o nome parece de empresa" já não protege ninguém.

## O que o farol faz

A pessoa manda o print da cobrança ou cola o código, e o farol confere o que está **gravado no próprio código** contra o que ela diz que está pagando:

- **Pix:** o tipo da chave combina com o tipo de cobrança? O código foi gerado por um sistema ou montado à mão? O valor bate?
- **Boleto de conta ou imposto:** o setor gravado no código é o mesmo da conta? O valor escrito é o mesmo do código? O CNPJ existe na Receita?
- **Boleto de banco:** valor e vencimento batem com o código? O banco existe?

O resultado é sempre um destes três: **sinais de golpe**, **sem sinais** ou **não verificado**. O farol nunca diz que algo é seguro, e o nome de quem recebe nunca é usado como critério, porque não está no código de barras e, no Pix, é um texto livre que qualquer pessoa escreve.

Também tem:

- **Jornada de dados:** para quem passou código, senha, dados do cartão ou foto de documento. Quatro perguntas e os passos certos, na ordem.
- **Assistente** por texto e por voz, para dúvidas sobre golpes.
- **Painel interno**, onde a equipe revisa os relatos. Nenhum caso entra na base sem a decisão de uma pessoa.

## Como testar

O site abre sem cadastro nem login. Para não precisar de uma cobrança de verdade, use um destes prints fictícios em "Pagar alguma coisa":

- [conta de luz com boleto](https://project-5ad7775d-4962-452d-a49.web.app/exemplos/print-conta-de-luz.png)
- [cobrança com Pix](https://project-5ad7775d-4962-452d-a49.web.app/exemplos/print-pix.png)

O [painel interno](https://project-5ad7775d-4962-452d-a49.web.app/painel/) pede uma conta da equipe. O acesso para jurados foi enviado junto com a submissão.

## Como funciona por dentro

```
navegador (public/)                         Google Cloud
──────────────────                          ────────────
print → QR Code (jsQR) e OCR (Tesseract)
dados pessoais escondidos no aparelho
        │
        │  /api/**  (mesmo domínio)
        ▼
Firebase Hosting ──────────────────────▶  Cloud Run: boleto-api (FastAPI)
                                            ├─ conferência por regras (Pix e boleto)
                                            ├─ Gemini: assistente por texto e voz
                                            ├─ Text-to-Speech: "ouvir resposta"
                                            └─ Firestore: relatos, casos e métricas
```

- A **leitura do print** acontece toda no aparelho da pessoa: a imagem não sai do celular. Para a API vão só o texto lido e os códigos.
- A **IA não confere cobranças.** Quem decide são as regras em `api/conferencia.py`, que têm teste automático. O Gemini fica só no assistente, que tira dúvidas sobre golpes.
- **Privacidade:** CPF, telefone e e-mail são escondidos antes de qualquer envio, e a API repete essa limpeza. O áudio do assistente não é guardado.

## Estrutura

```
api/                 back-end (FastAPI, Cloud Run)
  conferencia.py     motor de conferência do Pix e do boleto
  pix.py, boleto.py  leitura dos códigos, sem IA
  consultas.py       CNPJ e bancos na BrasilAPI
  ia.py, voz.py      assistente (Gemini) e Text-to-Speech
  main.py            rotas da API
  tests/             testes e amostras fictícias
public/              site (Firebase Hosting)
  app.js             jornadas e assistente
  telas.js           telas geradas a partir do protótipo
  painel/            painel interno da equipe
tools/               gerador das telas e servidor local
docs/                protótipos, identidade visual e versões anteriores
infra/               Terraform do acesso do GitHub ao Google Cloud
.github/workflows/   CI e deploy automático
```

## Rodando localmente

**API**

```bash
cd api
pip install -r requirements-dev.txt
ESCUDO_FIRESTORE=0 python -m pytest tests -q       # testes, com dados em memória
uvicorn main:app --reload --port 8080               # precisa de credenciais do Google Cloud
```

No Windows (PowerShell), os testes rodam com:

```powershell
$env:ESCUDO_FIRESTORE = "0"; python -m pytest tests -q
```

**Site**

```bash
python tools/servidor_local.py     # serve public/ e repassa /api/** para a API no ar
```

Se o protótipo mudar, as telas são geradas de novo com `python tools/gerar_telas.py`.

## Deploy

Tudo que chega na `main` é publicado sozinho pelo GitHub Actions:

| Workflow | Quando roda | O que faz |
|---|---|---|
| `ci.yml` | todo PR e push na `develop` | testes da API e checagem do site |
| `deploy-api.yml` | push na `main` mexendo em `api/` | testes e deploy no Cloud Run |
| `deploy-web.yml` | push na `main` mexendo em `public/` | deploy no Firebase Hosting e conferência dos arquivos publicados |

O GitHub entra no Google Cloud por Workload Identity Federation, sem nenhuma chave guardada no repositório. Detalhes em [`infra/README.md`](infra/README.md).

O trabalho do dia a dia vai para a `develop` por PR. A `main` só recebe o que já foi testado.

## Stack

Python 3.12 · FastAPI · Google Cloud Run · Firebase Hosting e Authentication · Firestore · Gemini (Vertex AI) · Cloud Text-to-Speech · Tesseract.js · jsQR · Terraform · GitHub Actions

## Time

Time **JRND**, "Tecnologia que transforma jornadas".

- Jailma Silva de Souza (líder)
- Ricardo Kerr
- Natália Campos
- Dalmo Henrique

## Licença

Código aberto sob a licença [MIT](LICENSE): pode usar, copiar e modificar, desde que mantenha o aviso de copyright.

As bibliotecas e fontes de terceiros copiadas para `public/` seguem as licenças delas. A lista, com a origem de cada uma, está em [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).
